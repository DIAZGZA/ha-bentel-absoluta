"""Contact ID over a phone line.

The panel "phones" an Asterisk, which hands us the call with its AGI protocol.
We play the receiver's tones and read the digits. The panel only gets the final
tone once the event is stored, exactly as with the network messages.
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import time
from typing import Any

from .core import Core

_LOGGER = logging.getLogger("cra.tel")
HANDSHAKE = "!1400/100,!0/100,!2300/100"
KISSOFF = "!1400/900"
_HANDSHAKES = 5
_MAX_CALLS = 5
_MAX_SECONDS = 180
# Contact ID borrows keys for its letters, and a zero counts as ten.
_KEYS = {**{str(n): (str(n), n or 10) for n in range(10)},
         "*": ("B", 11), "#": ("C", 12), "A": ("D", 13), "B": ("E", 14), "C": ("F", 15)}


class Hangup(Exception):
    """The panel, or Asterisk, ended the call."""


def decode(keys: str) -> tuple[str, str] | None:
    """16 keys -> (account, "1131 01 015"), or None if they arrived damaged."""
    if len(keys) != 16 or any(k not in _KEYS for k in keys):
        return None
    if sum(_KEYS[k][1] for k in keys) % 15 or keys[4:6] not in ("18", "98"):
        return None
    text = "".join(_KEYS[k][0] for k in keys)
    return text[:4], f"{text[6:10]} {text[10:12]} {text[12:15]}"


class Call:
    """One call, with the few AGI commands that we need."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._reader, self._writer = reader, writer

    async def _line(self, limit: float = 20) -> str:
        try:
            raw = await asyncio.wait_for(self._reader.readline(), limit)
        except (ValueError, TimeoutError) as err:
            raise Hangup from err
        if not raw:
            raise Hangup
        return raw.decode("utf-8", "replace").strip()

    async def start(self) -> dict[str, str]:
        values: dict[str, str] = {}
        while line := await self._line(5):
            name, _, value = line.partition(": ")
            if len(values) < 60:
                values[name] = value
        return values

    async def do(self, command: str) -> int:
        self._writer.write(command.encode() + b"\n")
        await self._writer.drain()
        line = await self._line()
        while line == "HANGUP":
            line = await self._line()
        if not line.startswith("200 result="):
            raise Hangup
        return int(line[11:].split()[0] or 0)

    async def key(self, wait: int) -> str:
        """Next key, or "" when none arrives in `wait` milliseconds."""
        code = await self.do(f"WAIT FOR DIGIT {wait}")
        if code < 0:
            raise Hangup
        return chr(code) if code else ""

    async def play(self, tones: str) -> None:
        await self.do(f'EXEC Playtones "{tones}"')

    async def message(self, first: str) -> str:
        keys = first
        while len(keys) < 16 and (key := await self.key(800)):
            keys += key
        return keys


class Phone:
    def __init__(self, core: Core) -> None:
        self._core, self._calls = core, 0
        self.last: dict[str, Any] = {}

    def _note(self, text: str) -> None:
        self.last = {"ts": time.time(), "texto": text}
        _LOGGER.info("Llamada: %s", text)

    async def __call__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        if self._calls >= _MAX_CALLS:
            writer.close()
            return
        self._calls += 1
        try:
            async with asyncio.timeout(_MAX_SECONDS):
                await self._attend(Call(reader, writer))
        except (Hangup, TimeoutError, OSError):
            pass
        except Exception:
            _LOGGER.exception("Fallo al atender una llamada")
        finally:
            self._calls -= 1
            writer.close()

    async def _attend(self, call: Call) -> None:
        values = await call.start()
        secret = values.get("agi_network_script", "").split("?")[0]
        if not hmac.compare_digest(secret.encode(), self._core.settings["clave_telefono"].encode()):
            _LOGGER.warning("Llamada rechazada: la clave de la línea telefónica no coincide")
            return
        self._note("En curso")
        stored, alarm, previous = 0, False, ""
        try:
            await call.do("ANSWER")
            await call.do("EXEC Wait 1")
            first = ""
            for _ in range(_HANDSHAKES):
                await call.play(HANDSHAKE)
                if first := await call.key(3000):
                    break
            while first:
                keys = await call.message(first)
                found = decode(keys)
                if not found:
                    # No answer: the panel itself repeats what we did not get.
                    self._note(f"Llegan tonos, pero con errores ({len(keys)} de 16)")
                elif keys != previous:
                    is_alarm = await self._core.phone(*found)
                    if is_alarm is None:
                        self._note(f"Abonado {found[0]} sin dar de alta para la línea telefónica")
                        return
                    stored, alarm, previous = stored + 1, alarm or is_alarm, keys
                if found:
                    await call.play(KISSOFF)
                first = await call.key(4000)
            # The dial plan can now connect the panel's loudspeaker with somebody.
            await call.do(f'SET VARIABLE CRA_ALARMA "{int(alarm)}"')
        finally:
            if stored:
                self._note("1 señal recibida" if stored == 1 else f"{stored} señales recibidas")
            elif self.last["texto"] == "En curso":
                self._note("La central no ha enviado ningún tono")
