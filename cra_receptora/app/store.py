"""SQLite storage. Every call is short; `run` takes it off the event loop."""

from __future__ import annotations

import asyncio
import json
import secrets
import sqlite3
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS abonados(
  id INTEGER PRIMARY KEY, numero TEXT NOT NULL UNIQUE, nombre TEXT NOT NULL,
  origen TEXT NOT NULL DEFAULT 'ip', clave TEXT NOT NULL DEFAULT '',
  supervision INTEGER NOT NULL DEFAULT 0, entidades TEXT NOT NULL DEFAULT '[]',
  bentel INTEGER NOT NULL DEFAULT 0, zonas TEXT NOT NULL DEFAULT '{}',
  usuarios TEXT NOT NULL DEFAULT '{}', areas TEXT NOT NULL DEFAULT '{}',
  notas TEXT NOT NULL DEFAULT '', en_prueba INTEGER NOT NULL DEFAULT 0,
  ultima_senal REAL, armado TEXT NOT NULL DEFAULT '', perdido INTEGER NOT NULL DEFAULT 0,
  creado REAL NOT NULL);
CREATE TABLE IF NOT EXISTS eventos(
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, abonado_id INTEGER, numero TEXT NOT NULL,
  nombre TEXT NOT NULL, protocolo TEXT NOT NULL, codigo TEXT NOT NULL, texto TEXT NOT NULL,
  categoria TEXT NOT NULL, fin INTEGER NOT NULL DEFAULT 0, area TEXT NOT NULL DEFAULT '',
  zona TEXT NOT NULL DEFAULT '', usuario TEXT NOT NULL DEFAULT '', ip TEXT NOT NULL DEFAULT '',
  crudo TEXT NOT NULL DEFAULT '', prueba INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ev_ts ON eventos(ts);
CREATE INDEX IF NOT EXISTS ev_ab ON eventos(abonado_id, ts);
CREATE TABLE IF NOT EXISTS incidencias(
  id INTEGER PRIMARY KEY, abonado_id INTEGER NOT NULL, numero TEXT NOT NULL, nombre TEXT NOT NULL,
  tipo TEXT NOT NULL, texto TEXT NOT NULL, estado TEXT NOT NULL DEFAULT 'abierta',
  abierta REAL NOT NULL, ultimo REAL NOT NULL, avisos INTEGER NOT NULL DEFAULT 1,
  atendida REAL, atendida_por TEXT NOT NULL DEFAULT '', cerrada REAL,
  cerrada_por TEXT NOT NULL DEFAULT '', resultado TEXT NOT NULL DEFAULT '',
  notas TEXT NOT NULL DEFAULT '', prueba INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS inc_es ON incidencias(estado);
CREATE TABLE IF NOT EXISTS desconocidos(
  numero TEXT PRIMARY KEY, ip TEXT NOT NULL, protocolo TEXT NOT NULL, motivo TEXT NOT NULL,
  veces INTEGER NOT NULL, ts REAL NOT NULL);
CREATE TABLE IF NOT EXISTS capturas(
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, ip TEXT NOT NULL, puerto INTEGER NOT NULL,
  datos BLOB NOT NULL, sentido TEXT NOT NULL DEFAULT 'llega');
CREATE TABLE IF NOT EXISTS fotos(
  id INTEGER PRIMARY KEY, incidencia_id INTEGER NOT NULL, camara TEXT NOT NULL, nombre TEXT NOT NULL,
  ts REAL NOT NULL, fichero TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bitacora(
  id INTEGER PRIMARY KEY, incidencia_id INTEGER NOT NULL, ts REAL NOT NULL, quien TEXT NOT NULL,
  tipo TEXT NOT NULL, texto TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS bi_in ON bitacora(incidencia_id);
CREATE INDEX IF NOT EXISTS fo_in ON fotos(incidencia_id);
CREATE TABLE IF NOT EXISTS ajustes(clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
"""
# Columns added after 0.1.0, for databases that already exist.
NEW_COLUMNS = {
    "telefono": "INTEGER NOT NULL DEFAULT 0",
    "camaras": "TEXT NOT NULL DEFAULT '{}'",
    "voz": "TEXT NOT NULL DEFAULT ''",
    "voz_modo": "TEXT NOT NULL DEFAULT ''",
    "contactos": "TEXT NOT NULL DEFAULT '[]'",
    "direccion": "TEXT NOT NULL DEFAULT ''",
    "alexa": "TEXT NOT NULL DEFAULT ''",  # the Echo of the house
    "alexa_frase": "TEXT NOT NULL DEFAULT ''",  # what it is told when the alarm goes off
}
DEFAULTS: dict[str, Any] = {
    "tolerancia": 120,  # seconds an encrypted message may be off the clock
    "conservar_dias": 365,
    "moviles": [],
    "captura": False,
    "fibro_respuestas": False,  # answer Fibro: greeting, supervision and, for the events, the search
    "panel_voz": "/lovelace",
    "clave_telefono": "",  # created on the first start
}
ACCOUNT_FIELDS = ("numero", "nombre", "origen", "clave", "supervision", "entidades", "bentel",
                  "zonas", "usuarios", "areas", "notas", "en_prueba", *NEW_COLUMNS)
_JSON_FIELDS = ("entidades", "zonas", "usuarios", "areas", "camaras", "contactos")
# What goes into the file that moves the data to another receiver.
EVENT_FIELDS = {"ts": float, "numero": str, "nombre": str, "protocolo": str, "codigo": str, "texto": str, "categoria": str,
                "fin": int, "area": str, "zona": str, "usuario": str, "ip": str, "crudo": str, "prueba": int}
INCIDENT_FIELDS = {"numero": str, "nombre": str, "tipo": str, "texto": str, "estado": str, "abierta": float, "ultimo": float,
                   "avisos": int, "atendida": float, "atendida_por": str, "cerrada": float, "cerrada_por": str,
                   "resultado": str, "notas": str, "prueba": int}
LOG_FIELDS = {"ts": float, "quien": str, "tipo": str, "texto": str}
MAX_CAPTURES = 4000
MAX_UNKNOWN = 100
MAX_EVENTS = 200_000
MAX_PHOTOS = 5000


class Store:
    """One connection, used from a single worker thread."""

    def __init__(self, path: str) -> None:
        self._pool = ThreadPoolExecutor(1, "db")
        self._db = self._pool.submit(self._open, path).result()

    @staticmethod
    def _open(path: str) -> sqlite3.Connection:
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        # An alarm is acknowledged only once it is really on disk.
        db.execute("PRAGMA synchronous=FULL")
        db.executescript(SCHEMA)
        present = {row["name"] for row in db.execute("PRAGMA table_info(abonados)")}
        for name, kind in NEW_COLUMNS.items():
            if name not in present:
                db.execute(f"ALTER TABLE abonados ADD COLUMN {name} {kind}")
        if "sentido" not in {row["name"] for row in db.execute("PRAGMA table_info(capturas)")}:
            db.execute("ALTER TABLE capturas ADD COLUMN sentido TEXT NOT NULL DEFAULT 'llega'")
        db.execute("INSERT OR IGNORE INTO ajustes VALUES('clave_telefono',?)", (json.dumps(secrets.token_hex(12)),))
        db.commit()
        return db

    async def run(self, func: Callable[..., Any], *args: Any) -> Any:
        """Run one of the methods below inside a transaction."""

        def job() -> Any:
            with self._db:
                return func(*args)

        return await asyncio.get_running_loop().run_in_executor(self._pool, job)

    async def close(self) -> None:
        await self.run(lambda: None)
        self._pool.submit(self._db.close).result()
        self._pool.shutdown()

    def _all(self, sql: str, *args: Any) -> list[dict[str, Any]]:
        return [dict(row) for row in self._db.execute(sql, args)]

    def _one(self, sql: str, *args: Any) -> dict[str, Any] | None:
        row = self._db.execute(sql, args).fetchone()
        return dict(row) if row else None

    # ── settings ──
    def settings(self) -> dict[str, Any]:
        saved = {r["clave"]: json.loads(r["valor"]) for r in self._all("SELECT * FROM ajustes")}
        return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}

    def save_settings(self, values: dict[str, Any]) -> None:
        for key, value in values.items():
            self._db.execute("INSERT OR REPLACE INTO ajustes VALUES(?,?)", (key, json.dumps(value)))

    # ── accounts ──
    @staticmethod
    def _account(row: dict[str, Any] | None) -> dict[str, Any] | None:
        if row:
            for name in _JSON_FIELDS:
                row[name] = json.loads(row[name])
        return row

    def accounts(self) -> list[dict[str, Any]]:
        return [self._account(r) for r in self._all("SELECT * FROM abonados ORDER BY nombre COLLATE NOCASE")]

    def account(self, account_id: int) -> dict[str, Any] | None:
        return self._account(self._one("SELECT * FROM abonados WHERE id=?", account_id))

    def account_by_number(self, number: str, phone: bool = False) -> dict[str, Any] | None:
        """Panels may or may not send the leading zeros."""
        rows = self._all(f"SELECT * FROM abonados WHERE {'telefono=1' if phone else "origen='ip'"}")
        exact = [r for r in rows if r["numero"] == number]
        loose = [r for r in rows if r["numero"].lstrip("0") == number.lstrip("0")]
        found = exact or (loose if len(loose) == 1 else [])
        return self._account(found[0]) if found else None

    def save_account(self, values: dict[str, Any], account_id: int | None = None) -> int:
        """`clave` missing means "leave the key as it is"."""
        row = {k: json.dumps(v) if k in _JSON_FIELDS else v for k, v in values.items() if k in ACCOUNT_FIELDS}
        if account_id is None:
            row["creado"] = time.time()
            cols = ",".join(row)
            cur = self._db.execute(
                f"INSERT INTO abonados({cols}) VALUES({','.join('?' * len(row))})", tuple(row.values())
            )
            self._db.execute("DELETE FROM desconocidos WHERE numero=?", (row["numero"],))
            return cur.lastrowid
        sets = ",".join(f"{k}=?" for k in row)
        self._db.execute(f"UPDATE abonados SET {sets} WHERE id=?", (*row.values(), account_id))
        return account_id

    def delete_account(self, account_id: int) -> None:
        """The event log stays: it is the record of what happened."""
        self._db.execute(
            "UPDATE incidencias SET estado='cerrada', cerrada=?, resultado='baja' "
            "WHERE abonado_id=? AND estado!='cerrada'", (time.time(), account_id))
        self._db.execute("DELETE FROM abonados WHERE id=?", (account_id,))

    def seen(self, account_id: int, when: float) -> bool:
        """Note a sign of life. True if the account was given up for lost."""
        row = self._one("SELECT perdido FROM abonados WHERE id=?", account_id)
        self._db.execute("UPDATE abonados SET ultima_senal=?, perdido=0 WHERE id=?", (when, account_id))
        return bool(row and row["perdido"])

    def set_armed(self, account_id: int, state: str) -> None:
        self._db.execute("UPDATE abonados SET armado=? WHERE id=?", (state, account_id))

    def silent(self, now: float) -> list[dict[str, Any]]:
        """Mark and return the accounts that have just gone silent."""
        rows = self._all(
            "SELECT * FROM abonados WHERE supervision>0 AND perdido=0 AND "
            "COALESCE(ultima_senal, creado) < ? - supervision*60", now)
        for row in rows:
            self._db.execute("UPDATE abonados SET perdido=1 WHERE id=?", (row["id"],))
        return rows

    # ── events and incidents ──
    def add_event(self, event: dict[str, Any]) -> dict[str, Any]:
        cols = ",".join(event)
        cur = self._db.execute(
            f"INSERT INTO eventos({cols}) VALUES({','.join('?' * len(event))})", tuple(event.values()))
        return {**event, "id": cur.lastrowid}

    def events(self, limit: int = 100, before: int | None = None, account_id: int | None = None,
               category: str | None = None, text: str | None = None) -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if before:
            where.append("id<?"); args.append(before)
        if account_id:
            where.append("abonado_id=?"); args.append(account_id)
        if category:
            where.append("categoria=?"); args.append(category)
        if text:
            like = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            where.append("(texto||' '||nombre||' '||numero||' '||zona||' '||usuario||' '||codigo) LIKE ? ESCAPE '\\'")
            args.append(like)
        return self._all(
            f"SELECT * FROM eventos WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT ?", *args, limit)

    def incidents(self, closed: bool = False) -> list[dict[str, Any]]:
        if closed:
            return self._all("SELECT * FROM incidencias WHERE estado='cerrada' ORDER BY abierta DESC LIMIT 100")
        return self._all("SELECT * FROM incidencias WHERE estado!='cerrada' ORDER BY id")

    def incident(self, incident_id: int) -> dict[str, Any] | None:
        return self._one("SELECT * FROM incidencias WHERE id=?", incident_id)

    def raise_incident(self, account: dict[str, Any], kind: str, text: str, when: float,
                       test: bool) -> tuple[dict[str, Any], bool]:
        """Open an incident or add to the one already open. (incident, is it new?)"""
        found = self._one(
            "SELECT * FROM incidencias WHERE abonado_id=? AND tipo=? AND prueba=? AND estado!='cerrada'",
            account["id"], kind, int(test))
        if found:
            texts = found["texto"].split(" · ")
            fresh = text not in texts
            if fresh:
                texts.append(text)
            # Something new while somebody was "looking at it" needs attention again.
            state = "abierta" if fresh else found["estado"]
            self._db.execute(
                "UPDATE incidencias SET texto=?, ultimo=?, avisos=avisos+1, estado=? WHERE id=?",
                (" · ".join(texts[-12:]), when, state, found["id"]))
            return self.incident(found["id"]), fresh
        cur = self._db.execute(
            "INSERT INTO incidencias(abonado_id,numero,nombre,tipo,texto,abierta,ultimo,prueba) VALUES(?,?,?,?,?,?,?,?)",
            (account["id"], account["numero"], account["nombre"], kind, text, when, when, int(test)))
        return self.incident(cur.lastrowid), True

    def log(self, incident_id: int, who: str, kind: str, text: str) -> None:
        """What was done, by whom and when. Nobody can edit it afterwards."""
        self._db.execute("INSERT INTO bitacora(incidencia_id,ts,quien,tipo,texto) VALUES(?,?,?,?,?)",
                         (incident_id, time.time(), who, kind, text))

    def record(self, incident_id: int) -> dict[str, Any] | None:
        """Everything about one incident, for the operator's screen."""
        incident = self.incident(incident_id)
        if not incident:
            return None
        account = self.account(incident["abonado_id"])
        if account:
            del account["clave"]
        start, end = incident["abierta"] - 600, (incident["cerrada"] or time.time()) + 60
        return {
            "incidencia": incident, "abonado": account,
            "eventos": self._all("SELECT * FROM eventos WHERE abonado_id=? AND ts BETWEEN ? AND ? ORDER BY id DESC LIMIT 100",
                                 incident["abonado_id"], start, end),
            "bitacora": self._all("SELECT * FROM bitacora WHERE incidencia_id=? ORDER BY id", incident_id),
            "fotos": self.photos([incident_id]).get(incident_id, []),
            "anteriores": self._all(
                "SELECT id,tipo,texto,abierta,resultado FROM incidencias WHERE abonado_id=? AND abierta<? AND prueba=0 "
                "AND tipo='alarma' ORDER BY abierta DESC LIMIT 5", incident["abonado_id"], incident["abierta"]),
        }

    def attend(self, incident_id: int, who: str) -> dict[str, Any] | None:
        done = self._db.execute(
            "UPDATE incidencias SET estado='atendida', atendida=?, atendida_por=? WHERE id=? AND estado='abierta'",
            (time.time(), who, incident_id))
        if done.rowcount:
            self.log(incident_id, who, "estado", "Atiende la incidencia")
        return self.incident(incident_id)

    def close_incident(self, incident_id: int, who: str, result: str, notes: str) -> dict[str, Any] | None:
        done = self._db.execute(
            "UPDATE incidencias SET estado='cerrada', cerrada=?, cerrada_por=?, resultado=?, notas=? "
            "WHERE id=? AND estado!='cerrada'", (time.time(), who, result, notes, incident_id))
        if done.rowcount:
            self.log(incident_id, who, "estado", "Cierra la incidencia")
        return self.incident(incident_id)

    # ── moving to another receiver ──
    def history(self) -> dict[str, list[dict[str, Any]]]:
        """Signals and incidents. The photos stay: they would not fit."""
        incidents = self._all("SELECT * FROM incidencias ORDER BY id")
        logs: dict[int, list[dict[str, Any]]] = {}
        for row in self._all(f"SELECT incidencia_id,{','.join(LOG_FIELDS)} FROM bitacora ORDER BY id"):
            logs.setdefault(row.pop("incidencia_id"), []).append(row)
        return {
            "eventos": self._all(f"SELECT {','.join(EVENT_FIELDS)} FROM eventos ORDER BY id"),
            "incidencias": [{**{k: i[k] for k in INCIDENT_FIELDS}, "bitacora": logs.get(i["id"], [])} for i in incidents],
        }

    def missing_history(self, history: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
        """What is not here yet, so that the same file can be imported twice."""
        event_key = ("ts", "numero", "codigo", "fin")
        events = {tuple(r.values()) for r in self._all(f"SELECT {','.join(event_key)} FROM eventos")}
        incidents = {tuple(r.values()) for r in self._all("SELECT abierta,numero,tipo FROM incidencias")}
        return {
            "eventos": [e for e in history["eventos"] if tuple(e[k] for k in event_key) not in events],
            "incidencias": [i for i in history["incidencias"] if (i["abierta"], i["numero"], i["tipo"]) not in incidents],
        }

    def bring_in(self, accounts: list[dict[str, Any]], settings: dict[str, Any],
                 history: dict[str, list[dict[str, Any]]]) -> None:
        """All or nothing: it runs inside one transaction. Nothing already here is removed."""
        ids = {r["numero"]: r["id"] for r in self._all("SELECT id,numero FROM abonados")}
        for values in accounts:
            ids[values["numero"]] = self.save_account(values, ids.get(values["numero"]))
        self.save_settings(settings)
        history = self.missing_history(history)
        if history["eventos"]:
            # The log is read by id, so the old signals have to go before the new ones.
            cols = f"abonado_id,{','.join(EVENT_FIELDS)}"
            self._db.execute("DROP TABLE IF EXISTS temp.mezcla")
            self._db.execute(f"CREATE TEMP TABLE mezcla AS SELECT {cols} FROM eventos ORDER BY id")
            self._db.executemany(
                f"INSERT INTO mezcla({cols}) VALUES({','.join('?' * (len(EVENT_FIELDS) + 1))})",
                [(ids.get(e["numero"]), *(e[k] for k in EVENT_FIELDS)) for e in history["eventos"]])
            self._db.execute("DELETE FROM eventos")
            self._db.execute(f"INSERT INTO eventos({cols}) SELECT {cols} FROM mezcla ORDER BY ts, rowid")
            self._db.execute("DROP TABLE temp.mezcla")
        for incident in history["incidencias"]:
            cur = self._db.execute(
                f"INSERT INTO incidencias(abonado_id,{','.join(INCIDENT_FIELDS)}) VALUES({','.join('?' * (len(INCIDENT_FIELDS) + 1))})",
                (ids.get(incident["numero"], 0), *(incident[k] for k in INCIDENT_FIELDS)))
            self._db.executemany("INSERT INTO bitacora(incidencia_id,ts,quien,tipo,texto) VALUES(?,?,?,?,?)",
                                 [(cur.lastrowid, *(line[k] for k in LOG_FIELDS)) for line in incident["bitacora"]])

    # ── unknown senders and raw captures ──
    def unknown(self, number: str, ip: str, protocol: str, reason: str) -> None:
        self._db.execute(
            "INSERT INTO desconocidos VALUES(?,?,?,?,1,?) ON CONFLICT(numero) DO UPDATE SET "
            "ip=excluded.ip, protocolo=excluded.protocolo, motivo=excluded.motivo, veces=veces+1, ts=excluded.ts",
            (number, ip, protocol, reason, time.time()))
        self._db.execute(
            "DELETE FROM desconocidos WHERE numero NOT IN (SELECT numero FROM desconocidos ORDER BY ts DESC LIMIT ?)",
            (MAX_UNKNOWN,))

    def unknowns(self) -> list[dict[str, Any]]:
        return self._all("SELECT * FROM desconocidos ORDER BY ts DESC")

    def forget_unknown(self, number: str) -> None:
        self._db.execute("DELETE FROM desconocidos WHERE numero=?", (number,))

    def add_capture(self, ip: str, port: int, data: bytes, direction: str = "llega") -> None:
        self._db.execute("INSERT INTO capturas(ts,ip,puerto,datos,sentido) VALUES(?,?,?,?,?)", (time.time(), ip, port, data, direction))
        self._db.execute("DELETE FROM capturas WHERE id <= (SELECT MAX(id) FROM capturas) - ?", (MAX_CAPTURES,))

    def captures(self, limit: int = 200) -> list[dict[str, Any]]:
        return self._all("SELECT * FROM capturas ORDER BY id DESC LIMIT ?", limit)

    def clear_captures(self) -> None:
        self._db.execute("DELETE FROM capturas")

    # ── photos ──
    def add_photo(self, incident_id: int, entity: str, name: str, when: float, file: str) -> None:
        self._db.execute("INSERT INTO fotos(incidencia_id,camara,nombre,ts,fichero) VALUES(?,?,?,?,?)",
                         (incident_id, entity, name, when, file))

    def photos(self, incident_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
        found: dict[int, list[dict[str, Any]]] = {}
        for row in self._all("SELECT id,incidencia_id,nombre,ts FROM fotos WHERE incidencia_id IN "
                             f"({','.join('?' * len(incident_ids))}) ORDER BY id", *incident_ids):
            found.setdefault(row.pop("incidencia_id"), []).append(row)
        return found

    def photo_file(self, photo_id: int) -> str | None:
        row = self._one("SELECT fichero FROM fotos WHERE id=?", photo_id)
        return row["fichero"] if row else None

    def photo_files(self) -> list[str]:
        return [row["fichero"] for row in self._all("SELECT fichero FROM fotos")]

    def purge(self, days: int) -> None:
        self._db.execute("DELETE FROM eventos WHERE ts<?", (time.time() - days * 86400,))
        self._db.execute("DELETE FROM eventos WHERE id <= (SELECT MAX(id) FROM eventos) - ?", (MAX_EVENTS,))
        self._db.execute("DELETE FROM incidencias WHERE estado='cerrada' AND cerrada<?", (time.time() - days * 86400,))
        self._db.execute("DELETE FROM bitacora WHERE incidencia_id NOT IN (SELECT id FROM incidencias)")
        self._db.execute("DELETE FROM fotos WHERE incidencia_id NOT IN (SELECT id FROM incidencias)")
        self._db.execute("DELETE FROM fotos WHERE id <= (SELECT MAX(id) FROM fotos) - ?", (MAX_PHOTOS,))
