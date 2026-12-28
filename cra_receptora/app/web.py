"""Web page and its API. Reached through Home Assistant, which does the login."""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import math
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from aiohttp import WSMsgType, web

from .cameras import Cameras
from .codes import ALARMA, AVERIA, Event
from .core import Core
from .dc09 import key_options
from .ha import NOTIFY_NAME, HomeAssistant
from .phone import Phone
from .store import ACCOUNT_FIELDS, EVENT_FIELDS, INCIDENT_FIELDS, LOG_FIELDS
from .transfer import MAX_FILE, MIN_PASSWORD, BadFile, pack, unpack

_LOGGER = logging.getLogger("cra.web")
_STATIC = Path(__file__).parent / "static"
_INGRESS = "172.30.32.2"
_NUMBER = re.compile(r"^[0-9A-F]{1,16}$")
_ENTITY = re.compile(r"^alarm_control_panel\.[a-z0-9_]+$")
_CAMERA = re.compile(r"^camera\.[a-z0-9_]+$")
_SPEAKER = re.compile(r"^media_player\.[a-z0-9_]+$")
_PHONE = re.compile(r"^\+?[0-9 ]{3,20}$")
# How each way of talking writes its number.
_VOICE = {"ha": re.compile(r"^[0-9*#]{1,20}$"), "sip": re.compile(r"^[\w.+*-]{1,40}(@[\w.-]{1,80})?$", re.ASCII), "tel": _PHONE}
_PANEL = re.compile(r"^/[\w/-]{0,100}$", re.ASCII)
_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _bad(text: str, status: int = 400) -> web.HTTPException:
    kind = {400: web.HTTPBadRequest, 403: web.HTTPForbidden, 404: web.HTTPNotFound, 409: web.HTTPConflict}[status]
    return kind(text=json.dumps({"error": text}), content_type="application/json")


@web.middleware
async def _guard(request: web.Request, handler: Any) -> web.StreamResponse:
    """Only Home Assistant's own proxy may come in: it has checked the user."""
    if request.remote != _INGRESS and not os.environ.get("CRA_DEV"):
        raise web.HTTPForbidden(text="Abre la receptora desde Home Assistant")
    if request.method != "GET" and request.headers.get("X-CRA") != "1":
        raise _bad("Petición no válida", 403)
    response = await handler(request)
    if not response.prepared:
        response.headers.update({
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'",
        })
    return response


def _who(request: web.Request) -> str:
    name = request.headers.get("X-Remote-User-Display-Name") or request.headers.get("X-Remote-User-Name") or ""
    return unquote(name)[:60] or "Operador"


def _cipher(key: str) -> str:
    """"AES-128", or just "AES" while both readings of the key are possible."""
    sizes = [len(option) * 8 for option in key_options(key)] if key else []
    return "" if not sizes else f"AES-{sizes[0]}" if len(sizes) == 1 else "AES"


def _text(value: Any, size: int) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(value or "")).strip()[:size]


def _names(value: Any) -> dict[str, str]:
    """{"001": "Entrada"} -> {"1": "Entrada"}, the way the codes arrive."""
    if not isinstance(value, dict) or len(value) > 999:
        raise _bad("Lista de nombres no válida")
    clean = {}
    for number, name in value.items():
        number = str(number).strip().upper().lstrip("0")
        if not _NUMBER.match(number):
            raise _bad(f"«{_text(number, 10)}» no es un número de zona, área o usuario")
        if name := _text(name, 60):
            clean[number] = name
    return clean


def _rows(value: Any, fields: dict[str, type], limit: int) -> list[dict[str, Any]]:
    """Rows of an imported file, only with the columns and kinds expected."""
    if not isinstance(value, list) or len(value) > limit:
        raise BadFile("El histórico del archivo no es válido")
    rows = []
    for row in value:
        try:
            clean = {}
            for name, kind in fields.items():
                cell = row[name]
                if kind is str:
                    cell = _text(cell, 4000)
                elif not (cell is None and name in ("atendida", "cerrada")):
                    cell = kind(cell)
                    if not math.isfinite(cell) or abs(cell) > 1e11:
                        raise ValueError
                clean[name] = cell
        except (KeyError, TypeError, ValueError, OverflowError):
            raise BadFile("El histórico del archivo no es válido") from None
        rows.append(clean)
    return rows


