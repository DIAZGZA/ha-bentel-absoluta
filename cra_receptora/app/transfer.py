"""The file that carries the data from one receiver to another.

MAGIC, one byte (1 = encrypted), then the data as compressed JSON. With a
password: salt (16), nonce (12) and AES-256-GCM, the key coming from scrypt.
Without one, whatever is secret has been left out before getting here.
"""

from __future__ import annotations

import gzip
import json
import os
import zlib
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"CRA-DATOS1"
MIN_PASSWORD = 8
MAX_FILE = 15 * 1024 * 1024  # what Home Assistant lets through
MAX_DATA = 150 * 1024 * 1024


class BadFile(ValueError):
    """The text is shown to the user."""


def _key(password: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())


def pack(data: dict[str, Any], password: str = "") -> bytes:
    body = gzip.compress(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(), 6)
    if not password:
        return MAGIC + b"\0" + body
    salt, nonce, head = os.urandom(16), os.urandom(12), MAGIC + b"\1"
    return head + salt + nonce + AESGCM(_key(password, salt)).encrypt(nonce, body, head)


def unpack(raw: bytes, password: str = "") -> dict[str, Any]:
    start = len(MAGIC) + 1
    if not raw.startswith(MAGIC) or len(raw) <= start or raw[start - 1] > 1:
        raise BadFile("Ese archivo no es una exportación de CRA Receptora")
    body = raw[start:]
    if raw[start - 1]:
        if not password:
            raise BadFile("Ese archivo lleva contraseña: escríbela")
        try:
            body = AESGCM(_key(password, body[:16])).decrypt(body[16:28], body[28:], raw[:start])
        except (InvalidTag, ValueError):
            raise BadFile("La contraseña no es esa, o el archivo está dañado") from None
    try:
        reader = zlib.decompressobj(31)
        text = reader.decompress(body, MAX_DATA)
        if reader.unconsumed_tail or not reader.eof:
            raise ValueError
        data = json.loads(text)
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("abonados"), list):
            raise ValueError
    except (zlib.error, ValueError, RecursionError):
        raise BadFile("El archivo está dañado o es de una versión más nueva") from None
    return data
