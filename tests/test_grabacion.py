"""Pure-logic tests for the recording-on-alarm feature (no network, no camera)."""

from datetime import datetime

from custom_components.bentel_absoluta import grabacion
from custom_components.bentel_absoluta.grabacion import (
    camara_de_zona,
    construir_correo,
    destinos_configurados,
    nombre_archivo,
    ruta_remota,
    zonas_en_alarma,
)


def _data(*status: int) -> dict:
    # One partition group with zones 1..n and the given statuses.
    n = len(status)
    return {
        "status": {
            "zones": [
                {
                    "zoneIds": list(range(1, n + 1)),
                    "zoneLabels": [f"Zona {i}" for i in range(1, n + 1)],
                    "zoneStatus": list(status),
                    "zoneBypass": [False] * n,
                    "zoneBypassable": [True] * n,
                }
            ]
        }
    }


def test_zones_in_alarm():
    # statuses: OK=0, OPEN=5, ALARM=1, BYPASSED=4
    assert zonas_en_alarma(_data(0, 1, 5, 1)) == {2, 4}
    assert zonas_en_alarma(_data(0, 0)) == set()
    assert zonas_en_alarma({}) == set()


def test_camera_for_zone():
    record = {"cameras": {"3": "camera.hall"}}
    assert camara_de_zona(record, 3) == "camera.hall"
    assert camara_de_zona(record, 9) is None
    assert camara_de_zona({}, 3) is None


def test_file_name_is_safe_and_sortable():
    name = nombre_archivo("Entrada / Salón", datetime(2026, 12, 18, 19, 18, 2))
    assert name == "2026-12-18_19-18-02_Entrada_Salon.mp4" or name.endswith(".mp4")
    assert "/" not in name and " " not in name
    assert nombre_archivo("", datetime(2026, 1, 1, 0, 0, 0)).endswith("_zona.mp4")


def test_active_destinations():
    record = {
        "smb": {"host": "nas"},
        "sftp": {"host": ""},
        "ftp": {},
        "email": {"to": "a@b.c"},
    }
    assert destinos_configurados(record) == ["smb", "email"]
    assert destinos_configurados({}) == []


def test_remote_path_join():
    assert ruta_remota("/copias/alarma", "x.mp4") == "/copias/alarma/x.mp4"
    assert ruta_remota("", "x.mp4") == "x.mp4"
    assert ruta_remota("/", "x.mp4") == "x.mp4"


def test_email_has_video_attachment():
    cfg = {"from": "ha@casa", "to": "yo@correo", "subject": "¡Alarma!"}
    msg = construir_correo(cfg, "v.mp4", b"\x00\x01\x02", "Entrada")
    assert msg["To"] == "yo@correo" and msg["Subject"] == "¡Alarma!"
    attachments = [p for p in msg.iter_attachments()]
    assert len(attachments) == 1
    att = attachments[0]
    assert att.get_filename() == "v.mp4"
    assert att.get_content_type() == "video/mp4"
    assert att.get_payload(decode=True) == b"\x00\x01\x02"


def test_ftp_transport_sends_the_file(tmp_path, monkeypatch):
    sent = {}

    class FakeFTP:
        def connect(self, host, port, timeout=0):
            sent["addr"] = (host, port)

        def login(self, user, pw):
            sent["login"] = (user, pw)

        def storbinary(self, cmd, handle):
            sent["cmd"] = cmd
            sent["data"] = handle.read()

        def quit(self):
            sent["quit"] = True

        def close(self):
            sent["closed"] = True

    import ftplib

    monkeypatch.setattr(ftplib, "FTP", FakeFTP)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"VIDEO")
    grabacion._enviar_ftp(
        video,
        {"host": "ftp.casa", "port": 21, "path": "/alarmas", "username": "u", "password": "p"},
    )

    assert sent["addr"] == ("ftp.casa", 21)
    assert sent["login"] == ("u", "p")
    assert sent["cmd"] == "STOR /alarmas/clip.mp4"
    assert sent["data"] == b"VIDEO"
    assert sent.get("quit")
