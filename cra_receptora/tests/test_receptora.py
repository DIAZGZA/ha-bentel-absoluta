"""Protocol, storage and network tests. Run: python -m pytest cra_receptora/tests"""

import asyncio
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
from app import codes, dc09, fibro, transfer  # noqa: E402
from app.core import Core, TcpReceiver, UdpReceiver  # noqa: E402
from app.store import INCIDENT_FIELDS, Store  # noqa: E402

KEY = "00112233445566778899AABBCCDDEEFF"


def account(**extra):
    return {"numero": "1234", "nombre": "Casa de campo", "origen": "ip", "clave": "", "supervision": 5,
            "entidades": [], "bentel": 0, "zonas": {"15": "Salón"}, "usuarios": {"1": "Ana"},
            "areas": {"1": "Interior"}, "notas": "", "en_prueba": 0, **extra}


class Box:
    """A receiver with its own database and one account."""

    def __init__(self, tmp_path, **extra):
        self.extra, self.path, self.told = extra, tmp_path, []

    async def __aenter__(self):
        self.store = Store(str(self.path / "t.db"))
        self.core = Core(self.store)
        await self.core.start()
        self.id = await self.store.run(self.store.save_account, account(**self.extra))

        async def listen(kind, data):
            self.told.append((kind, data))

        self.core.listeners.append(listen)
        return self

    async def __aexit__(self, *exc):
        await self.store.close()

    async def send(self, *args, **kwargs):
        return await self.core.handle(dc09.build(*args, **kwargs), "10.0.0.9", 9500)

    async def events(self):
        return await self.store.run(self.store.events)

    async def incidents(self):
        return await self.store.run(self.store.incidents)


# ── protocol ──
def test_envelope():
    body = b'"SIA-DCS"6002L0#AAA[|Nri1/CL501]_14:12:04,09-25-2019'
    msg = dc09.parse(dc09.wrap(body))
    assert (msg.kind, msg.seq, msg.account, msg.encrypted) == ("SIA-DCS", "6002", "AAA", False)


@pytest.mark.parametrize("key", [None, KEY, KEY + KEY[:16], KEY * 2])
@pytest.mark.parametrize("data", ["#1234|1131 01 015", "#1234|Nri1/BA15", "", "#1234|" + "X" * 9])
def test_round_trip(key, data):
    msg = dc09.open_message(dc09.parse(dc09.build("ADM-CID", 7, "1234", data, key)), key)
    assert msg.data == data
    assert abs((msg.timestamp - datetime.now(timezone.utc)).total_seconds()) < 3


@pytest.mark.parametrize("kind,inside,code", [
    ("ADM-CID", "|1131 01 015]", "1131"), ("ADM-CID", "|#1234|1131 01 015]", "1131"), ("ADM-CID", "#1234|1131 01 015]", "1131"),
    ("SIA-DCS", "|Nri1/BA15]", "BA"), ("SIA-DCS", "|#1234|Nri1/BA15][Vhttp://x/1.jpg]", "BA"), ("NULL", "]", None), ("NULL", "|]", None),
])
def test_ways_of_filling_the_encrypted_block(kind, inside, code):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    plain = (inside + dc09.stamp()).encode()
    plain = b"0" * (16 - len(plain) % 16) + plain
    enc = Cipher(algorithms.AES(bytes.fromhex(KEY)), modes.CBC(bytes(16))).encryptor()
    frame = dc09.wrap(f'"*{kind}"0001L0#1234['.encode() + enc.update(plain).hex().encode())
    msg = dc09.open_message(dc09.parse(frame), KEY)
    assert msg.timestamp
    if code:
        _, [event] = codes.decode(msg.kind, msg.data)
        assert (event.code, event.zone) == (code, "15")
    else:
        assert msg.data == ""


def test_damaged_and_wrong_key():
    frame = bytearray(dc09.build("ADM-CID", 1, "1234", "#1234|1131 01 015"))
    frame[30] ^= 1
    with pytest.raises(dc09.FrameError):
        dc09.parse(bytes(frame))
    good = dc09.build("ADM-CID", 1, "1234", "#1234|1131 01 015", KEY)
    for _ in range(50):
        with pytest.raises(dc09.CryptoError):
            dc09.open_message(dc09.parse(good), "F" * 32)


@pytest.mark.parametrize("junk", [b"", b"\r", b"\n\r", b"GET / HTTP/1.1\r\n", b"\x00" * 5000, b"\n00000000\r", bytes(range(256))])
def test_junk(junk):
    with pytest.raises(dc09.FrameError):
        dc09.parse(junk)


def test_tcp_stream_in_pieces():
    both = dc09.build("NULL", 1, "1234", "") + dc09.build("NULL", 2, "1234", "")
    got, rest = [], b""
    for i in range(0, len(both), 7):
        frames, rest = dc09.split_frames(rest + both[i : i + 7])
        got += frames
    assert [dc09.parse(f).seq for f in got] == ["0001", "0002"] and not rest


@pytest.mark.parametrize("data,expected", [
    ("#1234|1131 01 015", ("alarma", False, "1", "15", "")),
    ("#1234|3131 01 015", ("alarma", True, "1", "15", "")),
    ("#1234|1401 01 001", ("desarmado", False, "1", "", "1")),
    ("#1234|3401 01 001", ("armado", False, "1", "", "1")),
    ("#1234|3441 02 003", ("armado", False, "2", "", "3")),
    ("#1234|1301 00 000", ("averia", False, "", "", "")),
    ("#1234|1570 01 004", ("anulacion", False, "1", "4", "")),
    ("#1234|1602 00 000", ("prueba", False, "", "", "")),
    ("#1234|6131 01 015", ("info", False, "1", "15", "")),
])
def test_contact_id(data, expected):
    _, [e] = codes.contact_id(data)
    assert (e.category, e.restore, e.area, e.zone, e.user) == expected


