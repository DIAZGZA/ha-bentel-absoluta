"""Record a camera when a zone goes into alarm, and send the video out.

When a zone's status turns to alarm, the camera the user mapped to that zone is
recorded to a local folder with Home Assistant's ``camera.record`` service, and
the file is then delivered to every destination that is configured: a local
folder (kept), an SMB share, an SFTP/SSH server, an FTP server, or e-mail.

Every network delivery is blocking, so it runs in the executor and never on the
event loop. The pure helpers at the top carry the logic worth unit-testing
without Home Assistant, a camera or a network.
"""

from __future__ import annotations

import contextlib
import logging
import re
from collections.abc import Callable
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path, PurePosixPath

from homeassistant.core import HomeAssistant, callback

from .const import (
    CONF_RECORD,
    DEFAULT_FTP_PORT,
    DEFAULT_RECORD_DURATION,
    DEFAULT_RECORD_LOCAL_DIR,
    DEFAULT_RECORD_LOOKBACK,
    DEFAULT_SFTP_PORT,
    DEFAULT_SMTP_PORT,
    RECORD_CAMERAS,
    RECORD_DURATION,
    RECORD_EMAIL,
    RECORD_ENABLED,
    RECORD_FTP,
    RECORD_KEEP_LOCAL,
    RECORD_LOCAL_DIR,
    RECORD_LOOKBACK,
    RECORD_SFTP,
    RECORD_SMB,
    ZONE_STATUS_ALARM,
)
from .entity import all_zone_ids, find_zone

_LOGGER = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
#  Pure helpers (no Home Assistant, no camera, no network) - unit-tested.
# --------------------------------------------------------------------------- #

def zonas_en_alarma(data: dict) -> set[int]:
    """The ids of every zone whose current status is alarm."""
    alarmed: set[int] = set()
    for zone_id in all_zone_ids(data):
        zone = find_zone(data, zone_id)
        if zone is not None and zone["status"] == ZONE_STATUS_ALARM:
            alarmed.add(zone_id)
    return alarmed


def camara_de_zona(record: dict, zone_id: int) -> str | None:
    """The camera entity mapped to a zone, if any (keys are stored as text)."""
    cameras = record.get(RECORD_CAMERAS) or {}
    cam = cameras.get(str(zone_id)) or cameras.get(zone_id)
    return cam or None


def nombre_archivo(zona: str, cuando: datetime) -> str:
    """A safe, sortable file name, e.g. ``2026-12-18_19-18-02_Entrada.mp4``."""
    limpio = re.sub(r"[^\w.-]+", "_", (zona or "zona").strip()).strip("_") or "zona"
    return f"{cuando.strftime('%Y-%m-%d_%H-%M-%S')}_{limpio}.mp4"


def destinos_configurados(record: dict) -> list[str]:
    """Which network destinations have their address filled in."""
    activos: list[str] = []
    if (record.get(RECORD_SMB) or {}).get("host"):
        activos.append(RECORD_SMB)
    if (record.get(RECORD_SFTP) or {}).get("host"):
        activos.append(RECORD_SFTP)
    if (record.get(RECORD_FTP) or {}).get("host"):
        activos.append(RECORD_FTP)
    if (record.get(RECORD_EMAIL) or {}).get("to"):
        activos.append(RECORD_EMAIL)
    return activos


def ruta_remota(base: str, nombre: str) -> str:
    """Join a remote base folder and a file name with forward slashes."""
    base = (base or "").strip()
    if not base or base in (".", "/"):
        return nombre
    return str(PurePosixPath(base) / nombre)


def construir_correo(cfg: dict, nombre: str, datos: bytes, zona: str) -> EmailMessage:
    """Build the alarm e-mail with the video attached (stdlib only)."""
    msg = EmailMessage()
    msg["Subject"] = cfg.get("subject") or f"Alarma: {zona}"
    msg["From"] = cfg.get("from") or cfg.get("username") or ""
    msg["To"] = cfg.get("to") or ""
    msg.set_content(f"Grabación de la zona «{zona}» al saltar la alarma.")
    msg.add_attachment(datos, maintype="video", subtype="mp4", filename=nombre)
    return msg


# --------------------------------------------------------------------------- #
#  Blocking transports - always called through the executor.
# --------------------------------------------------------------------------- #

def _enviar_ftp(ruta: Path, cfg: dict) -> None:
    import ftplib  # noqa: PLC0415 - kept local; only loaded when FTP is used

    destino = ruta_remota(cfg.get("path", ""), ruta.name)
    cliente = ftplib.FTP_TLS() if cfg.get("tls") else ftplib.FTP()
    cliente.connect(cfg["host"], int(cfg.get("port") or DEFAULT_FTP_PORT), timeout=30)
    try:
        cliente.login(cfg.get("username") or "anonymous", cfg.get("password") or "")
        if cfg.get("tls"):
            cliente.prot_p()
        with ruta.open("rb") as handle:
            cliente.storbinary(f"STOR {destino}", handle)
    finally:
        try:
            cliente.quit()
        except Exception:  # noqa: BLE001
            cliente.close()


