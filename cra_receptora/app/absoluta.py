"""Puente con el add-on BOSS ABS Install: comparte su UNICA sesion ITv2.

La central Absoluta solo admite una sesion ITv2 a la vez. Para no chocar, la CRA
NO abre su propia conexion a la central: llama a la API (bridge) del add-on
BOSS ABS Install, que es quien mantiene esa unica sesion. Asi se comparte una
sola conexion para ver el estado, armar/desarmar y borrar avisos.
"""

from __future__ import annotations

import logging
import os
import socket
from typing import Any

import aiohttp

_LOG = logging.getLogger("cra")
_SUP = "http://supervisor"
_BOSS_SUFFIX = "boss_abs_install"
_PORT = 8099


class Absoluta:
    def __init__(self, options: dict[str, Any]) -> None:
        self.enabled = bool(options.get("absoluta_bridge"))
        self.token = (options.get("absoluta_token") or "").strip()
        self.auto_borrar = bool(options.get("absoluta_auto_borrar"))
        self._url = (options.get("absoluta_url") or "").strip().rstrip("/")
        self._sup = os.environ.get("SUPERVISOR_TOKEN", "")
        self._base: str | None = self._url or None
        self.slug: str | None = None  # slug completo del add-on BOSS (para enlazar su panel)

    @property
    def ready(self) -> bool:
        """Hay bridge configurado (activado y con token)."""
        return self.enabled and bool(self.token)

    def _by_hostname(self) -> str | None:
        """Deriva el hostname DNS del add-on BOSS a partir del propio (misma red
        de add-ons, mismo repo → mismo prefijo de slug). No necesita la API del
        Supervisor, asi que evita el 403 de hassio_api sin rol."""
        me = os.environ.get("HOSTNAME") or socket.gethostname() or ""
        if "cra-receptora" in me:
            host = me.replace("cra-receptora", "boss-abs-install")
            self.slug = host.replace("-", "_")  # para el enlace al panel del BOSS
            return f"http://{host}:{_PORT}"
        return None

    async def _discover(self, session: aiohttp.ClientSession) -> str | None:
        """Elige el destino del bridge: 1) absoluta_url si se indico; 2) el hostname
        DNS derivado del add-on BOSS; 3) como ultimo recurso, su IP via Supervisor."""
        if self._base:
            return self._base
        self._base = self._by_hostname()
        if self._base:
            return self._base
        if not self._sup:
            return None
        hdr = {"Authorization": f"Bearer {self._sup}"}
        to = aiohttp.ClientTimeout(total=8)
        try:
            async with session.get(f"{_SUP}/addons", headers=hdr, timeout=to) as r:
                addons = (await r.json()).get("data", {}).get("addons", [])
            slug = next((a["slug"] for a in addons if a.get("slug", "").endswith(_BOSS_SUFFIX)), None)
            if not slug:
                return None
            self.slug = slug
            async with session.get(f"{_SUP}/addons/{slug}/info", headers=hdr, timeout=to) as r:
                ip = (await r.json()).get("data", {}).get("ip_address")
            if ip:
                self._base = f"http://{ip}:{_PORT}"
                return self._base
        except Exception as e:  # noqa: BLE001
            _LOG.warning("No pude localizar el add-on BOSS ABS Install: %s", e)
        return None

    async def _call(self, method: str, path: str, payload: dict | None = None,
                    timeout: float = 12) -> dict | None:
        if not self.ready:
            return None
        try:
            async with aiohttp.ClientSession() as session:
                base = await self._discover(session)
                if not base:
                    _LOG.warning("Bridge Absoluta sin destino: define 'absoluta_url' o instala BOSS ABS Install")
                    return None
                hdr = {"X-Bridge-Token": self.token}
                to = aiohttp.ClientTimeout(total=timeout)
                async with session.request(method, f"{base}{path}", json=payload, headers=hdr, timeout=to) as r:
                    out = await r.json(content_type=None)
                    if r.status != 200:
                        _LOG.warning("Bridge Absoluta %s %s -> %s %s", method, path, r.status, out)
                    # Devuelve el cuerpo tal cual (incluye {"error": ...} si lo hubo);
                    # solo None ante fallo de red o de descubrimiento.
                    return out if isinstance(out, dict) else {"error": "respuesta no valida del bridge"}
        except Exception as e:  # noqa: BLE001
            self._base = None  # fuerza redescubrir la IP la proxima vez
            _LOG.warning("Bridge Absoluta error en %s: %s", path, e)
            return None

    async def state(self) -> dict | None:
        return await self._call("GET", "/api/state")

    async def arm(self, partition: int, mode: str = "away") -> dict | None:
        return await self._call("POST", "/api/arm", {"partition": partition, "mode": mode})

    async def disarm(self, partition: int) -> dict | None:
        return await self._call("POST", "/api/disarm", {"partition": partition})

    async def clear(self, action: str = "all") -> dict | None:
        return await self._call("POST", "/api/clear", {"action": action})

    async def bypass(self, zone: int, anular: bool = True) -> dict | None:
        """Anula (bypass) o readmite una zona concreta. Cada bypass reconecta la
        sesion ITv2, por eso el timeout es amplio."""
        return await self._call("POST", "/api/bypass", {"zone": zone, "bypass": anular}, timeout=90)

    async def bypass_open(self, partition: int = 0) -> dict | None:
        """Anula todas las zonas abiertas de la particion (0 = todas), para que un
        armado rechazado por zonas abiertas pueda completarse. Cada zona reconecta,
        asi que con varias zonas puede tardar."""
        return await self._call("POST", "/api/bypass", {"all_open": True, "partition": partition}, timeout=180)

    async def auto_clear(self) -> None:
        """Al desarmar: borra fallos y tampers memorizados para que el proximo
        armado no quede bloqueado por avisos antiguos."""
        if not (self.ready and self.auto_borrar):
            return
        await self.clear("faults")
        await self.clear("tampers")