@pytest.mark.parametrize("data,code,category,area,zone,user", [
    ("#1234|Nri1/BA15", "BA", "alarma", "1", "15", ""),
    ("#1234|NBA015", "BA", "alarma", "", "15", ""),
    ("#1234|Nri01/CL001", "CL", "armado", "1", "", "1"),
    ("#1234|Nri1/id5/OP", "OP", "desarmado", "1", "", "5"),
    ("#1234|Nti12:30/ri2/BR3", "BR", "alarma", "2", "3", ""),
    ("#1234|NRP00", "RP", "prueba", "", "", ""),
    ("#1234|NNL01", "NL", "armado", "", "", "1"),
    ("#1234|BA15", "BA", "alarma", "", "15", ""),
    ("#1234|Nri1/ZZ9", "ZZ", "info", "1", "9", ""),
])
def test_sia(data, code, category, area, zone, user):
    _, [e] = codes.sia_dcs(data)
    assert (e.code, e.category, e.area, e.zone, e.user) == (code, category, area, zone, user)


def test_sia_names_and_several():
    _, [e] = codes.sia_dcs("#1234|Nri1/BA15^Puerta salon^")
    assert e.name == "Puerta salon"
    _, events = codes.sia_dcs("#1234|Nri1/BA1/TA2")
    assert [e.code for e in events] == ["BA", "TA"]


def test_against_pysiaalarm():
    """The same bytes, read by another project's parser."""
    pytest.importorskip("pysiaalarm")
    from pysiaalarm import SIAAccount, SIAEvent

    # It uses the characters of the key as they are: 16 for AES-128, 32 for AES-256.
    for key in (None, KEY[:16], KEY):
        for kind, data, code in (("SIA-DCS", "#1234|Nri1/BA15", "BA"), ("ADM-CID", "#1234|1131 01 015", "BA")):
            body = f'"{"*" if key else ""}{kind}"0012R1L0#1234['.encode()
            tail = data + "]" + dc09.stamp()
            frame = dc09.wrap(body + (dc09.encrypt(key.encode(), tail) if key else tail.encode()))
            event = SIAEvent.from_line(frame.decode().strip(), {"1234": SIAAccount("1234", key)})
            assert event.valid_message and event.valid_timestamp, (kind, key)
            assert (event.code, event.account) == (code, "1234")
            ours = dc09.open_message(dc09.parse(frame), key)
            assert ours.data == data
            answer = dc09.open_message(dc09.parse(event.create_response()), key)
            mine = dc09.open_message(dc09.parse(dc09.ack(ours)), key)
            assert (answer.kind, answer.seq, answer.data) == (mine.kind, mine.seq, mine.data) == ("ACK", "0012", "")
            assert answer.key == mine.key


