"""The receiver itself: decides what each signal means and what to answer."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from . import codes, dc09, fibro
from .codes import ALARMA, ARMADO, AVERIA, DESARMADO, INFO, Event
from .store import Store

_LOGGER = logging.getLogger("cra")
_REPEAT_WINDOW = 60  # a panel that missed our reply sends the same thing again
_FIBRO_REPEAT = 45  # seconds: a panel without confirmation starts again some 30 seconds later
_REMEMBER = 900
_PER_IP = 20  # signals per second from one address
_MAX_IPS = 2000
_SAME_ALARM = 120  # seconds for one alarm to arrive by its second path

Listener = Callable[[str, dict[str, Any]], Awaitable[None]]


class Core:
    def __init__(self, store: Store) -> None:
        self.store = store
        self.settings: dict[str, Any] = {}
        self.listeners: list[Listener] = []
        self._recent: dict[tuple, tuple[float, Any]] = {}
        self._locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._buckets: dict[str, tuple[float, float]] = {}
        self._warned: dict[str, float] = {}
        self._alarm_path: dict[int, tuple[float, str]] = {}
        self._fibro = fibro.Tester()
        self._fibro_last: dict[int, tuple[str, float]] = {}
        self.absoluta: Any = None  # puente opcional con el add-on BOSS ABS Install

    async def start(self) -> None:
        self.settings = await self.store.run(self.store.settings)

    async def tell(self, kind: str, data: dict[str, Any]) -> None:
        for listener in self.listeners:
            try:
                await listener(kind, data)
            except Exception:  # a broken listener must never stop the receiver
                _LOGGER.exception("Fallo al repartir %s", kind)

    # ── incoming frames ──
    def allowed(self, ip: str) -> bool:
        """Limit each address, so that nobody can fill the disk."""
        now = time.monotonic()
        tokens, last = self._buckets.get(ip, (_PER_IP, now))
        tokens = min(_PER_IP, tokens + (now - last) * _PER_IP)
        if len(self._buckets) > _MAX_IPS:
            self._buckets.clear()
        self._buckets[ip] = (max(tokens - 1, 0), now)
        return tokens >= 1

    async def _reject(self, number: str, kind: str, ip: str, reason: str) -> None:
        """Log a refused sender, at most once a minute for each reason."""
        mark = f"{number}|{reason}"
        now = time.monotonic()
        if now - self._warned.get(mark, -60) < 60:
            return
        if len(self._warned) > 500:
            self._warned.clear()
        self._warned[mark] = now
        _LOGGER.warning("Señal rechazada del abonado %s: %s", number or "sin número", reason)
        await self.store.run(self.store.unknown, number or "(vacío)", ip, kind, reason)
        await self.tell("desconocido", {})

    async def capture(self, data: bytes, ip: str, port: int, kind: str = "llega") -> None:
        """Keeps what goes through, for whoever wants to study it."""
        if self.settings.get("captura"):
            await self.store.run(self.store.add_capture, ip, port, data[: dc09.MAX_FRAME], kind)
            await self.tell("captura", {})

    async def fibro(self, frame: bytes, ip: str) -> list[tuple[str, bytes]]:
        """One Fibro message. Returns the replies to try, with their names."""
        stored = fibro.valid(frame) and await self._fibro_signal(frame, ip)
        if not (self.settings.get("captura") and self.settings.get("fibro_respuestas")):
            return []
        replies, news = self._fibro.answer(ip, frame, stored, time.monotonic())
        for text in news:
            _LOGGER.warning("Fibro: %s", text)
            await self.capture(b"", ip, fibro.PORT, text)
        return replies

    async def _fibro_signal(self, frame: bytes, ip: str) -> bool:
        """Store the event, if it is one. True when it is safe on disk."""
        found = fibro.contact_id(frame)
        number = found[0] if found else fibro.account(frame)
        account = await self.store.run(self.store.account_by_number, number)
        if not account or account["clave"]:
            if found:
                await self._reject(number, "Fibro", ip, "Llega sin cifrar y el abonado tiene clave" if account
                                   else "Número de abonado sin dar de alta")
            return False
        async with self._locks[account["id"]]:
            now = time.time()
            if not found:
                await self.alive(account, now)
                return False
            # While it is not confirmed, the panel sends the same event again and again.
            text, when = self._fibro_last.get(account["id"], ("", 0.0))
            if text != found[1] or now - when > _FIBRO_REPEAT:
                try:
                    _, [event] = codes.contact_id(f"#{number}|{found[1]}")
                except codes.DataError as err:
                    event = Event("?", f"Mensaje no entendido ({err})", AVERIA)
                await self.emit(account, event, "Fibro", ip, f"[{found[1]}]")
            self._fibro_last[account["id"]] = (found[1], now)
        return True

    async def handle(self, frame: bytes, ip: str, port: int) -> bytes | list[tuple[str, bytes]] | None:
        """Process one frame. Returns the reply, or None to stay silent. Fibro may have several."""
        if not self.allowed(ip):
            return None
        try:
            msg = dc09.parse(frame)
        except dc09.FrameError as err:
            if port != fibro.PORT:
                _LOGGER.debug("Mensaje descartado: %s", err)
            await self.capture(frame, ip, port)
            return await self.fibro(frame, ip) if port == fibro.PORT else None

        account = await self.store.run(self.store.account_by_number, msg.account) if msg.account else None
        if not account:
            # No reply: the panel must know that nobody is looking after it.
            await self._reject(msg.account, msg.kind, ip, "Número de abonado sin dar de alta")
            return None
        key = account["clave"] or None
        if key and not msg.encrypted:
            await self._reject(msg.account, msg.kind, ip, "Llega sin cifrar y el abonado tiene clave")
            return None
        try:
            dc09.open_message(msg, key)
        except dc09.CryptoError:
            await self._reject(msg.account, msg.kind, ip, "La clave de cifrado no coincide" if key else "Llega cifrado y falta la clave")
            return dc09.nak()
        except dc09.FrameError:
            return None
        if msg.encrypted:
            # The time is what stops somebody from replaying an old message.
            if not msg.timestamp or abs(time.time() - msg.timestamp.timestamp()) > self.settings["tolerancia"]:
                await self._reject(msg.account, msg.kind, ip, "La hora de la central no es correcta")
                return dc09.nak()

        async with self._locks[account["id"]]:
            now = time.time()
            mark = (account["id"], msg.seq, msg.kind, msg.data)
            last = self._recent.get(mark)
            if last and (now - last[0] < _REPEAT_WINDOW or (msg.timestamp and last[1] == msg.timestamp)):
                return dc09.ack(msg)
            if msg.kind == "NULL":
                await self.alive(account, now)
            else:
                raw = f'{msg.kind} {msg.seq} [{msg.data}]'
                try:
                    _, events = codes.decode(msg.kind, msg.data)
                except codes.DataError as err:
                    if msg.kind not in ("ADM-CID", "SIA-DCS"):
                        await self.alive(account, now)
                        return dc09.duh(msg)
                    # Better to show something odd than to lose an alarm.
                    events = [Event("?", f"Mensaje no entendido ({err})", AVERIA)]
                for event in events:
                    await self.emit(account, event, msg.kind + (" AES" if msg.encrypted else ""), ip, raw)
            if len(self._recent) > 5000 or any(now - v[0] > _REMEMBER for v in list(self._recent.values())[:1]):
                self._recent = {k: v for k, v in self._recent.items() if now - v[0] < _REMEMBER}
            self._recent[mark] = (now, msg.timestamp)
        # Only now, with everything stored, is the panel told to forget it.
        return dc09.ack(msg)

    async def phone(self, number: str, data: str) -> bool | None:
        """A Contact ID event from the phone line. None if nobody knows the number."""
        account = await self.store.run(self.store.account_by_number, number, True)
        if not account:
            await self._reject(number, "Contact ID", "línea telefónica", "Número de abonado sin dar de alta")
            return None
        _, [event] = codes.contact_id(data)
        async with self._locks[account["id"]]:
            await self.emit(account, event, "Contact ID tel.", "", f"[{data}]")
        return event.category == ALARMA and not event.restore

    # ── events ──
    async def alive(self, account: dict[str, Any], when: float | None = None) -> None:
        """Any signal shows that the panel is still there."""
        if not await self.store.run(self.store.seen, account["id"], when or time.time()):
            await self.tell("vida", {"abonado_id": account["id"], "ts": when or time.time()})
            return
        await self._save(account, Event("SUP", "Comunicación recuperada", INFO), "CRA", "", "", False)
        for incident in await self.store.run(self.store.incidents):
            if incident["abonado_id"] == account["id"] and incident["tipo"] == "conexion":
                closed = await self.store.run(
                    self.store.close_incident, incident["id"], "Automático", "recuperada", "")
                await self.tell("incidencia", {**closed, "nueva": False})

    async def _save(self, account: dict[str, Any], event: Event, protocol: str, ip: str,
                    raw: str, test: bool) -> dict[str, Any]:
        zone = account["zonas"].get(event.zone) or event.name or event.zone
        row = await self.store.run(self.store.add_event, {
            "ts": time.time(), "abonado_id": account["id"], "numero": account["numero"],
            "nombre": account["nombre"], "protocolo": protocol, "codigo": event.code,
            "texto": event.text, "categoria": event.category, "fin": int(event.restore),
            "area": account["areas"].get(event.area, event.area), "zona": zone,
            "usuario": account["usuarios"].get(event.user, event.user),
            "ip": ip, "crudo": raw[:500], "prueba": int(test),
        })
        await self.tell("evento", row)
        return row

    async def emit(self, account: dict[str, Any], event: Event, protocol: str, ip: str = "",
                   raw: str = "", simulated: bool = False,
                   from_panel: bool = True) -> None:
        """Store an event and open an incident when it needs one."""
        test = simulated or bool(account["en_prueba"])
        row = await self._save(account, event, protocol, ip, raw, test)
        if not simulated and from_panel:
            await self.alive(account, row["ts"])
            # Home Assistant knows every area; one phone message only knows its own.
            if event.category in (ARMADO, DESARMADO) and (account["origen"] == "ip" or protocol != "Contact ID tel."):
                await self.store.run(self.store.set_armed, account["id"], event.category)
            # Al desarmar, si esta activado, pedir al bridge BOSS que borre
            # fallos/tampers memorizados para que el proximo armado no se bloquee.
            if event.category == DESARMADO and self.absoluta is not None and getattr(self.absoluta, "auto_borrar", False):
                asyncio.create_task(self.absoluta.auto_clear())
        if event.restore or event.category not in (ALARMA, AVERIA):
            return
        if event.category == ALARMA and not test:
            # The same alarm by a second path is logged, but not announced again.
            path = "tel" if protocol == "Contact ID tel." else "red" if ip else "ha"
            when, first = self._alarm_path.get(account["id"], (0.0, path))
            if first != path and time.time() - when < _SAME_ALARM:
                return
            self._alarm_path[account["id"]] = (time.time(), path)
        text = row["texto"] + (f", {row['zona']}" if row["zona"] else "")
        await self.incident(account, "alarma" if event.category == ALARMA else "averia", text, row["ts"], test,
                            [event.zone, row["zona"]])

    async def incident(self, account: dict[str, Any], kind: str, text: str, when: float, test: bool,
                       zones: list[str] | None = None) -> None:
        # "En prueba" = the installer is working there: log it, do not call anybody.
        if test and account["en_prueba"]:
            return
        found, fresh = await self.store.run(self.store.raise_incident, account, kind, text, when, test)
        await self.tell("incidencia", {**found, "nueva": fresh, "zonas": zones or []})

    async def watch(self) -> None:
        """Supervision: notice the panels that stop calling."""
        purged = 0.0
        started = time.time()
        while True:
            await asyncio.sleep(15)
            try:
                now = time.time()
                # After a restart, give every panel time to call again.
                if now - started < 120:
                    continue
                for row in await self.store.run(self.store.silent, now):
                    account = await self.store.run(self.store.account, row["id"])
                    text = f"Sin comunicación desde hace más de {row['supervision']} min"
                    saved = await self._save(account, Event("SUP", text, AVERIA), "CRA", "", "", False)
                    await self.incident(account, "conexion", text, saved["ts"], bool(account["en_prueba"]))
                if now - purged > 86400:
                    purged = now
                    await self.store.run(self.store.purge, self.settings["conservar_dias"])
                    await self.tell("purga", {})
            except Exception:  # supervision has to keep running whatever happens
                _LOGGER.exception("Fallo en la supervisión")


class UdpReceiver(asyncio.DatagramProtocol):
    def __init__(self, core: Core, port: int) -> None:
        self._core, self._port = core, port
        self._tasks: set[asyncio.Task] = set()

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self._transport = transport

    def datagram_received(self, data: bytes, addr: tuple) -> None:
        if len(self._tasks) < 200 and data:
            task = asyncio.ensure_future(self._answer(data, addr))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

    async def _answer(self, data: bytes, addr: tuple) -> None:
        try:
            reply = await self._core.handle(data, addr[0], self._port)
            if isinstance(reply, bytes):
                self._transport.sendto(reply, addr)
                return
            for i, (name, one) in enumerate(reply or []):
                if i:
                    await asyncio.sleep(fibro.GAP)
                self._transport.sendto(one, addr)
                await self._core.capture(one, addr[0], self._port, f"sale {name}")
        except Exception:
            _LOGGER.exception("Fallo al recibir por UDP")


class TcpReceiver:
    def __init__(self, core: Core, port: int) -> None:
        self._core, self._port, self._open = core, port, 0

    async def __call__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        ip = (writer.get_extra_info("peername") or ("",))[0]
        if self._open >= 200:
            writer.close()
            return
        self._open += 1
        buffer = b""
        try:
            while data := await asyncio.wait_for(reader.read(2048), 900):
                frames, buffer = dc09.split_frames(buffer + data)
                for frame in frames:
                    if reply := await self._core.handle(frame, ip, self._port):
                        writer.write(reply)
                        await asyncio.wait_for(writer.drain(), 15)
        except (TimeoutError, OSError):
            pass
        except Exception:
            _LOGGER.exception("Fallo al recibir por TCP")
        finally:
            self._open -= 1
            writer.close()
