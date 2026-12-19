"""ANSI/SIA DC-09 framing: parse incoming messages and build the replies.

    <LF><crc><0LLL>"<id>"<seq><Rrcvr><Lpref><#acct>[<data>]<extra>_<timestamp><CR>

Encrypted messages carry a `*` before the id, and everything after the `[`
is AES-CBC (zero IV) written as hexadecimal.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAX_FRAME = 4096
_FRAME = re.compile(
    rb'^([0-9A-F]{4})([0-9A-F]{4})("(\*?)([A-Z0-9-]{2,12})"(\d{4})'
    rb"(R[0-9A-F]{1,6})?(L[0-9A-F]{1,6})(?:#([0-9A-F]{1,16}))?\[(.*))$",
    re.DOTALL,
)
_TIMESTAMP = re.compile(r"_(\d\d:\d\d:\d\d,\d\d-\d\d-\d{4})$")
_HEX = re.compile(rb"^(?:[0-9A-Fa-f]{32})+$")


class FrameError(Exception):
    """Not a DC-09 message, or a damaged one. It gets no reply."""


class CryptoError(Exception):
    """The message cannot be decrypted with the key we have."""


@dataclass
class Message:
    """One received message."""

    kind: str  # SIA-DCS, ADM-CID, NULL...
    seq: str
    receiver: str
    line: str
    account: str
    encrypted: bool
    body: bytes
    data: str = ""
    extra: list[str] = field(default_factory=list)
    timestamp: datetime | None = None
    key: bytes | None = None  # the one that opened it, also used to reply


def crc16(data: bytes) -> int:
    """CRC-16 (poly 0x8005 reflected, start 0), as DC-09 asks for."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def wrap(body: bytes) -> bytes:
    """Add line feed, CRC, length and carriage return."""
    return b"\n%04X%04X%s\r" % (crc16(body), len(body), body)


def stamp(when: datetime | None = None) -> str:
    return (when or datetime.now(timezone.utc)).strftime("_%H:%M:%S,%m-%d-%Y")


def key_options(key: str) -> list[bytes]:
    """The keys that a text can stand for.

    Some panels take 32 hexadecimal digits for AES-128, and others use the 16
    characters as they are. 32 digits can be either AES-128 or AES-256.
    """
    options = []
    if len(key) in (32, 48, 64) and re.fullmatch(r"[0-9A-Fa-f]+", key):
        options.append(bytes.fromhex(key))
    if len(key) in (16, 24, 32) and key.isascii():
        options.append(key.encode())
    if not options:
        raise ValueError("AES key must have 16, 24, 32, 48 or 64 characters")
    return options


def _cbc(key: bytes) -> Cipher:
    return Cipher(algorithms.AES(key), modes.CBC(bytes(16)))


def encrypt(key: bytes, text: str) -> bytes:
    """Pad so the whole thing, `|` included, is a multiple of 16."""
    raw = text.encode("ascii", "replace")
    size = 16 - (len(raw) + 1) % 16
    # The padding can hold anything except the characters used as separators.
    pad = bytes(48 + b % 10 for b in os.urandom(size))
    enc = _cbc(key).encryptor()
    return (enc.update(pad + b"|" + raw) + enc.finalize()).hex().upper().encode()


def decrypt(key: bytes, data: bytes) -> str:
    if not _HEX.match(data):
        raise CryptoError("not hexadecimal AES blocks")
    dec = _cbc(key).decryptor()
    plain = dec.update(bytes.fromhex(data.decode())) + dec.finalize()
    data, sep, tail = plain.partition(b"]")
    if not sep:
        raise CryptoError("wrong key")
    # Padding, "|" and data. With no data, some panels leave the "|" out too.
    rest = data.partition(b"|")[2] + sep + tail
    try:
        return rest.decode("ascii")
    except UnicodeDecodeError as err:
        raise CryptoError("wrong key") from err


def split_frames(buffer: bytes) -> tuple[list[bytes], bytes]:
    """Cut a TCP stream into frames. Returns (complete frames, remainder)."""
    frames = []
    while (end := buffer.find(b"\r")) >= 0:
        chunk, buffer = buffer[:end], buffer[end + 1 :]
        start = chunk.rfind(b"\n")
        frames.append(chunk[start + 1 :])
    return frames, buffer[-MAX_FRAME:]


def parse(frame: bytes) -> Message:
    """Check the envelope. The content is read later, with `open_message`."""
    frame = frame.strip(b"\r\n")
    if len(frame) > MAX_FRAME:
        raise FrameError("too long")
    match = _FRAME.match(frame)
    if not match:
        raise FrameError("not DC-09")
    crc, size, body, star, kind, seq, receiver, line, account, rest = match.groups()
    if int(size, 16) != len(body):
        raise FrameError("wrong length")
    if int(crc, 16) != crc16(body):
        raise FrameError("wrong CRC")
    return Message(
        kind=kind.decode(),
        seq=seq.decode(),
        receiver=(receiver or b"").decode(),
        line=line.decode(),
        account=(account or b"").decode(),
        encrypted=bool(star),
        body=rest,
    )


def open_message(msg: Message, key: str | None) -> Message:
    """Decrypt if needed and fill in data, extra and timestamp."""
    if msg.encrypted:
        if not key:
            raise CryptoError("no key")
        text = ""
        for option in key_options(key):
            try:
                found = decrypt(option, msg.body)
            except CryptoError:
                continue
            # A wrong key can look right by chance, but not with a date in it.
            if not text or _TIMESTAMP.search(found):
                text, msg.key = found, option
        if not msg.key:
            raise CryptoError("wrong key")
    else:
        text = msg.body.decode("latin-1")
    if found := _TIMESTAMP.search(text):
        try:
            msg.timestamp = datetime.strptime(found[1], "%H:%M:%S,%m-%d-%Y").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            msg.timestamp = None
        text = text[: found.start()]
    if not text.endswith("]"):
        raise FrameError("data not closed")
    blocks = text[:-1].split("][")
    msg.data, msg.extra = blocks[0], blocks[1:]
    return msg


def ack(msg: Message) -> bytes:
    """Tell the panel its message is safely stored."""
    tail = f"{msg.seq}{msg.receiver}{msg.line}#{msg.account}["
    if msg.key:
        return wrap(b'"*ACK"' + tail.encode() + encrypt(msg.key, "]" + stamp()))
    return wrap(f'"ACK"{tail}]'.encode())


def duh(msg: Message) -> bytes:
    """Received, but we cannot use that kind of message."""
    return wrap(f'"DUH"{msg.seq}{msg.receiver}{msg.line}#{msg.account}[]'.encode())


def nak() -> bytes:
    """Rejected because of its time or its encryption; it carries our time."""
    return wrap(b'"NAK"0000R0L0A0[]' + stamp().encode())


def build(
    kind: str, seq: int, account: str, data: str, key: str | None = None,
    when: datetime | None = None, receiver: str = "", line: str = "L0",
) -> bytes:
    """Build a panel message. Used by the tests and the simulator."""
    head = f'"{"*" if key else ""}{kind}"{seq:04d}{receiver}{line}#{account}['
    tail = data + "]" + stamp(when)
    if key:
        return wrap(head.encode() + encrypt(key_options(key)[0], tail))
    return wrap((head + tail).encode())
