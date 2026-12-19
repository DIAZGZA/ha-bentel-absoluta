"""Link with Home Assistant: reads its alarm panels and passes on our events."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from typing import Any

import aiohttp

from .codes import ALARMA, ARMADO, AVERIA, DESARMADO, INFO, Event
from .core import Core

_LOGGER = logging.getLogger("cra.ha")
_GONE = ("unavailable", "unknown")
_STATES = {
    "armed_away": "Armado total", "armed_home": "Armado parcial", "armed_night": "Armado noche",
    "armed_vacation": "Armado vacaciones", "armed_custom_bypass": "Armado con zonas anuladas",
}
_BENTEL_EVENT = "bentel_absoluta_event"
_BENTEL_DISARM = re.compile("desarm|disarm|disinser|désarm", re.I)
_ACCESS_AGAIN = 1800  # seconds: Home Assistant itself enters the panel every few minutes to read it
_CAMERA_GONE = 300  # seconds before saying that a camera is down
_MAX_PHOTO = 4 * 1024 * 1024
_PHOTO_KINDS = {"image/jpeg": "jpg", "image/jpg": "jpg", "image/png": "png", "image/webp": "webp"}
_CALM = 600  # seconds without alarm signals before Alexa may call again for the same incident
NOTIFY_NAME = re.compile(r"^[a-z0-9_]{1,100}$")


def in_order(cameras: dict[str, list[str]], zones: list[str]) -> list[str]:
    """The cameras that look at the zones in alarm go first."""
    wanted = {z.strip().lstrip("0").casefold() for z in zones if z}
    return sorted(cameras, key=lambda entity: not any(
        name.strip().lstrip("0").casefold() in wanted for name in cameras[entity]))


class HomeAssistant:
    def __init__(self, core: Core) -> None:
        self._core = core
        self._token = os.environ.get("SUPERVISOR_TOKEN", "")
        self._base = os.environ.get("CRA_HA_URL", "http://supervisor/core")
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._session: aiohttp.ClientSession | None = None
        self._id = 0
        self._again = False
        self.connected = False
        self.panels: dict[str, dict[str, str]] = {}
        self.cameras: dict[str, dict[str, str]] = {}
        self.speakers: dict[str, dict[str, str]] = {}
        self._camera_gone: dict[str, float] = {}
        self._last: dict[str, str] = {}
        self._bentel_alarm: dict[int, float] = {}
        self._bentel_access: dict[tuple[int, str], float] = {}
        self._alarm_seen: dict[int, float] = {}
        self._tasks: set[asyncio.Task] = set()
        core.listeners.append(self._on_core)

    async def run(self) -> None:
        if not self._token:
            _LOGGER.info("Sin Home Assistant: solo se reciben señales por red")
            return
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(
            headers={"Authorization": f"Bearer {self._token}"}, timeout=timeout
        ) as self._session:
            life = asyncio.create_task(self._signs_of_life())
            wait = 5
            try:
                while True:
                    try:
                        await self._listen()
                        wait = 5
                    except Exception as err:  # this link must always come back
                        _LOGGER.warning("Home Assistant no responde (%s); se reintenta", type(err).__name__)
                        wait = min(wait * 2, 60)
                    self.connected = False
                    # Anything that happens in between would be lost.
                    await asyncio.sleep(0 if self._again else wait)
                    self._again = False
            finally:
                life.cancel()

    async def reload(self) -> None:
        """The accounts changed: connect again at once with the new list."""
        self._again = True
        if self._ws and not self._ws.closed:
            await self._ws.close()

    async def _send(self, **message: Any) -> int:
        self._id += 1
        await self._ws.send_json({"id": self._id, **message})
        return self._id

    async def _listen(self) -> None:
        async with self._session.ws_connect(
            self._base.replace("http", "ws", 1) + "/websocket", heartbeat=30, max_msg_size=0
        ) as self._ws:
            await self._ws.receive_json()
            await self._ws.send_json({"type": "auth", "access_token": self._token})
            if (await self._ws.receive_json())["type"] != "auth_ok":
                raise ValueError("auth")
            accounts = await self._core.store.run(self._core.store.accounts)
            entities = sorted({e for a in accounts if a["origen"] == "ha" for e in a["entidades"]} | {c for a in accounts for c in a["camaras"]})
            first = await self._send(type="get_states")
            bentel = await self._send(type="subscribe_events", event_type=_BENTEL_EVENT)
            # Only the chosen panels: the full stream of a big home is heavy.
            changes = await self._send(
                type="subscribe_trigger", trigger={"platform": "state", "entity_id": entities}
            ) if entities else 0
            async for raw in self._ws:
                if raw.type != aiohttp.WSMsgType.TEXT:
                    break
                message = raw.json()
                if message["id"] == first and message["type"] == "result":
                    await self._first_states(message.get("result") or [])
                elif message["type"] == "event" and message["id"] == bentel:
                    await self._bentel(message["event"]["data"])
                elif message["type"] == "event" and message["id"] == changes:
                    state = message["event"]["variables"]["trigger"].get("to_state")
                    if state:
                        await self._changed(state)

    async def _first_states(self, states: list[dict[str, Any]]) -> None:
        self.panels, self.cameras, self.speakers = {}, {}, {}
        for state in states:
            entity = state["entity_id"]
            if entity.startswith("camera."):
                self._camera(state)
            if entity.startswith("media_player."):
                self.speakers[entity] = {"nombre": state["attributes"].get("friendly_name") or entity}
            if entity.startswith("alarm_control_panel."):
                name = state["attributes"].get("friendly_name") or entity
                self.panels[entity] = {"nombre": name, "estado": state["state"]}
        self.connected = True
        _LOGGER.info("Conectado a Home Assistant, %d alarmas", len(self.panels))
        for entity, panel in self.panels.items():
            if panel["estado"] in _GONE:
                continue
            known = self._last.get(entity)
            if known is None and panel["estado"] != "triggered":
                self._last[entity] = panel["estado"]
            elif known != panel["estado"]:
                await self._apply(entity, panel["estado"])
        await self._refresh_armed()

    async def _changed(self, state: dict[str, Any]) -> None:
        entity, value = state["entity_id"], state["state"]
        if entity.startswith("camera."):
            self._camera(state)
            return
        name = state["attributes"].get("friendly_name") or entity
        self.panels[entity] = {"nombre": name, "estado": value}
        if value not in _GONE and self._last.get(entity) != value:
            await self._apply(entity, value)
            await self._refresh_armed()

    def _camera(self, state: dict[str, Any]) -> None:
        name = state["attributes"].get("friendly_name") or state["entity_id"]
        self.cameras[state["entity_id"]] = {"nombre": name, "estado": state["state"]}

    async def _watch_cameras(self) -> None:
        """A camera that stops working is a fault, just like a silent panel."""
        now = time.monotonic()
        for account in await self._core.store.run(self._core.store.accounts):
            for entity in account["camaras"]:
                camera = self.cameras.get(entity, {"nombre": entity, "estado": "unavailable"})
                since = self._camera_gone.get(entity)
                if camera["estado"] not in _GONE:
                    if since == 0:
                        await self._core.emit(account, Event("CAM", "Cámara recuperada", INFO, name=camera["nombre"]),
                                              "Cámara", from_panel=False)
                    self._camera_gone.pop(entity, None)
                elif since is None:
                    self._camera_gone[entity] = now
                elif since and now - since >= _CAMERA_GONE:
                    self._camera_gone[entity] = 0  # already said
                    await self._core.emit(account, Event("CAM", "Cámara sin conexión", AVERIA, name=camera["nombre"]),
                                          "Cámara", from_panel=False)

    async def photo(self, entity: str) -> tuple[str, bytes] | None:
        """(file type, picture) of a camera, taken now."""
        if not self._session:
            return None
        try:
            async with self._session.get(f"{self._base}/api/camera_proxy/{entity}") as reply:
                kind = _PHOTO_KINDS.get(reply.content_type)
                if reply.status != 200 or not kind:
                    return None
                data = bytearray()
                async for chunk in reply.content.iter_chunked(65536):
                    data += chunk
                    if len(data) > _MAX_PHOTO:
                        return None
                return (kind, bytes(data)) if data else None
        except (aiohttp.ClientError, TimeoutError, OSError):
            return None

    async def _accounts(self) -> list[dict[str, Any]]:
        return [a for a in await self._core.store.run(self._core.store.accounts) if a["origen"] == "ha"]

    async def _apply(self, entity: str, value: str) -> None:
        self._last[entity] = value
        for account in await self._accounts():
            if entity not in account["entidades"]:
                continue
            area = self.panels[entity]["nombre"]
            if value == "triggered":
                # The Bentel notice already said the same, and with the zone.
                if time.monotonic() - self._bentel_alarm.get(account["id"], -999) < 90:
                    continue
                event = Event("triggered", "Alarma", ALARMA, area=area)
            elif account["bentel"]:
                continue
            elif value in _STATES:
                event = Event(value, _STATES[value], ARMADO, area=area)
            elif value == "disarmed":
                event = Event(value, "Desarmado", DESARMADO, area=area)
            else:
                continue
            await self._core.emit(account, event, "Home Assistant")

    async def _refresh_armed(self) -> None:
        for account in await self._accounts():
            values = [self._last[e] for e in account["entidades"] if e in self._last]
            armed = [v for v in values if v != "disarmed"]
            if values:
                state = "desarmado" if not armed else "armado" if len(armed) == len(values) else "parcial"
                if state != account["armado"]:
                    await self._core.store.run(self._core.store.set_armed, account["id"], state)
                    await self._core.tell("vida", {"abonado_id": account["id"]})

    async def _bentel(self, data: dict[str, Any]) -> None:
        """Notices of the ha-bentel-absoluta integration, with zone and user."""
        kind = data.get("event_type")
        area = (data.get("partition_text") or "").strip("() ")
        who = (data.get("who_text") or "").strip()
        for account in await self._accounts():
            if not account["bentel"]:
                continue
            if kind == 0:
                self._bentel_alarm[account["id"]] = time.monotonic()
                event = Event("0", "Alarma", ALARMA, area=area, name=who)
            elif kind == 255:
                event = Event("255", "Armado", ARMADO, area=area, user=who)
            elif kind == 3 and not _BENTEL_DISARM.search(data.get("text") or ""):
                # "Valid code": somebody got in. It says nothing about the alarm.
                mark, now = (account["id"], who), time.monotonic()
                last, self._bentel_access[mark] = self._bentel_access.get(mark), now
                if last is not None and now - last < _ACCESS_AGAIN:
                    continue
                event = Event("3", "Acceso de usuario", INFO, area=area, user=who)
            elif kind in (3, 254):
                event = Event(str(kind), "Desarmado", DESARMADO, area=area, user=who)
            else:
                event = Event(str(kind), data.get("text") or "Aviso de la central", INFO, area=area, user=who)
            await self._core.emit(account, event, "Bentel")
        await self._refresh_armed()

    async def _signs_of_life(self) -> None:
        """A panel that Home Assistant can read counts as alive."""
        while True:
            await asyncio.sleep(60)
            if not self.connected:
                continue
            try:
                for account in await self._accounts():
                    if any(self.panels.get(e, {}).get("estado", "unknown") not in _GONE for e in account["entidades"]):
                        await self._core.alive(account)
                await self._watch_cameras()
            except Exception:
                _LOGGER.exception("Fallo al comprobar las alarmas de Home Assistant")

    # ── outgoing ──
    async def _post(self, path: str, data: dict[str, Any]) -> bool:
        try:
            async with self._session.post(f"{self._base}/api/{path}", json=data) as reply:
                if reply.status < 400:
                    return True
                _LOGGER.warning("Home Assistant rechaza %s: %s", path, reply.status)
        except (aiohttp.ClientError, TimeoutError, OSError) as err:
            _LOGGER.warning("No se pudo enviar %s: %s", path, type(err).__name__)
        return False

    async def _on_core(self, kind: str, data: dict[str, Any]) -> None:
        if not self._session or kind not in ("evento", "incidencia"):
            return
        # Only a signal carries zones; attending or closing an incident does not.
        calls = False
        if kind == "incidencia" and "zonas" in data and data["tipo"] == "alarma" and not data["prueba"]:
            last = self._alarm_seen.get(data["id"])
            self._alarm_seen[data["id"]] = data["ultimo"]
            calls = data["avisos"] == 1 or (last is not None and data["ultimo"] - last > _CALM)
        if calls:
            call = asyncio.create_task(self._call_through_alexa(data["id"], data["abonado_id"]))
            self._tasks.add(call)
            call.add_done_callback(self._tasks.discard)
        # In its own task, so a slow Home Assistant never delays a panel's reply.
        task = asyncio.create_task(self._pass_on(kind, dict(data)))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _pass_on(self, kind: str, data: dict[str, Any]) -> None:
        zones = data.pop("zonas", [])
        for private in ("ip", "crudo"):
            data.pop(private, None)
        await self._post(f"events/cra_receptora_{kind}", data)
        if kind == "incidencia" and data["nueva"] and data["estado"] == "abierta" and data["tipo"] != "averia":
            account = await self._core.store.run(self._core.store.account, data["abonado_id"])
            cameras = in_order(account["camaras"], zones) if account else []
            for phone in self._core.settings["moviles"]:
                await self.notify(phone, data, cameras[0] if cameras else None)

    async def _call_through_alexa(self, incident_id: int, account_id: int) -> None:
        account = await self._core.store.run(self._core.store.account, account_id)
        if not account or not account["alexa"]:
            return
        sent = await self.ask_alexa(account["alexa"], account["alexa_frase"])
        note = f"Se pide a Alexa: «{account['alexa_frase']}»" if sent else "No se ha podido pedir la llamada a Alexa"
        await self._core.store.run(self._core.store.log, incident_id, "Automático", "nota", note)
        await self._core.tell("bitacora", {"incidencia_id": incident_id})

    async def ask_alexa(self, entity: str, phrase: str) -> bool:
        """Alexa Media Player passes the phrase on as if somebody had said it.

        True only means that Home Assistant took it: nobody tells us if the call was made.
        """
        if not self._session:
            return False
        try:
            # Home Assistant accepts orders for a speaker that is off, and drops them.
            async with self._session.get(f"{self._base}/api/states/{entity}") as reply:
                if reply.status != 200 or (await reply.json())["state"] == "unavailable":
                    return False
        except (aiohttp.ClientError, TimeoutError, OSError):
            return False
        return await self._post("services/media_player/play_media", {
            "entity_id": entity, "media_content_type": "custom", "media_content_id": phrase})

    async def notify(self, phone: str, incident: dict[str, Any], camera: str | None = None) -> bool:
        if not NOTIFY_NAME.match(phone):
            return False
        alarm = incident["tipo"] == "alarma"
        title = ("SIMULACRO · " if incident["prueba"] else "") + ("ALARMA" if alarm else "SIN COMUNICACIÓN")
        extra: dict[str, Any] = {"tag": f"cra_receptora_{incident['id']}", "group": "cra", "ttl": 0, "priority": "high"}
        if alarm:
            # iPhone and Android read different keys and ignore the rest.
            extra["push"] = {"interruption-level": "critical", "sound": {"name": "default", "critical": 1, "volume": 1.0}}
            extra["channel"] = "alarm_stream"
            if camera:
                # The phone asks Home Assistant for the picture, with its own login.
                extra["image"] = f"/api/camera_proxy/{camera}"
        return await self._post(f"services/notify/{phone}", {
            "title": f"{'🚨' if alarm else '⚠️'} {title} · {incident['nombre']}",
            "message": f"{incident['texto']}. {time.strftime('%H:%M', time.localtime(incident['ultimo']))}",
            "data": extra,
        })
