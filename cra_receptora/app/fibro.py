"""Fibro (Sur-Gard), as far as it has been worked out from two real Bentel ABS-IP.

Nobody has published the protocol. A message:

     0- 4   Fibro account (factory value 0000FFFFFF)
     5      7e
     6- 7   length, counted from the 7e
     8- 9   type
    10-13   number of the message: goes up by one only when our answer is accepted
    16-17   counter, in seconds
    18      flags: copied in the answer. In an event, 20 changes from one try to the next
    19-20   checksum: sum of all the bytes from the 7e, leaving out these two
    21-58   MAC, version and MAC again as text
    59-74   only in events: Contact ID, 16 digits, with its own check digit

    10 30   greeting, repeated for ever until it gets 10 31
    10 40   seen after some greetings, gets 10 41
    10 32   supervision, gets 10 33
    11 18   event. 10 31 only says that the packet got here: the number goes up, but five
            seconds later the same event comes again, four times in all. What says that the
            event has been noted is NOT known.

The answers known are the header alone. For the events, Tester looks for the right one: with
each copy it tries another set of answers, and sees whether the panel stops repeating it.
"""

from __future__ import annotations

PORT = 3061
GREETING, EVENT = b"\x10\x30", b"\x11\x18"
KNOWN = (GREETING, b"\x10\x40", b"\x10\x32")
GAP = 0.6  # seconds between the answers to one message: the panel repeats an event every five
COPIES = 4  # times that the panel sends an event before giving up
_FOLLOWERS = 6
_SAME = 8  # seconds: a copy that comes later than this is another event
_HEADER = 21
_SENDER = 59


def checksum(f: bytes) -> int:
    return (sum(f[5:19]) + sum(f[_HEADER:])) & 0xFFFF


def valid(f: bytes) -> bool:
    return (len(f) >= _HEADER and f[5] == 0x7E and int.from_bytes(f[6:8], "big") == len(f) - 5
            and int.from_bytes(f[19:21], "big") == checksum(f))


def account(f: bytes) -> str:
    return f[:5].hex().upper().lstrip("0")


def contact_id(f: bytes) -> tuple[str, str] | None:
    """Event -> (account, "1131 01 015"). None if it is not one, or it arrived damaged."""
    if f[8:10] != EVENT or len(f) != _SENDER + 16:
        return None
    text = f[_SENDER:].decode("ascii", "replace").upper()
    if any(c not in "0123456789ABCDEF" for c in text) or text[4:6] not in ("18", "98"):
        return None
    if sum(int(c, 16) or 10 for c in text) % 15:
        return None
    return text[:4], f"{text[6:10]} {text[10:12]} {text[12:15]}"


def build(f: bytes, kind: bytes, flag: int | None = None, body: bytes = b"") -> bytes:
    """The header of what came in with another type, with its length and checksum right."""
    out = bytearray(f[:_HEADER] + body)
    out[6:8] = (len(out) - 5).to_bytes(2, "big")
    out[8:10] = kind
    if flag is not None:
        out[18] = flag
    out[19:21] = checksum(out).to_bytes(2, "big")
    return bytes(out)


def _forms() -> tuple[dict, list[tuple[str, ...]]]:
    def form(kind: str, flag=None, start=_HEADER, end=_HEADER, body: str = "", number=None):
        def make(f: bytes) -> bytes:
            if number is not None:
                f = f[:10] + number(int.from_bytes(f[10:14], "big")).to_bytes(4, "big") + f[14:]
            return build(f, bytes.fromhex(kind), flag, f[start:end] + bytes.fromhex(body))
        return make

    received = {"10 31": form("1031")}
    # After 10 31, when the packet is already accepted.
    after = {
        "11 19": form("1119"), "11 19 + 06": form("1119", body="06"), "11 18 + 06": form("1118", body="06"),
        "11 06": form("1106"), "11 18": form("1118"), "11 19 entero": form("1119", end=None),
        "11 18 entero": form("1118", end=None), "11 18 con evento": form("1118", start=_SENDER, end=None),
        "11 19 con equipo": form("1119", end=_SENDER), "10 19": form("1019"), "11 31": form("1131"),
        "10 06": form("1006"),
        "11 19 numero 0": form("1119", number=lambda n: 0), "11 19 numero 1": form("1119", number=lambda n: 1),
        "11 19 numero +1": form("1119", number=lambda n: n + 1),
        "11 18 + 06 numero 0": form("1118", body="06", number=lambda n: 0),
        "11 18 + 06 numero 1": form("1118", body="06", number=lambda n: 1),
        "11 18 + 06 numero +1": form("1118", body="06", number=lambda n: n + 1),
        "11 19 / 00": form("1119", 0x00), "11 19 / 80": form("1119", 0x80), "11 19 / 04": form("1119", 0x04),
        "11 19 / 05": form("1119", 0x05), "11 19 / cambiado": lambda f: build(f, b"\x11\x19", f[18] ^ 0x20),
        "11 06 entero": form("1106", end=None),
        "11 19 + 00": form("1119", body="00"), "11 19 + 01": form("1119", body="01"),
        "11 18 + 00": form("1118", body="00"), "11 18 + 01": form("1118", body="01"),
    }
    after |= {f"{k[:2]} {k[2:]}": form(k) for k in (
        "1130", "1133", "1141", "1018", "111a", "1198", "1199", "9118", "9119", "1218", "1219", "1100", "1101", "1111")}
    # Instead of 10 31: one answer that could say both things.
    alone = {
        "10 31 + 06": form("1031", body="06"), "10 31 con evento": form("1031", start=_SENDER, end=None),
        "10 31 entero": form("1031", end=None), "10 31 con equipo": form("1031", end=_SENDER),
        "10 31 / 00": form("1031", 0x00), "10 31 / 80": form("1031", 0x80), "10 31 / 05": form("1031", 0x05),
        "10 31 / cambiado": lambda f: build(f, b"\x10\x31", f[18] ^ 0x20),
    }
    names = list(after)
    sets = [("10 31", *names[i:i + _FOLLOWERS]) for i in range(0, len(names), _FOLLOWERS)]
    # First the likely ones of each kind.
    sets[1:1] = [(name,) for name in list(alone)[:2]]
    return received | after | alone, sets + [(name,) for name in list(alone)[2:]]