class Web:
    def __init__(self, core: Core, ha: HomeAssistant, cameras: Cameras, phone: Phone, absoluta: Any = None) -> None:
        self._cameras, self._phone = cameras, phone
        self._core, self._ha, self._store = core, ha, core.store
        self._abs = absoluta
        self._clients: set[web.WebSocketResponse] = set()
        core.listeners.append(self._broadcast)

    def app(self) -> web.Application:
        app = web.Application(middlewares=[_guard], client_max_size=256 * 1024)
        app.router.add_get("/", self._page)
        app.router.add_static("/static", _STATIC)
        app.router.add_get("/api/estado", self._state)
        app.router.add_get("/api/vivo", self._live)
        app.router.add_get("/api/eventos", self._events)
        app.router.add_get("/api/eventos.csv", self._csv)
        app.router.add_get("/api/cerradas", self._closed)
        app.router.add_post("/api/abonados", self._save_account)
        app.router.add_put(r"/api/abonados/{id:\d+}", self._save_account)
        app.router.add_delete(r"/api/abonados/{id:\d+}", self._delete_account)
        app.router.add_post(r"/api/abonados/{id:\d+}/simulacro", self._drill)
        app.router.add_post(r"/api/abonados/{id:\d+}/alexa", self._try_alexa)
        app.router.add_get(r"/api/abonados/{id:\d+}/camara/{camara}", self._camera)
        app.router.add_get(r"/api/fotos/{id:\d+}", self._photo)
        app.router.add_get(r"/api/incidencias/{id:\d+}", self._record)
        app.router.add_post(r"/api/incidencias/{id:\d+}/bitacora", self._log)
        app.router.add_post(r"/api/incidencias/{id:\d+}/{que:atender|cerrar}", self._incident)
        app.router.add_delete("/api/desconocidos", self._forget)
        app.router.add_get("/api/capturas", self._captures)
        app.router.add_get("/api/capturas.txt", self._captures_file)
        app.router.add_delete("/api/capturas", self._clear_captures)
        app.router.add_put("/api/ajustes", self._settings)
        app.router.add_post("/api/probar_movil", self._try_phone)
        app.router.add_post("/api/exportar", self._export)
        app.router.add_post("/api/importar", self._import)
        app.router.add_get("/api/absoluta", self._abs_state)
        app.router.add_post("/api/absoluta/armar", self._abs_arm)
        app.router.add_post("/api/absoluta/desarmar", self._abs_disarm)
        app.router.add_post("/api/absoluta/borrar", self._abs_clear)
        app.router.add_post("/api/absoluta/anular", self._abs_bypass)
        return app

    async def _run(self, func: Any, *args: Any) -> Any:
        return await self._store.run(func, *args)

    async def _page(self, request: web.Request) -> web.FileResponse:
        return web.FileResponse(_STATIC / "index.html")

    # ── live updates ──
    async def _live(self, request: web.Request) -> web.WebSocketResponse:
        socket = web.WebSocketResponse(heartbeat=25)
        await socket.prepare(request)
        self._clients.add(socket)
        try:
            async for message in socket:
                if message.type == WSMsgType.ERROR:
                    break
        finally:
            self._clients.discard(socket)
        return socket

    async def _broadcast(self, kind: str, data: dict[str, Any]) -> None:
        async def send(client: web.WebSocketResponse) -> None:
            try:
                await asyncio.wait_for(client.send_json({"que": kind, "datos": data}), 5)
            except (ConnectionError, TimeoutError, RuntimeError):
                self._clients.discard(client)

        for client in list(self._clients):
            asyncio.ensure_future(send(client))

    # ── reading ──
    async def _state(self, request: web.Request) -> web.Response:
        accounts = await self._run(self._store.accounts)
        for account in accounts:
            # The key goes in, never out.
            account["cifrado"] = _cipher(account.pop("clave"))
        return web.json_response({
            "ahora": time.time(), "abonados": accounts,
            "incidencias": await self._run(self._store.incidents),
            "desconocidos": await self._run(self._store.unknowns),
            "ajustes": self._core.settings,
            "ha": {"conectado": self._ha.connected, "alarmas": self._ha.panels, "camaras": self._ha.cameras,
                   "altavoces": self._ha.speakers},
            "telefono": self._phone.last,
            "absoluta": bool(self._abs and self._abs.ready),
        })

    # ── Absoluta: control del panel a traves del bridge del add-on BOSS ──
    async def _abs_state(self, request: web.Request) -> web.Response:
        if not (self._abs and self._abs.ready):
            return web.json_response({"error": "El puente con BOSS ABS Install no esta configurado"}, status=400)
        data = await self._abs.state()
        if data is None:
            return web.json_response({"error": "Sin respuesta del add-on BOSS ABS Install"}, status=502)
        if "error" in data:
            return web.json_response(data, status=400)
        data["_slug"] = self._abs.slug
        return web.json_response(data)

    async def _abs_arm(self, request: web.Request) -> web.Response:
        body = await self._json(request)
        res = await self._abs.arm(int(body.get("particion", 0)), str(body.get("modo", "away"))) if self._abs else None
        return self._abs_reply(res)

    async def _abs_disarm(self, request: web.Request) -> web.Response:
        body = await self._json(request)
        res = await self._abs.disarm(int(body.get("particion", 0))) if self._abs else None
        return self._abs_reply(res)

    async def _abs_clear(self, request: web.Request) -> web.Response:
        body = await self._json(request)
        res = await self._abs.clear(str(body.get("accion", "all"))) if self._abs else None
        return self._abs_reply(res)

    async def _abs_bypass(self, request: web.Request) -> web.Response:
        """Anula zonas: {"zona": N} una, o sin zona -> todas las abiertas de la particion."""
        body = await self._json(request)
        if not self._abs:
            return self._abs_reply(None)
        zona = body.get("zona")
        if zona is None:
            res = await self._abs.bypass_open(int(body.get("particion", 0)))
        else:
            res = await self._abs.bypass(int(zona), bool(body.get("anular", True)))
        return self._abs_reply(res)

    @staticmethod
    def _abs_reply(res: Any) -> web.Response:
        if res is None:
            return web.json_response({"error": "El add-on BOSS ABS Install no respondio"}, status=502)
        if isinstance(res, dict) and "error" in res:
            return web.json_response(res, status=400)
        return web.json_response(res)

    @staticmethod
    def _filters(request: web.Request) -> dict[str, Any]:
        query = request.query
        number = lambda name: int(query[name]) if query.get(name, "").isdigit() else None
        return {"before": number("antes"), "account_id": number("abonado"),
                "category": query.get("categoria") or None, "text": query.get("texto", "")[:60] or None}

    async def _events(self, request: web.Request) -> web.Response:
        filters = self._filters(request)
        return web.json_response(await self._run(lambda: self._store.events(100, **filters)))

    async def _closed(self, request: web.Request) -> web.Response:
        return web.json_response(await self._run(self._store.incidents, True))

    async def _csv(self, request: web.Request) -> web.Response:
        filters = self._filters(request)
        rows = await self._run(lambda: self._store.events(20000, **filters))
        out = io.StringIO()
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["Fecha", "Número", "Abonado", "Suceso", "Fin", "Área", "Zona", "Usuario", "Código", "Protocolo", "Prueba"])
        for row in rows:
            cells = [time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(row["ts"])), row["numero"], row["nombre"],
                     row["texto"], "sí" if row["fin"] else "", row["area"], row["zona"], row["usuario"],
                     row["codigo"], row["protocolo"], "sí" if row["prueba"] else ""]
            # A cell that looks like a formula would run when opened in Excel.
            writer.writerow(["'" + c if str(c).startswith(_FORMULA) else c for c in cells])
        return web.Response(body=out.getvalue().encode("utf-8-sig"), headers={
            "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": 'attachment; filename="eventos.csv"'})

    # ── accounts ──
    async def _save_account(self, request: web.Request) -> web.Response:
        data = await self._json(request)
        account_id = int(request.match_info["id"]) if "id" in request.match_info else None
        old = await self._run(self._store.account, account_id) if account_id else None
        if account_id and not old:
            raise _bad("Ese abonado ya no existe", 404)
        values = self._account_values(data)
        try:
            account_id = await self._run(self._store.save_account, values, account_id)
        except sqlite3.IntegrityError:
            raise _bad("Ya hay otro abonado con ese número", 409) from None
        if values["origen"] == "ha" or values["camaras"] or (old and (old["origen"] == "ha" or old["camaras"])):
            await self._ha.reload()
        await self._broadcast("abonados", {})
        return web.json_response({"id": account_id})

    def _account_values(self, data: dict[str, Any]) -> dict[str, Any]:
        """Check an account, typed or imported. Without `clave`, the key stays as it is."""
        source = "ha" if data.get("origen") == "ha" else "ip"
        values: dict[str, Any] = {
            "nombre": _text(data.get("nombre"), 60), "origen": source, "notas": _text(data.get("notas"), 2000),
            "numero": _text(data.get("numero"), 16).upper(), "bentel": int(bool(data.get("bentel"))),
            "en_prueba": int(bool(data.get("en_prueba"))),
            "zonas": _names(data.get("zonas") or {}), "usuarios": _names(data.get("usuarios") or {}),
            "areas": _names(data.get("areas") or {}),
        }
        if not values["nombre"]:
            raise _bad("Falta el nombre")
        if not _NUMBER.match(values["numero"]):
            raise _bad("El número de abonado lleva de 1 a 16 cifras, o letras de la A a la F")
        try:
            values["supervision"] = int(data.get("supervision") or 0)
        except (TypeError, ValueError):
            raise _bad("Los minutos de supervisión no son un número") from None
        if not 0 <= values["supervision"] <= 10080:
            raise _bad("La supervisión va de 0 a 10080 minutos")
        entities = data.get("entidades") or []
        if not isinstance(entities, list) or len(entities) > 50 or not all(isinstance(e, str) and _ENTITY.match(e) for e in entities):
            raise _bad("Lista de alarmas de Home Assistant no válida")
        values["entidades"] = entities if source == "ha" else []
        if source == "ha" and not entities:
            raise _bad("Elige al menos una alarma de Home Assistant")
        values |= self._extras(data)
        if data.get("quitar_clave") or source == "ha":
            values["clave"] = ""
        elif data.get("clave"):
            key = str(data["clave"]).strip()
            pairs = re.sub(r"[\s:-]", "", key)
            if re.fullmatch(r"[0-9A-Fa-f]{32,64}", pairs):
                key = pairs
            try:
                key_options(key)
            except ValueError:
                raise _bad("La clave AES-128 lleva 32 cifras hexadecimales o 16 caracteres") from None
            values["clave"] = "" if set(key) == {"0"} else key
        return values

    @staticmethod
    def _extras(data: dict[str, Any]) -> dict[str, Any]:
        """Contacts, cameras, phone line and voice."""
        contacts = data.get("contactos") or []
        if not isinstance(contacts, list) or len(contacts) > 20:
            raise _bad("La lista de contactos no es válida")
        people = []
        for contact in contacts:
            if not isinstance(contact, dict):
                raise _bad("La lista de contactos no es válida")
            name, phone = _text(contact.get("nombre"), 60), _text(contact.get("telefono"), 20)
            if not name or (phone and not _PHONE.match(phone)):
                raise _bad(f"Revisa el contacto «{name or phone}»: nombre; teléfono; nota")
            people.append({"nombre": name, "telefono": phone, "nota": _text(contact.get("nota"), 100)})
        cameras = data.get("camaras") or {}
        if (not isinstance(cameras, dict) or len(cameras) > 20 or not all(_CAMERA.match(c) for c in cameras)
                or not all(isinstance(z, list) and len(z) <= 50 for z in cameras.values())):
            raise _bad("Lista de cámaras no válida")
        mode, voice = data.get("voz_modo") or "", _text(data.get("voz"), 130)
        if mode and (mode not in _VOICE or not _VOICE[mode].match(voice)):
            raise _bad("El número para hablar con la casa no es válido")
        echo, phrase = str(data.get("alexa") or ""), _text(data.get("alexa_frase"), 100)
        if echo and (not _SPEAKER.match(echo) or not phrase):
            raise _bad("Para llamar por Alexa, elige el Echo y escribe qué se le dice")
        return {"alexa": echo, "alexa_frase": phrase if echo else "", "contactos": people, "direccion": _text(data.get("direccion"), 150),
                "camaras": {c: [t for z in zones if (t := _text(z, 60))] for c, zones in cameras.items()},
                "telefono": int(bool(data.get("telefono"))), "voz_modo": mode, "voz": voice if mode else ""}

    async def _delete_account(self, request: web.Request) -> web.Response:
        await self._run(self._store.delete_account, int(request.match_info["id"]))
        await self._ha.reload()
        await self._broadcast("abonados", {})
        return web.json_response({})

    async def _drill(self, request: web.Request) -> web.Response:
        account = await self._run(self._store.account, int(request.match_info["id"]))
        if not account:
            raise _bad("Ese abonado ya no existe", 404)
        if account["en_prueba"]:
            raise _bad("Está en mantenimiento: quítalo para hacer un simulacro")
        kind = (await self._json(request)).get("tipo")
        event = Event("TEST", "Falta de corriente", AVERIA) if kind == "averia" else Event("TEST", "Robo", ALARMA, name="Zona de prueba")
        await self._core.emit(account, event, "Simulacro", simulated=True)
        return web.json_response({})

    async def _try_alexa(self, request: web.Request) -> web.Response:
        account = await self._run(self._store.account, int(request.match_info["id"]))
        if not account or not account["alexa"]:
            raise _bad("Este abonado no tiene llamada por Alexa", 404)
        if not await self._ha.ask_alexa(account["alexa"], account["alexa_frase"]):
            raise _bad("El Echo no responde en Home Assistant")
        return web.json_response({})

    # ── incidents ──
    async def _incident(self, request: web.Request) -> web.Response:
        incident_id, who = int(request.match_info["id"]), _who(request)
        if request.match_info["que"] == "atender":
            found = await self._run(self._store.attend, incident_id, who)
        else:
            data = await self._json(request)
            result = data.get("resultado")
            if result not in ("falsa", "real", "averia", "prueba"):
                raise _bad("Elige cómo ha terminado")
            found = await self._run(self._store.close_incident, incident_id, who, result, _text(data.get("notas"), 2000))
        if not found:
            raise _bad("Esa incidencia ya no existe", 404)
        await self._core.tell("incidencia", {**found, "nueva": False})
        return web.json_response(found)

    async def _record(self, request: web.Request) -> web.Response:
        found = await self._run(self._store.record, int(request.match_info["id"]))
        if not found:
            raise _bad("Esa incidencia ya no existe", 404)
        return web.json_response(found)

    async def _log(self, request: web.Request) -> web.Response:
        incident = await self._run(self._store.incident, int(request.match_info["id"]))
        data = await self._json(request)
        text = _text(data.get("texto"), 1000)
        if not incident or incident["estado"] == "cerrada":
            raise _bad("La incidencia ya está cerrada", 409)
        if not text or data.get("tipo") not in ("nota", "paso", "llamada"):
            raise _bad("Escribe algo para apuntarlo")
        await self._run(self._store.log, incident["id"], _who(request), data["tipo"], text)
        await self._broadcast("bitacora", {"incidencia_id": incident["id"]})
        return web.json_response({})

    # ── cameras ──
    async def _camera(self, request: web.Request) -> web.Response:
        """A picture taken now, only of the cameras chosen for that account."""
        account = await self._run(self._store.account, int(request.match_info["id"]))
        entity = request.match_info["camara"]
        if not account or entity not in account["camaras"]:
            raise _bad("Esa cámara no es de este abonado", 404)
        photo = await self._ha.photo(entity)
        if not photo:
            raise _bad("La cámara no responde", 404)
        kind, data = photo
        return web.Response(body=data, content_type="image/jpeg" if kind == "jpg" else f"image/{kind}")

    async def _photo(self, request: web.Request) -> web.FileResponse:
        name = await self._run(self._store.photo_file, int(request.match_info["id"]))
        path = self._cameras.folder / name if name else None
        if not path or not await asyncio.to_thread(path.is_file):
            raise _bad("Esa foto ya no está", 404)
        return web.FileResponse(path)

    async def _forget(self, request: web.Request) -> web.Response:
        await self._run(self._store.forget_unknown, request.query.get("numero", ""))
        return web.json_response({})

    # ── captures of unknown protocols ──
    async def _captures(self, request: web.Request) -> web.Response:
        rows = await self._run(self._store.captures)
        for row in rows:
            data = row.pop("datos")
            row["bytes"] = len(data)
            row.setdefault("sentido", "llega")
            row["hex"] = data.hex(" ")
            row["letras"] = "".join(chr(b) if 32 <= b < 127 else "·" for b in data)
        return web.json_response(rows)

    async def _captures_file(self, request: web.Request) -> web.Response:
        """Addresses are left out: this file is meant to be shown to somebody."""
        rows = await self._run(self._store.captures, 4000)
        start = rows[-1]["ts"] if rows else 0
        places = {ip: f"equipo{i}" for i, ip in enumerate(dict.fromkeys(r["ip"] for r in reversed(rows)), 1)}
        lines = [f"{r['ts'] - start:10.3f}  {places[r['ip']]}  puerto {r['puerto']}  "
                 + ("" if r.get("sentido", "llega") == "llega" else f"[{r['sentido']}]  ") + r["datos"].hex(" ") for r in reversed(rows)]
        return web.Response(text="\n".join(lines) + "\n", headers={"Content-Disposition": 'attachment; filename="capturas.txt"'})

    async def _clear_captures(self, request: web.Request) -> web.Response:
        await self._run(self._store.clear_captures)
        return web.json_response({})

    # ── settings ──
    async def _json(self, request: web.Request) -> dict[str, Any]:
        try:
            data = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise _bad("Petición no válida") from None
        if not isinstance(data, dict):
            raise _bad("Petición no válida")
        return data

    async def _settings(self, request: web.Request) -> web.Response:
        await self._run(self._store.save_settings, self._setting_values(await self._json(request)))
        self._core.settings = await self._run(self._store.settings)
        return web.json_response(self._core.settings)

    def _setting_values(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            values = {"tolerancia": int(data["tolerancia"]), "conservar_dias": int(data["conservar_dias"]),
                      "captura": bool(data["captura"]), "fibro_respuestas": bool(data.get("fibro_respuestas", self._core.settings.get("fibro_respuestas"))),
                      "panel_voz": str(data.get("panel_voz") or "/lovelace").strip(),
                      "moviles": [str(m).strip().removeprefix("notify.") for m in data["moviles"] if str(m).strip()]}
        except (KeyError, TypeError, ValueError):
            raise _bad("Algún ajuste no es válido") from None
        if not 20 <= values["tolerancia"] <= 3600 or not 7 <= values["conservar_dias"] <= 3650:
            raise _bad("La tolerancia va de 20 a 3600 segundos y el historial de 7 a 3650 días")
        if not _PANEL.match(values["panel_voz"]) or values["panel_voz"].startswith("//"):
            raise _bad("El panel se escribe como /lovelace o /mi-panel/telefono")
        if len(values["moviles"]) > 10 or not all(NOTIFY_NAME.match(m) for m in values["moviles"]):
            raise _bad("El móvil se escribe como mobile_app_nombre")
        return values

    # ── moving to another receiver ──
    async def _export(self, request: web.Request) -> web.Response:
        data = await self._json(request)
        password = str(data.get("contrasena") or "")
        if password and len(password) < MIN_PASSWORD:
            raise _bad(f"La contraseña lleva al menos {MIN_PASSWORD} caracteres")
        accounts = []
        for account in await self._run(self._store.accounts):
            row = {k: account[k] for k in ACCOUNT_FIELDS}
            if not password and row.pop("clave"):
                row["falta_clave"] = True
            accounts.append(row)
        settings = dict(self._core.settings)
        if not password:
            settings.pop("clave_telefono", None)
        content = {"version": 1, "fecha": time.time(), "abonados": accounts, "ajustes": settings}
        if data.get("historico"):
            content |= await self._run(self._store.history)
        raw = await asyncio.to_thread(pack, content, password)
        if len(raw) > MAX_FILE:
            raise _bad("El histórico ocupa demasiado: exporta sin él")
        return web.Response(body=raw, content_type="application/octet-stream", headers={
            "Content-Disposition": f'attachment; filename="cra-{time.strftime("%Y-%m-%d")}.cra"'})

    async def _import(self, request: web.Request) -> web.Response:
        """Without `aplicar`, only tells what it would do."""
        fields: dict[str, bytes] = {}
        try:
            async for part in await request.multipart():
                body = bytearray()
                while chunk := await part.read_chunk(64 * 1024):
                    body += chunk
                    if len(body) > MAX_FILE:
                        raise _bad("El archivo ocupa demasiado")
                if part.name in ("archivo", "contrasena", "aplicar"):
                    fields[part.name] = bytes(body)
        except (ValueError, AssertionError, AttributeError):
            raise _bad("Petición no válida") from None
        try:
            data = await asyncio.to_thread(unpack, fields.get("archivo", b""), fields.get("contrasena", b"").decode("utf-8", "replace"))
            accounts, without_key = self._imported_accounts(data["abonados"])
            settings = self._imported_settings(data.get("ajustes"))
            history = await asyncio.to_thread(self._imported_history, data)
        except BadFile as err:
            raise _bad(str(err)) from None
        here = {a["numero"]: a for a in await self._run(self._store.accounts)}
        fresh = await self._run(self._store.missing_history, history)
        summary = {
            "nuevos": sum(a["numero"] not in here for a in accounts), "cambiados": sum(a["numero"] in here for a in accounts),
            "eventos": len(fresh["eventos"]), "incidencias": len(fresh["incidencias"]),
            "sin_clave": [f"{a['numero']} {a['nombre']}" for a in accounts
                          if a["numero"] in without_key and not here.get(a["numero"], {}).get("clave")],
        }
        if fields.get("aplicar") == b"1":
            await self._run(self._store.bring_in, accounts, settings, history)
            self._core.settings = await self._run(self._store.settings)
            await self._ha.reload()
            await self._broadcast("abonados", {})
        return web.json_response(summary)

    def _imported_accounts(self, rows: list[Any]) -> tuple[list[dict[str, Any]], set[str]]:
        accounts, without_key = {}, set()
        for row in rows:
            if not isinstance(row, dict):
                raise BadFile("La lista de abonados del archivo no es válida")
            try:
                values = self._account_values({**row, "quitar_clave": "clave" in row and not row["clave"]})
            except web.HTTPException as err:
                raise BadFile(f"Abonado «{_text(row.get('nombre'), 60)}»: {json.loads(err.text)['error']}") from None
            if row.get("falta_clave"):
                without_key.add(values["numero"])
            accounts[values["numero"]] = values
        return list(accounts.values()), without_key

    def _imported_settings(self, saved: Any) -> dict[str, Any]:
        if not isinstance(saved, dict):
            raise BadFile("Los ajustes del archivo no son válidos")
        try:
            # The experiments with Fibro are never switched on by a file.
            values = self._setting_values({**saved, "captura": False, "fibro_respuestas": False})
        except web.HTTPException as err:
            raise BadFile(f"Ajustes: {json.loads(err.text)['error']}") from None
        if re.fullmatch(r"[0-9a-f]{24}", str(saved.get("clave_telefono", ""))):
            values["clave_telefono"] = saved["clave_telefono"]
        return values

    @staticmethod
    def _imported_history(data: dict[str, Any]) -> dict[str, Any]:
        raw = data.get("incidencias") or []
        incidents = _rows(raw, INCIDENT_FIELDS, 200_000)
        for incident, row in zip(incidents, raw, strict=True):
            if incident["tipo"] not in ("alarma", "conexion", "averia") or incident["estado"] not in ("abierta", "atendida", "cerrada"):
                raise BadFile("El histórico del archivo no es válido")
            incident["bitacora"] = _rows(row.get("bitacora") or [], LOG_FIELDS, 10_000)
        return {"eventos": _rows(data.get("eventos") or [], EVENT_FIELDS, 300_000), "incidencias": incidents}

    async def _try_phone(self, request: web.Request) -> web.Response:
        phone = str((await self._json(request)).get("movil", "")).strip().removeprefix("notify.")
        sent = self._ha.connected and await self._ha.notify(phone, {
            "id": 0, "tipo": "alarma", "prueba": 1, "nombre": "Prueba", "texto": "Este móvil recibe los avisos", "ultimo": time.time()})
        if not sent:
            raise _bad("Home Assistant no conoce ese móvil o no responde")
        return web.json_response({})