def _enviar_sftp(ruta: Path, cfg: dict) -> None:
    import paramiko  # noqa: PLC0415

    destino = ruta_remota(cfg.get("path", ""), ruta.name)
    cliente = paramiko.SSHClient()
    cliente.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cliente.connect(
        cfg["host"],
        port=int(cfg.get("port") or DEFAULT_SFTP_PORT),
        username=cfg.get("username"),
        password=cfg.get("password"),
        timeout=30,
        allow_agent=False,
        look_for_keys=False,
    )
    try:
        sftp = cliente.open_sftp()
        sftp.put(str(ruta), destino)
        sftp.close()
    finally:
        cliente.close()


def _enviar_smb(ruta: Path, cfg: dict) -> None:
    import smbclient  # noqa: PLC0415 - part of smbprotocol

    cola = ruta_remota(cfg.get("path", ""), ruta.name).replace("/", "\\")
    destino = f"\\\\{cfg['host']}\\{cfg['share']}\\{cola}"
    smbclient.register_session(
        cfg["host"],
        username=cfg.get("username"),
        password=cfg.get("password"),
    )
    try:
        with ruta.open("rb") as origen, smbclient.open_file(destino, mode="wb") as remoto:
            remoto.write(origen.read())
    finally:
        with contextlib.suppress(Exception):
            smbclient.delete_session(cfg["host"])


def _enviar_correo(ruta: Path, cfg: dict, zona: str) -> None:
    import smtplib  # noqa: PLC0415

    msg = construir_correo(cfg, ruta.name, ruta.read_bytes(), zona)
    puerto = int(cfg.get("port") or DEFAULT_SMTP_PORT)
    if puerto == 465:
        servidor = smtplib.SMTP_SSL(cfg["host"], puerto, timeout=30)
    else:
        servidor = smtplib.SMTP(cfg["host"], puerto, timeout=30)
    try:
        if puerto != 465 and cfg.get("tls", True):
            servidor.starttls()
        if cfg.get("username"):
            servidor.login(cfg["username"], cfg.get("password") or "")
        servidor.send_message(msg)
    finally:
        servidor.quit()


_TRANSPORTES: dict[str, Callable] = {
    RECORD_SMB: _enviar_smb,
    RECORD_SFTP: _enviar_sftp,
    RECORD_FTP: _enviar_ftp,
}


# --------------------------------------------------------------------------- #
#  The manager: watches for new alarms and drives recording + delivery.
# --------------------------------------------------------------------------- #

class GestorGrabacion:
    """Records the mapped camera on each new zone alarm and sends the video."""

    def __init__(self, hass: HomeAssistant, entry, coordinator) -> None:
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self._previo: set[int] = set()

    def start(self) -> Callable[[], None]:
        """Seed the current alarm state and listen for the next ones."""
        self._previo = zonas_en_alarma(self.coordinator.data or {})
        return self.coordinator.async_add_listener(self._al_actualizar)

    def _config(self) -> dict:
        return self.entry.options.get(CONF_RECORD) or {}

    @callback
    def _al_actualizar(self) -> None:
        record = self._config()
        actual = zonas_en_alarma(self.coordinator.data or {})
        nuevas = actual - self._previo
        self._previo = actual
        if not record.get(RECORD_ENABLED) or not nuevas:
            return
        for zone_id in nuevas:
            zona = find_zone(self.coordinator.data, zone_id) or {}
            self.hass.async_create_task(
                self._grabar(zone_id, zona.get("label") or f"Zona {zone_id}")
            )

    async def _grabar(self, zone_id: int, label: str) -> None:
        record = self._config()
        camara = camara_de_zona(record, zone_id)
        if not camara:
            _LOGGER.debug("Zona %s en alarma pero sin cámara asignada", label)
            return

        carpeta = Path(record.get(RECORD_LOCAL_DIR) or DEFAULT_RECORD_LOCAL_DIR)
        ruta = carpeta / nombre_archivo(label, datetime.now())
        try:
            await self.hass.async_add_executor_job(
                lambda: carpeta.mkdir(parents=True, exist_ok=True)
            )
            await self.hass.services.async_call(
                "camera",
                "record",
                {
                    "entity_id": camara,
                    "filename": str(ruta),
                    "duration": int(record.get(RECORD_DURATION) or DEFAULT_RECORD_DURATION),
                    "lookback": int(record.get(RECORD_LOOKBACK) or DEFAULT_RECORD_LOOKBACK),
                },
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("No se pudo grabar %s con %s: %s", label, camara, err)
            return

        for destino in destinos_configurados(record):
            cfg = record.get(destino) or {}
            try:
                if destino == RECORD_EMAIL:
                    await self.hass.async_add_executor_job(_enviar_correo, ruta, cfg, label)
                else:
                    await self.hass.async_add_executor_job(_TRANSPORTES[destino], ruta, cfg)
                _LOGGER.info("Grabación de %s enviada por %s", label, destino)
            except Exception as err:  # noqa: BLE001
                _LOGGER.error(
                    "No se pudo enviar la grabación de %s por %s: %s", label, destino, err
                )

        if not record.get(RECORD_KEEP_LOCAL, True) and destinos_configurados(record):
            with contextlib.suppress(OSError):
                await self.hass.async_add_executor_job(ruta.unlink)