FORMS, SETS = _forms()


class _Search:
    """What is known about the answer to the events of one panel."""

    def __init__(self) -> None:
        self.pool = list(SETS)
        self.rest: list[tuple[str, ...]] = []  # to go back to, if what seemed right was not
        self.sent: tuple[str, ...] = ()
        self.event = b""
        self.when = 0.0
        self.copies = 0
        self.good = 0

    def _worked(self) -> str | None:
        sent, self.sent = self.sent, ()
        if len(sent) > 2:
            self.rest = [s for s in self.pool if s != sent]
            self.pool = [(sent[0], name) for name in sent[1:]]
            return "la central ha dejado de repetir el evento. Es una de estas: " + ", ".join(sent[1:])
        self.rest = self.rest or [s for s in self.pool if s != sent]
        self.pool, self.good = [sent], self.good + 1
        if self.good > 2:
            return None
        return f"evento {'confirmado' if self.good == 2 else 'que parece confirmado'} con «{' y '.join(sent)}»"

    def _failed(self) -> str | None:
        self.good = 0
        self.pool = [s for s in self.pool if s != self.sent]
        self.sent = ()
        if not self.pool and self.rest:
            self.pool, self.rest = self.rest, []
            return "era una coincidencia: sigue la búsqueda"
        if not self.pool:
            self.pool = list(SETS)
            return "ninguna respuesta ha servido: se empieza otra vez"
        return None

    def quiet(self, now: float) -> str | None:
        """Any message, when enough time has gone by: the event is not being repeated."""
        if not self.sent or now - self.when <= _SAME:
            return None
        if self.copies < COPIES:
            return self._worked()
        self.sent = ()  # it was the last copy: there is no way to know
        return None

    def next(self, event: bytes, now: float) -> tuple[tuple[str, ...], str | None]:
        news = None
        if event == self.event and now - self.when <= _SAME:
            self.copies += 1
            if self.sent:
                news = self._failed()
        else:
            self.copies = 1
        self.event, self.when, self.sent = event, now, self.pool[0]
        return self.sent, news


class Tester:
    def __init__(self) -> None:
        self._kinds: dict[str, set[str]] = {}
        self._search: dict[str, _Search] = {}

    def answer(self, ip: str, f: bytes, stored: bool, now: float) -> tuple[list[tuple[str, bytes]], list[str]]:
        """Returns the replies, with their names, and what is new. An event that was not
        stored gets no answer: the panel must know that nobody has seen it."""
        kind = f[8:10] if valid(f) else b""
        news = []
        name = kind.hex(" ") or "desconocido"
        kinds = self._kinds.setdefault(ip, set())
        if name not in kinds:
            kinds.add(name)
            news.append(f"tipo nuevo {name}")
        if not kind:
            return [], news
        if len(self._search) > 50:
            self._search.clear()
        search = self._search.setdefault(ip, _Search())
        if found := search.quiet(now):
            news.append(found)
        if kind in KNOWN:
            reply = bytes((kind[0], kind[1] + 1))
            return [(reply.hex(" "), build(f, reply))], news
        if kind == EVENT and stored:
            names, found = search.next(f[_SENDER:], now)
            return [(n, FORMS[n](f)) for n in names], news + ([found] if found else [])
        return [], news