# ── receiver ──
def test_alarm_stored_then_acknowledged(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            reply = dc09.parse(await box.send("ADM-CID", 1, "1234", "#1234|1131 01 015"))
            assert (reply.kind, reply.seq, reply.account) == ("ACK", "0001", "1234")
            [event] = await box.events()
            assert (event["zona"], event["area"], event["categoria"]) == ("Salón", "Interior", "alarma")
            [incident] = await box.incidents()
            assert incident["texto"] == "Robo, perímetro, Salón" and incident["estado"] == "abierta"
            # The panel repeats it because our reply got lost: acknowledge, do not duplicate.
            assert await box.send("ADM-CID", 1, "1234", "#1234|1131 01 015")
            assert len(await box.events()) == 1
            # A second zone joins the same incident and asks for attention again.
            await box.store.run(box.store.attend, incident["id"], "Ana")
            await box.send("ADM-CID", 2, "1234", "#1234|1132 01 003")
            [incident] = await box.incidents()
            assert incident["avisos"] == 2 and incident["estado"] == "abierta"
            # Another zone in the other format is still the same path: it must be announced.
            await box.send("SIA-DCS", 22, "1234", "#1234|Nri1/BA9")
            assert (await box.incidents())[0]["avisos"] == 3
            # The end of an alarm is only noted.
            await box.send("ADM-CID", 3, "1234", "#1234|3131 01 015")
            assert (await box.incidents())[0]["avisos"] == 3
            await box.send("SIA-DCS", 4, "1234", "#1234|Nri1/CL1")
            found = await box.store.run(box.store.account, box.id)
            assert found["armado"] == "armado" and found["ultima_senal"]
    asyncio.run(go())


def test_encryption_rules(tmp_path):
    async def go():
        async with Box(tmp_path, clave=KEY) as box:
            reply = await box.send("SIA-DCS", 5, "1234", "#1234|Nri1/BA15", KEY)
            answer = dc09.open_message(dc09.parse(reply), KEY)
            assert answer.kind == "ACK" and answer.encrypted and answer.timestamp
            # Without encryption it must not get in, however correct it looks.
            assert await box.send("SIA-DCS", 6, "1234", "#1234|Nri1/OP1") is None
            # Wrong key, or an old message sent again.
            assert dc09.parse(await box.send("SIA-DCS", 7, "1234", "#1234|Nri1/OP1", "F" * 32)).kind == "NAK"
            old = datetime.now(timezone.utc) - timedelta(minutes=10)
            assert dc09.parse(await box.send("SIA-DCS", 8, "1234", "#1234|Nri1/OP1", KEY, old)).kind == "NAK"
            assert len(await box.events()) == 1
            # A recent one replayed a minute later is acknowledged and ignored.
            when = datetime.now(timezone.utc) - timedelta(seconds=30)
            await box.send("SIA-DCS", 9, "1234", "#1234|Nri1/BA16", KEY, when)
            for mark in box.core._recent:
                box.core._recent[mark] = (time.time() - 80, box.core._recent[mark][1])
            await box.send("SIA-DCS", 9, "1234", "#1234|Nri1/BA16", KEY, when)
            assert len(await box.events()) == 2
    asyncio.run(go())


def test_unknown_account_gets_no_answer(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            assert await box.send("ADM-CID", 1, "9999", "#9999|1131 01 015") is None
            [row] = await box.store.run(box.store.unknowns)
            assert row["numero"] == "9999"
            assert not await box.events()
            # Leading zeros do not matter.
            assert await box.send("NULL", 2, "001234", "")
    asyncio.run(go())


def test_odd_messages(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            # A known type that we cannot read is shown, not lost.
            assert dc09.parse(await box.send("ADM-CID", 1, "1234", "#1234|cosas raras")).kind == "ACK"
            assert "no entendido" in (await box.events())[0]["texto"]
            assert dc09.parse(await box.send("XYZ-ABC", 2, "1234", "hola")).kind == "DUH"
    asyncio.run(go())


def test_supervision(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            await box.send("NULL", 1, "1234", "")
            assert not await box.store.run(box.store.silent, time.time() + 200)
            assert await box.store.run(box.store.silent, time.time() + 400)
            assert not await box.store.run(box.store.silent, time.time() + 400)  # only once
            found = await box.store.run(box.store.account, box.id)
            await box.core.incident(found, "conexion", "Sin comunicación", time.time(), False)
            await box.send("NULL", 2, "1234", "")
            assert (await box.events())[0]["texto"] == "Comunicación recuperada"
            assert not await box.incidents()  # closed by itself
    asyncio.run(go())


def test_maintenance_and_drill(tmp_path):
    async def go():
        async with Box(tmp_path, en_prueba=1) as box:
            await box.send("ADM-CID", 1, "1234", "#1234|1131 01 015")
            assert (await box.events())[0]["prueba"] == 1 and not await box.incidents()
        async with Box(tmp_path / "..", numero="55") as box:
            found = await box.store.run(box.store.account, box.id)
            await box.core.emit(found, codes.Event("TEST", "Robo", "alarma"), "Simulacro", simulated=True)
            assert (await box.incidents())[0]["prueba"] == 1
            assert (await box.store.run(box.store.account, box.id))["ultima_senal"] is None
    asyncio.run(go())


def test_flood(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            for i in range(500):
                await box.send("ADM-CID", i, "1234", f"#1234|1131 01 {i:03d}")
            assert len(await box.events()) < 100
    asyncio.run(go())


def test_capture_only_when_asked(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            await box.core.handle(b"\x01\x02fibro?", "10.0.0.9", 3061)
            assert not await box.store.run(box.store.captures)
            box.core.settings["captura"] = True
            assert await box.core.handle(b"\x01\x02fibro?", "10.0.0.9", 3061) == []
            assert (await box.store.run(box.store.captures))[0]["datos"] == b"\x01\x02fibro?"
    asyncio.run(go())


def fibro_msg(kind="1030", number=0, count=4, flag=0x80, event="", sender="1234") -> bytes:
    """Like what a Bentel ABS-IP sends, with an invented panel."""
    f = bytearray(bytes.fromhex(sender.zfill(10)) + b"\x7e\x00\x00" + bytes.fromhex(kind) + number.to_bytes(4, "big")
                  + b"\x00\x00" + count.to_bytes(2, "big") + bytes((flag, 0, 0)) + bytes.fromhex("00020a0b0c0d0e")
                  + bytes.fromhex("00000000000200090272") + b"00000000000020A0B0C0D" + event.encode())
    f[6:8] = (len(f) - 5).to_bytes(2, "big")
    f[19:21] = fibro.checksum(f).to_bytes(2, "big")
    return bytes(f)


def cid(text: str) -> str:
    total = sum(int(c, 16) or 10 for c in text)
    return text + "0123456789ABCDEF"[-total % 15 or 15]


ARMED = cid("123418340001001")
OPENED = cid("123418140001001")


class FibroPanel:
    """Like the real one: 10 31 only accepts the packet. The event comes again every five
    seconds, four times, until it gets the exact form that this panel wants."""

    def __init__(self, accepts: str):
        self.accepts, self.tester = accepts, fibro.Tester()
        self.number = self.count = 0
        self.now, self.news = 1000.0, []

    def send(self, kind, event="", flag=0x21):
        self.count += 1
        f = fibro_msg(kind, self.number, self.count, flag, event)
        replies, news = self.tester.answer("10.0.0.9", f, True, self.now)
        self.news += news
        assert len(replies) * fibro.GAP < 5 and all(fibro.valid(data) for _, data in replies)
        data = [data for _, data in replies]
        self.number += any(d[8:10] == b"\x10\x31" or d[9] == f[9] + 1 for d in data)
        return bool(event) and fibro.FORMS[self.accepts](f) in data

    def event(self, text):
        for turn in range(fibro.COPIES):
            if self.send("1118", text, 0x21 if turn % 2 else 0x01):
                break
            self.now += 5
        self.now += 60
        self.send("1032", flag=4)
        self.now += 60
        return turn + 1


def test_fibro_messages():
    f = fibro_msg("1118", event=ARMED)
    assert fibro.valid(f) and fibro.account(f) == "1234" and len(f) == 75
    assert fibro.contact_id(f) == ("1234", "3400 01 001")
    assert fibro.contact_id(fibro_msg("1118", event=ARMED[:-1] + "0")) is None  # bad check digit
    assert not fibro.valid(f[:-1] + b"0") and not fibro.valid(b"junk")
    for build in fibro.FORMS.values():
        assert fibro.valid(build(f)) and build(f)[:5] == f[:5]
    # The answers that a real panel accepted.
    assert fibro.build(fibro_msg(count=0x44B), b"\x10\x31")[5:].hex(" ") == "7e 00 10 10 31 00 00 00 00 00 00 04 4b 80 01 9e"


@pytest.mark.parametrize("right", [n for n in fibro.FORMS if n != "10 31"])
def test_fibro_finds_the_answer(right):
    panel = FibroPanel(right)
    panel.send("1030")
    for n in range(30):
        panel.event(ARMED if n % 2 else OPENED)
    assert panel.event(ARMED) == panel.event(OPENED) == 1
    assert any(f"evento confirmado con «{right}»" in x or f"evento confirmado con «10 31 y {right}»" in x for x in panel.news)


def test_fibro_is_not_fooled_by_an_event_cut_short():
    panel = FibroPanel("11 1a")
    panel.send("1118", ARMED)  # the owner disarms and the panel drops the event
    panel.now += 60
    for n in range(40):
        panel.event(ARMED if n % 2 else OPENED)
    assert panel.event(ARMED) == 1 and any("coincidencia" in x for x in panel.news)


def test_fibro_forgets_an_answer_that_stops_working():
    panel = FibroPanel("11 06")
    for n in range(10):
        panel.event(ARMED if n % 2 else OPENED)
    panel.accepts = "91 19"
    for n in range(40):
        panel.event(ARMED if n % 2 else OPENED)
    assert panel.event(ARMED) == 1


def test_fibro_events_are_stored_once_and_only_then_answered(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            for count in range(4):
                assert await box.core.handle(fibro_msg("1118", 7, count, event=ARMED), "10.0.0.9", 3061) == []
            assert await box.core.handle(fibro_msg("1032", 8, flag=4), "10.0.0.9", 3061) == []
            [event] = await box.events()
            assert (event["categoria"], event["usuario"], event["area"], event["protocolo"]) == ("armado", "Ana", "Interior", "Fibro")
            assert not await box.store.run(box.store.captures)
            assert (await box.store.run(box.store.account, box.id))["ultima_senal"]
            await box.core.handle(fibro_msg("1118", 8, event=cid("123418113001015")), "10.0.0.9", 3061)
            [incident] = await box.incidents()
            assert incident["tipo"] == "alarma"
            box.core.settings.update(captura=True, fibro_respuestas=True)
            stranger = fibro_msg("1118", event=cid("999918340001001"), sender="9999")
            assert await box.core.handle(stranger, "10.0.0.9", 3061) == []
            assert (await box.store.run(box.store.unknowns))[0]["numero"] == "9999"
            assert await box.core.handle(fibro_msg("1119"), "10.0.0.9", 3061) == []
            assert await box.core.handle(b"\x00", "10.0.0.9", 3061) == []
    asyncio.run(go())


def test_fibro_with_key_is_not_read_in_clear(tmp_path):
    async def go():
        async with Box(tmp_path, clave=KEY) as box:
            box.core.settings.update(captura=True, fibro_respuestas=True)
            assert await box.core.handle(fibro_msg("1118", event=ARMED), "10.0.0.9", 3061) == []
            assert not await box.events()
    asyncio.run(go())


def test_fibro_network(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            box.core.settings.update(captura=True, fibro_respuestas=True)
            loop, got = asyncio.get_running_loop(), asyncio.Queue()
            server, _ = await loop.create_datagram_endpoint(lambda: UdpReceiver(box.core, 3061), ("127.0.0.1", 0))

            class Panel(asyncio.DatagramProtocol):
                def datagram_received(self, data, addr):
                    got.put_nowait(data)
            panel, _ = await loop.create_datagram_endpoint(Panel, remote_addr=server.get_extra_info("sockname"))
            panel.sendto(fibro_msg())
            assert (await asyncio.wait_for(got.get(), 2))[8:10] == b"\x10\x31"
            panel.sendto(fibro_msg("1118", 1, event=ARMED))
            replies = [await asyncio.wait_for(got.get(), 2) for _ in range(len(fibro.SETS[0]))]
            assert len(set(replies)) == len(replies)
            await asyncio.sleep(0.1)
            kinds = [r["sentido"] for r in await box.store.run(box.store.captures)]
            assert "sale 10 31" in kinds and sum(k.startswith("sale") for k in kinds) == len(replies) + 1
            panel.close()
            server.close()
    asyncio.run(go())


def test_real_network(tmp_path):
    async def go():
        async with Box(tmp_path, clave=KEY) as box:
            server = await asyncio.start_server(TcpReceiver(box.core, 0), "127.0.0.1", 0)
            reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
            frame = dc09.build("ADM-CID", 1, "1234", "#1234|1130 01 015", KEY)
            writer.write(frame[:20])
            await writer.drain()
            await asyncio.sleep(0.05)
            writer.write(frame[20:] + dc09.build("NULL", 2, "1234", "", KEY))
            for seq in ("0001", "0002"):
                reply = await asyncio.wait_for(reader.readuntil(b"\r"), 3)
                assert dc09.parse(reply).seq == seq
            writer.close()
            server.close()

            loop = asyncio.get_running_loop()
            end, _ = await loop.create_datagram_endpoint(lambda: UdpReceiver(box.core, 0), ("127.0.0.1", 0))
            got = loop.create_future()

            class Panel(asyncio.DatagramProtocol):
                def datagram_received(self, data, addr):
                    got.set_result(data)

            panel, _ = await loop.create_datagram_endpoint(Panel, remote_addr=end.get_extra_info("sockname"))
            panel.sendto(dc09.build("SIA-DCS", 3, "1234", "#1234|Nri1/OP1", KEY))
            assert dc09.parse(await asyncio.wait_for(got, 3)).seq == "0003"
            panel.close()
            end.close()
            assert len(await box.events()) == 2
    asyncio.run(go())


def test_watch_loop(tmp_path, monkeypatch):
    """A silent panel opens one incident; nothing happens right after a restart."""
    async def go():
        async with Box(tmp_path) as box:
            await box.send("NULL", 1, "1234", "")
            clock = [time.time()]
            monkeypatch.setattr("app.core.time.time", lambda: clock[0])
            turns = 0
            real_sleep = asyncio.sleep

            async def sleep(_):
                nonlocal turns
                turns += 1
                clock[0] += 400 if turns > 1 else 100
                if turns == 2:
                    assert not await box.incidents()
                if turns > 4:
                    raise asyncio.CancelledError
                await real_sleep(0)

            monkeypatch.setattr("app.core.asyncio.sleep", sleep)
            with pytest.raises(asyncio.CancelledError):
                await box.core.watch()
            [incident] = await box.incidents()
            assert incident["tipo"] == "conexion" and incident["avisos"] == 1
    asyncio.run(go())


def test_web_only_through_home_assistant(tmp_path):
    from aiohttp import ClientSession, web

    from app.cameras import Cameras
    from app.ha import HomeAssistant
    from app.phone import Phone
    from app.web import Web

    async def go():
        async with Box(tmp_path, clave=KEY) as box:
            ha = HomeAssistant(box.core)
            runner = web.AppRunner(Web(box.core, ha, Cameras(box.core, ha, tmp_path / "fotos"), Phone(box.core)).app())
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            port = runner.addresses[0][1]
            async with ClientSession() as session:
                for path in ("", "api/estado", "static/app.js"):
                    async with session.get(f"http://127.0.0.1:{port}/{path}") as reply:
                        assert reply.status == 403
                with pytest.MonkeyPatch.context() as patch:
                    patch.setenv("CRA_DEV", "1")
                    async with session.get(f"http://127.0.0.1:{port}/api/estado") as reply:
                        text = await reply.text()
                        assert reply.status == 200 and KEY not in text and '"clave"' not in text
                    async with session.post(f"http://127.0.0.1:{port}/api/abonados", json={}) as reply:
                        assert reply.status == 403  # another web page cannot send orders
            await runner.cleanup()
    asyncio.run(go())


# ── phone line ──
KEYS = {"*": 11, "#": 12, "A": 13, "B": 14, "C": 15, **{str(n): n or 10 for n in range(10)}}


def dtmf(number, data, kind="18"):
    keys = number + kind + data.replace(" ", "")
    rest = -sum(KEYS[k] for k in keys) % 15 or 15
    return keys + next(k for k, v in KEYS.items() if v == rest)


def test_contact_id_keys():
    from app.phone import decode

    assert decode("1234181131010158") == ("1234", "1131 01 015")  # worked out by hand: 45 = 3 x 15
    assert decode(dtmf("*#AB", "3401 01 001", "98")) == ("BCDE", "3401 01 001")
    good = dtmf("1234", "1131 01 015")
    for i, key in enumerate(good):
        other = "1" if key != "1" else "2"
        assert decode(good[:i] + other + good[i + 1:]) is None
    assert decode(good[:-1]) is None and decode("D" * 16) is None


async def call(box, groups, secret=None):
    """An Asterisk that presses these keys: one group for each pause of the panel."""
    from app.phone import Phone

    phone = Phone(box.core)
    server = await asyncio.start_server(phone, "127.0.0.1", 0)
    reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
    secret = secret or box.core.settings["clave_telefono"]
    writer.write(f"agi_network: yes\nagi_network_script: {secret}\nagi_channel: PJSIP/ata-1\n\n".encode())
    said, pending = [], [list(g) + [""] for g in groups]
    while line := (await reader.readline()).decode().strip():
        said.append(line)
        code = 0
        if line.startswith("WAIT FOR DIGIT"):
            key = pending[0].pop(0) if pending else ""
            if pending and not pending[0]:
                pending.pop(0)
            code = ord(key) if key else 0
        writer.write(f"200 result={code}\n".encode())
    writer.close()
    server.close()
    return said, phone.last.get("texto")


def test_phone_call(tmp_path):
    async def go():
        async with Box(tmp_path, clave=KEY, telefono=1) as box:
            alarm, close = dtmf("1234", "1131 01 015"), dtmf("1234", "3401 01 001")
            said, text = await call(box, [alarm + close])
            assert text == "2 señales recibidas" and 'SET VARIABLE CRA_ALARMA "1"' in said
            assert sum("1400/900" in line for line in said) == 2
            assert [e["zona"] for e in await box.events()] == ["", "Salón"]
            # Damaged: not confirmed. The panel repeats it, and then it is.
            said, _ = await call(box, [alarm[:-1] + "1" + alarm])
            assert sum("1400/900" in line for line in said) == 1
            assert len(await box.events()) == 3
            # The panel missed our tone and repeats: confirmed, but stored once.
            said, _ = await call(box, [alarm + alarm])
            assert sum("1400/900" in line for line in said) == 2 and len(await box.events()) == 4
            # Unknown number, wrong secret, nobody talking.
            said, text = await call(box, [dtmf("9999", "1131 01 015")])
            assert not any("1400/900" in line for line in said) and "9999" in text
            said, _ = await call(box, [alarm], secret="otra")
            assert said == [] and len(await box.events()) == 4
            said, text = await call(box, [])
            assert text == "La central no ha enviado ningún tono"
        async with Box(tmp_path / "..", numero="77") as box:  # the line was not allowed for it
            assert await box.core.phone("0077", "1131 01 015") is None
    asyncio.run(go())


def test_same_alarm_by_two_paths(tmp_path):
    async def go():
        async with Box(tmp_path, origen="ha", telefono=1) as box:
            found = await box.store.run(box.store.account, box.id)
            await box.core.emit(found, codes.Event("0", "Alarma", "alarma", name="Cocina"), "Bentel")
            assert await box.core.phone("1234", "1131 01 015") is True
            assert len(await box.events()) == 2
            assert (await box.incidents())[0]["avisos"] == 1  # logged, not announced twice
            assert len([1 for k, d in box.told if k == "incidencia" and d["nueva"]]) == 1
            # Home Assistant knows the state better than one message of one area.
            await box.core.phone("1234", "3401 01 001")
            assert (await box.store.run(box.store.account, box.id))["armado"] == ""
            # An account of Home Assistant does not accept network messages.
            assert await box.send("ADM-CID", 1, "1234", "#1234|1401 01 001") is None
    asyncio.run(go())


# ── cameras, log and upgrade ──
class FakeHome:
    def __init__(self):
        self.cameras, self.asked = {"camera.patio": {"nombre": "Patio", "estado": "idle"}}, []

    async def photo(self, entity):
        self.asked.append(entity)
        return None if entity == "camera.rota" else ("jpg", b"\xff\xd8foto")


def test_photos_of_an_alarm(tmp_path, monkeypatch):
    from app import cameras

    monkeypatch.setattr(cameras, "_SHOTS", (0, 0))

    async def go():
        async with Box(tmp_path, camaras={"camera.rota": [], "camera.patio": ["015"]}) as box:
            home = FakeHome()
            taker = cameras.Cameras(box.core, home, tmp_path / "fotos")
            await box.send("ADM-CID", 1, "1234", "#1234|1301 00 000")  # a fault: no photos
            await asyncio.sleep(0.05)
            assert not home.asked
            await box.send("ADM-CID", 2, "1234", "#1234|1131 01 015")
            while taker._busy:
                await asyncio.sleep(0.02)
            assert home.asked[0] == "camera.patio"  # it looks at that zone
            incident = next(i for i in await box.incidents() if i["tipo"] == "alarma")
            record = await box.store.run(box.store.record, incident["id"])
            assert [p["nombre"] for p in record["fotos"]] == ["Patio", "Patio"]
            assert "clave" not in record["abonado"] and len(record["eventos"]) == 2
            files = list((tmp_path / "fotos").iterdir())
            assert len(files) == 2 and files[0].read_bytes().startswith(b"\xff\xd8")
            # Old incidents take their photos and their log with them.
            await box.store.run(box.store.close_incident, incident["id"], "Ana", "falsa", "Viento")
            box.store._pool.submit(lambda: box.store._db.execute("UPDATE incidencias SET cerrada=1")).result()
            await box.store.run(box.store.purge, 30)
            for path in files:
                import os
                os.utime(path, (1, 1))
            await box.core.tell("purga", {})
            assert not list((tmp_path / "fotos").iterdir())
    asyncio.run(go())


def test_log_of_an_incident(tmp_path):
    async def go():
        async with Box(tmp_path) as box:
            await box.send("ADM-CID", 1, "1234", "#1234|1131 01 015")
            [incident] = await box.incidents()
            await box.store.run(box.store.attend, incident["id"], "Ana")
            await box.store.run(box.store.attend, incident["id"], "Luis")  # already taken
            await box.store.run(box.store.log, incident["id"], "Ana", "llamada", "Luis: no contesta")
            await box.store.run(box.store.close_incident, incident["id"], "Ana", "falsa", "")
            record = await box.store.run(box.store.record, incident["id"])
            assert [(b["quien"], b["texto"]) for b in record["bitacora"]] == [
                ("Ana", "Atiende la incidencia"), ("Ana", "Luis: no contesta"), ("Ana", "Cierra la incidencia")]
    asyncio.run(go())


def test_upgrade_from_0_1_0(tmp_path):
    import sqlite3

    from app import store

    old = sqlite3.connect(tmp_path / "v.db")
    old.executescript(store.SCHEMA)  # this table has not changed since 0.1.0
    old.execute("INSERT INTO abonados(numero,nombre,creado) VALUES('1234','Piso',1)")
    old.commit()
    old.close()

    async def go():
        for _ in range(2):  # and starting again must not repeat anything
            db = Store(str(tmp_path / "v.db"))
            found = await db.run(db.account_by_number, "1234")
            assert (found["camaras"], found["contactos"], found["telefono"]) == ({}, [], 0)
            keys = (await db.run(db.settings))["clave_telefono"]
            await db.close()
        assert len(keys) == 24
    asyncio.run(go())


def test_camera_down(tmp_path):
    from app.ha import HomeAssistant

    async def go():
        async with Box(tmp_path, camaras={"camera.patio": []}) as box:
            ha = HomeAssistant(box.core)
            ha.cameras = {"camera.patio": {"nombre": "Patio", "estado": "unavailable"}}
            await ha._watch_cameras()
            assert not await box.events()
            ha._camera_gone["camera.patio"] -= 400
            await ha._watch_cameras()
            await ha._watch_cameras()
            [event] = await box.events()
            assert (event["texto"], event["zona"]) == ("Cámara sin conexión", "Patio")
            assert (await box.store.run(box.store.account, box.id))["ultima_senal"] is None  # says nothing of the panel
            ha.cameras["camera.patio"]["estado"] = "idle"
            await ha._watch_cameras()
            assert (await box.events())[0]["texto"] == "Cámara recuperada"
    asyncio.run(go())


def test_a_valid_code_in_a_bentel_is_not_a_disarm(tmp_path):
    from app.ha import HomeAssistant

    async def go():
        async with Box(tmp_path, origen="ha", entidades=["alarm_control_panel.casa"], bentel=1) as box:
            ha = HomeAssistant(box.core)
            ha._last["alarm_control_panel.casa"] = "armed_away"
            for who in ("Panel", "Panel", "Ana"):
                await ha._bentel({"event_type": 3, "text": f" Cod. Valido - APP - {who} ", "who_text": who})
            assert [(e["categoria"], e["usuario"]) for e in await box.events()] in (
                [("info", "Panel"), ("info", "Ana")], [("info", "Ana"), ("info", "Panel")])
            assert (await box.store.run(box.store.account, box.id))["armado"] == "armado"
            ha._last["alarm_control_panel.casa"] = "disarmed"
            await ha._bentel({"event_type": 254, "text": " DESARMADO Ana ", "who_text": "Ana"})
            assert "desarmado" in [e["categoria"] for e in await box.events()]
            assert (await box.store.run(box.store.account, box.id))["armado"] == "desarmado"
    asyncio.run(go())


# ── moving the data to another receiver ──
PASSWORD = "una contraseña larga"


async def moved(tmp_path, name, steps):
    """Run `steps(box, post)` against the real web page of a receiver."""
    from aiohttp import ClientSession, FormData, web

    from app.cameras import Cameras
    from app.ha import HomeAssistant
    from app.phone import Phone
    from app.web import Web

    folder = tmp_path / name
    folder.mkdir()
    async with Box(folder, clave=KEY) as box:
        ha = HomeAssistant(box.core)
        runner = web.AppRunner(Web(box.core, ha, Cameras(box.core, ha, folder / "fotos"), Phone(box.core)).app())
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        async with ClientSession(f"http://127.0.0.1:{runner.addresses[0][1]}", headers={"X-CRA": "1"}) as session:
            async def post(path, **data):
                if path == "exportar":
                    body = {"json": data}
                else:
                    form = FormData()
                    for key, value in data.items():
                        form.add_field(key, value, **({"filename": "a.cra"} if key == "archivo" else {}))
                    body = {"data": form}
                async with session.post(f"/api/{path}", **body) as reply:
                    raw = await reply.read()
                    return reply.status, raw if reply.content_type == "application/octet-stream" else json.loads(raw)
            result = await steps(box, post)
        await runner.cleanup()
        return result


def test_move_to_another_receiver(tmp_path, monkeypatch):
    monkeypatch.setenv("CRA_DEV", "1")

    async def old(box, post):
        store = box.core.store
        await store.run(store.save_account, {**account(numero="77", nombre="Taller", clave=""), "contactos": [
            {"nombre": "Ana", "telefono": "600 000 000", "nota": ""}], "camaras": {"camera.taller": ["1"]}})
        await box.core.emit((await store.run(store.accounts))[0], codes.Event("BA", "Robo", codes.ALARMA, zone="3"), "SIA")
        incident = (await store.run(store.incidents))[0]
        await store.run(store.log, incident["id"], "Ana", "nota", "Todo en orden")
        await store.run(store.close_incident, incident["id"], "Ana", "falsa", "")
        assert (await post("exportar", contrasena="corta"))[0] == 400
        _, full = await post("exportar", contrasena=PASSWORD, historico=True)
        _, plain = await post("exportar", contrasena="", historico=True)
        assert KEY.encode() not in full and KEY not in json.dumps(transfer.unpack(plain))
        return full, plain, await store.run(store.history), await store.run(store.accounts), box.core.settings

    full, plain, history, accounts, settings = asyncio.run(moved(tmp_path, "vieja", old))

    async def new(box, post):
        store = box.core.store
        await store.run(store.delete_account, 1)
        for wrong in ("", "otra cualquiera"):
            assert (await post("importar", archivo=full, contrasena=wrong, aplicar="1"))[0] == 400
        for junk in (b"", b"hola", full[:-5], plain[:-5]):
            assert (await post("importar", archivo=junk, contrasena=PASSWORD, aplicar="1"))[0] == 400
        await box.core.emit(await store.run(store.account, await store.run(store.save_account, account(numero="99"))),
                            codes.Event("RP", "Prueba", "prueba"), "SIA")
        status, summary = await post("importar", archivo=full, contrasena=PASSWORD, aplicar="0")
        assert status == 200 and summary["nuevos"] == 2 and summary["eventos"] == len(history["eventos"])
        assert [a["numero"] for a in await store.run(store.accounts)] == ["99"]  # only asked
        # A file without keys says so, and does not pretend that the account is protected.
        assert len((await post("importar", archivo=plain, aplicar="0"))[1]["sin_clave"]) == 1
        for _ in range(2):  # twice gives the same as once
            assert (await post("importar", archivo=full, contrasena=PASSWORD, aplicar="1"))[0] == 200
        status, summary = await post("importar", archivo=plain, aplicar="1")
        assert summary == {"nuevos": 0, "cambiados": 2, "eventos": 0, "incidencias": 0, "sin_clave": []}
        got = {a["numero"]: a for a in await store.run(store.accounts)}
        for a in accounts:
            for field in ("nombre", "clave", "contactos", "camaras", "zonas", "supervision"):
                assert got[a["numero"]][field] == a[field], field
        events = await store.run(store.events)
        assert len(events) == len(history["eventos"]) + 1
        assert [e["ts"] for e in events] == sorted((e["ts"] for e in events), reverse=True)
        alarm = next(e for e in events if e["texto"] == "Robo")
        assert alarm["abonado_id"] == got[alarm["numero"]]["id"]
        closed = (await store.run(store.incidents, True))[0]
        record = await store.run(store.record, closed["id"])
        assert record["abonado"]["numero"] == alarm["numero"] and record["bitacora"][0]["texto"] == "Todo en orden"
        assert box.core.settings["clave_telefono"] == settings["clave_telefono"]

    asyncio.run(moved(tmp_path, "nueva", new))


@pytest.mark.parametrize("change", [
    {"abonados": [{"numero": "1"}]}, {"abonados": ["x"]}, {"ajustes": None}, {"ajustes": {"tolerancia": "x"}},
    {"eventos": [{"ts": 1}]}, {"eventos": {"a": 1}}, {"version": 2},
    {"incidencias": [dict.fromkeys(INCIDENT_FIELDS, 1)]},
])
def test_wrong_file_changes_nothing(tmp_path, monkeypatch, change):
    monkeypatch.setenv("CRA_DEV", "1")

    async def steps(box, post):
        good = {"version": 1, "abonados": [account(numero="55")], "ajustes": box.core.settings}
        assert (await post("importar", archivo=transfer.pack(good), aplicar="0"))[0] == 200
        status, reply = await post("importar", archivo=transfer.pack({**good, **change}), aplicar="1")
        assert status == 400 and reply["error"]
        assert len(await box.core.store.run(box.core.store.accounts)) == 1

    asyncio.run(moved(tmp_path, "una", steps))


# ── Alexa ──
def test_alexa_calls_on_a_real_alarm_only(tmp_path):
    from aiohttp import web

    from app.ha import HomeAssistant

    async def go():
        async with Box(tmp_path, alexa="media_player.echo", alexa_frase="llama a Ana") as box:
            from aiohttp import ClientSession

            said, state = [], {"state": "idle"}

            async def order(request):
                said.append(await request.json())
                return web.json_response([])

            async def event(_):
                return web.json_response({})

            async def read(_):
                return web.json_response(state)

            app = web.Application()
            app.router.add_post("/api/services/media_player/play_media", order)
            app.router.add_post("/api/events/{name}", event)
            app.router.add_get("/api/states/media_player.echo", read)
            runner = web.AppRunner(app)
            await runner.setup()
            await web.TCPSite(runner, "127.0.0.1", 0).start()
            ha = HomeAssistant(box.core)
            ha._base = f"http://127.0.0.1:{runner.addresses[0][1]}"

            async def settle():
                while ha._tasks:
                    await asyncio.sleep(0.01)

            async with ClientSession() as ha._session:
                who = await box.store.run(box.store.account, box.id)
                await box.core.incident(who, "alarma", "Robo", time.time(), True)  # a drill
                await settle()
                assert not said
                await box.send("ADM-CID", 1, "1234", "#1234|1301 00 000")  # a fault
                await settle()
                assert not said
                await box.send("ADM-CID", 2, "1234", "#1234|1131 01 015")
                await box.send("ADM-CID", 3, "1234", "#1234|1131 01 016")  # the same alarm goes on
                await settle()
                assert said == [{"entity_id": "media_player.echo", "media_content_type": "custom", "media_content_id": "llama a Ana"}]
                [incident] = [i for i in await box.incidents() if i["tipo"] == "alarma" and not i["prueba"]]
                record = await box.store.run(box.store.record, incident["id"])
                assert any("llama a Ana" in line["texto"] for line in record["bitacora"])
                await box.core.tell("incidencia", {**incident, "nueva": False})  # somebody attends it
                await settle()
                assert len(said) == 1
                ha._alarm_seen[incident["id"]] -= 700  # hours later, with the incident still open
                await box.send("ADM-CID", 4, "1234", "#1234|1131 01 015")
                await settle()
                assert len(said) == 2
                state["state"] = "unavailable"
                assert not await ha.ask_alexa("media_player.echo", "llama a Ana") and len(said) == 2
            await runner.cleanup()
    asyncio.run(go())


def test_alexa_needs_a_phrase():
    from aiohttp import web

    from app.web import Web

    for wrong in ({"alexa": "media_player.echo"}, {"alexa": "light.sala", "alexa_frase": "llama a Ana"}):
        with pytest.raises(web.HTTPException):
            Web._extras(wrong)
    assert Web._extras({"alexa": "media_player.echo", "alexa_frase": "llama a Ana"})["alexa"] == "media_player.echo"
