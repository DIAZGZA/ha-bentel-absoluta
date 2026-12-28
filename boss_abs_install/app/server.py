#!/usr/bin/env python3
"""BOSS ABS Install - add-on de Home Assistant.

Acceso a una central Bentel Absoluta por IP (ABS-IP, protocolo ITv2, puerto
3064) con vistas de instalador. Esta primera rebanada reutiliza el cliente ITv2
de ha-bentel-absoluta para: conectar, leer estado de zonas y particiones, y
armar/desarmar. La configuracion de instalador (secciones) se añadira despues.
"""
import asyncio
import collections
import json
import logging
import os
import sys
import time

from aiohttp import web

sys.path.insert(0, os.path.dirname(__file__))
from itv2.client import AbsolutaClient, ITv2Error  # noqa: E402
from itv2.const import ArmMode, UserActivity  # noqa: E402
from itv2.troubles import describe_trouble  # noqa: E402

LOG = logging.getLogger("boss_abs_install")

# Buffer en memoria de las ultimas lineas de log, para el visor de "Registros".
LOG_BUFFER: "collections.deque[str]" = collections.deque(maxlen=1000)


class _BufferHandler(logging.Handler):
    """Guarda cada linea de log formateada en LOG_BUFFER (excepto el acceso HTTP,
    que inunda el buffer con cada sondeo)."""

    def emit(self, record):
        try:
            if record.name == "aiohttp.access":
                return
            LOG_BUFFER.append(self.format(record))
        except Exception:  # noqa: BLE001
            pass


CLEAR_ACTIONS = {
    "alarm_memory": UserActivity.CLEAR_ALARM_MEMORY,
    "faults": UserActivity.CLEAR_FAULTS,
    "tampers": UserActivity.CLEAR_TAMPERS,
    "call_queue": UserActivity.CLEAR_CALL_QUEUE,
    "all": UserActivity.CLEAR_ALL,
}

CONF = {
    "panel_host": os.environ.get("PANEL_HOST", "").strip(),
    "panel_port": int(os.environ.get("PANEL_PORT", "3064") or 3064),
    "access_code": os.environ.get("ACCESS_CODE", ""),
    "poll_seconds": float(os.environ.get("POLL_SECONDS", "5") or 5),
    "arming_enabled": os.environ.get("ARMING_ENABLED", "true").lower() == "true",
    "bridge_token": os.environ.get("BRIDGE_TOKEN", "").strip(),
    "log_level": os.environ.get("LOG_LEVEL", "info"),
}

ARM_MODES = {
    "away": ArmMode.AWAY,
    "stay": ArmMode.STAY,
    "night": ArmMode.INSTANT_STAY,
    "force_away": ArmMode.FORCE_AWAY,
    "force_stay": ArmMode.FORCE_STAY,
}


# --- Instantanea de configuracion de instalador (exportada de BOSS) -----------
# La genera el usuario con tools/boss_export.py en el PC con BOSS y la deja en
# una de estas rutas. Contiene datos reales (sensibles): nunca se sube al repo.
CONFIG_SNAPSHOT_PATHS = [
    "/share/boss_config.json",
    "/config/boss_config.json",
    "/data/boss_config.json",
]
MASK = "\u2022\u2022\u2022\u2022\u2022\u2022"
_cfg_cache = {"path": None, "mtime": 0.0, "data": None}


def load_config_snapshot():
    for p in CONFIG_SNAPSHOT_PATHS:
        try:
            st = os.stat(p)
        except OSError:
            continue
        if _cfg_cache["path"] == p and _cfg_cache["mtime"] == st.st_mtime:
            return _cfg_cache["data"]
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:  # noqa: BLE001
            LOG.warning("No pude leer la instantanea %s: %s", p, e)
            continue
        _cfg_cache.update(path=p, mtime=st.st_mtime, data=data)
        LOG.info("Instantanea de configuracion cargada de %s", p)
        return data
    return None


def _setup_logging():
    lvl = {
        "trace": logging.DEBUG, "debug": logging.DEBUG, "info": logging.INFO,
        "notice": logging.INFO, "warning": logging.WARNING,
        "error": logging.ERROR, "fatal": logging.CRITICAL,
    }.get(CONF["log_level"], logging.INFO)
    fmt = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    logging.basicConfig(level=lvl, format=fmt)
    bh = _BufferHandler()
    bh.setFormatter(logging.Formatter(fmt))
    bh.setLevel(lvl)
    logging.getLogger().addHandler(bh)


def build_state(c: AbsolutaClient) -> dict:
    parts = {}
    for pid, ps in sorted(c.partitions.items()):
        parts[pid] = {
            "id": pid,
            "label": c.partition_labels.get(pid) or f"Particion {pid}",
            "armed": ps.armed,
            "stay": ps.stay,
            "away": ps.away,
            "ready": ps.ready,
            "alarm": ps.alarm,
            "entry_delay": ps.entry_delay,
            "exit_delay": ps.exit_delay,
            "troubles": ps.troubles,
        }
    zones = {}
    for zid, zs in sorted(c.zones.items()):
        zones[zid] = {
            "id": zid,
            "label": c.zone_labels.get(zid) or f"Zona {zid}",
            "open": zs.open,
            "alarm": zs.alarm,
            "tamper": zs.tamper,
            "fault": zs.fault,
            "low_battery": zs.low_battery,
            "bypassed": zs.bypassed,
        }
    troubles = []
    for (devt, trt, num), status in (getattr(c, "active_troubles", {}) or {}).items():
        try:
            name = describe_trouble(devt, trt, num, False)
        except Exception:  # noqa: BLE001
            name = f"0x{devt:02X}/0x{trt:02X}/{num}"
        troubles.append({"name": name, "status": status})
    info = c.info
    return {
        "connected": c.connected,
        "stage": c.stage,
        "troubles": troubles,
        "host": c.host,
        "port": c.port,
        "arming_enabled": CONF["arming_enabled"],
        "panel": {
            "firmware": getattr(info, "firmware", None),
            "product_id": getattr(info, "product_id", None),
            "identifier": getattr(info, "identifier", None),
            "max_zones": getattr(info, "max_zones", None),
            "max_partitions": getattr(info, "max_partitions", None),
        },
        "system_label": c.system_label,
        "partitions": parts,
        "zones": zones,
    }


async def api_state(request):
    return web.json_response(build_state(request.app["client"]))


async def api_arm(request):
    if not CONF["arming_enabled"]:
        return web.json_response({"error": "arming disabled"}, status=403)
    data = await request.json()
    part = int(data.get("partition", 0))
    mode = ARM_MODES.get(str(data.get("mode", "away")).lower(), ArmMode.AWAY)
    try:
        await request.app["client"].arm(part, mode)
        LOG.info("Armar particion %s (%s): OK", part, data.get("mode", "away"))
        return web.json_response({"ok": True})
    except ITv2Error as e:
        LOG.warning("Armar particion %s (%s) rechazado: %s", part, data.get("mode", "away"), e)
        hint = ""
        if "0x0900" in str(e):
            hint = (" — posible causa: zonas abiertas o particion no lista. "
                    "Prueba 'Forzar armado', o cierra/anula las zonas abiertas.")
        return web.json_response({"error": str(e) + hint}, status=400)


async def api_disarm(request):
    if not CONF["arming_enabled"]:
        return web.json_response({"error": "arming disabled"}, status=403)
    data = await request.json()
    part = int(data.get("partition", 0))
    try:
        await request.app["client"].disarm(part)
        LOG.info("Desarmar particion %s: OK", part)
        return web.json_response({"ok": True})
    except ITv2Error as e:
        LOG.warning("Desarmar particion %s rechazado: %s", part, e)
        return web.json_response({"error": str(e)}, status=400)


async def api_bypass(request):
    """Anula (bypass) o readmite zonas por ITv2 (074A).

    {"zone": N, "bypass": true|false} para una zona, o
    {"all_open": true, "partition": P} para anular todas las zonas abiertas de la
    particion (0 = todas). Cada bypass cuesta una reconexion de la sesion."""
    if not CONF["arming_enabled"]:
        return web.json_response({"error": "arming disabled"}, status=403)
    data = await request.json()
    client = request.app["client"]
    try:
        if data.get("all_open"):
            part = int(data.get("partition", 0))
            zones = client.open_zones(part)
            for z in zones:
                await client.set_zone_bypass(z, True)
            LOG.info("Anuladas %d zonas abiertas (particion %s): %s", len(zones), part, zones)
            client.request_refresh()
            return web.json_response({"ok": True, "zones": zones})
        zone = int(data["zone"])
        bypass = bool(data.get("bypass", True))
        await client.set_zone_bypass(zone, bypass)
        LOG.info("%s zona %s: OK", "Anular" if bypass else "Readmitir", zone)
        client.request_refresh()
        return web.json_response({"ok": True, "zones": [zone]})
    except (ITv2Error, KeyError, ValueError) as e:
        LOG.warning("Bypass rechazado: %s", e)
        return web.json_response({"error": str(e)}, status=400)


async def api_refresh(request):
    request.app["client"].request_refresh()
    return web.json_response({"ok": True})


async def api_clear(request):
    """Borra en el panel: memoria de alarmas/eventos, fallos, tampers, cola de
    llamadas o todo (ITv2 UserActivity)."""
    data = await request.json()
    action = str(data.get("action", "alarm_memory")).lower()
    act = CLEAR_ACTIONS.get(action)
    if act is None:
        return web.json_response({"error": f"accion desconocida: {action}"}, status=400)
    try:
        await request.app["client"].user_activity(int(act))
        LOG.info("Borrado '%s' enviado al panel.", action)
        request.app["client"].request_refresh()
        return web.json_response({"ok": True})
    except ITv2Error as e:
        LOG.warning("Borrado '%s' rechazado: %s", action, e)
        return web.json_response({"error": str(e)}, status=400)


async def api_logs(request):
    try:
        limit = int(request.query.get("limit", "300"))
    except ValueError:
        limit = 300
    limit = max(1, min(limit, len(LOG_BUFFER) or 1))
    lines = list(LOG_BUFFER)[-limit:]
    return web.json_response({"lines": lines, "total": len(LOG_BUFFER)})


async def api_logs_clear(request):
    LOG_BUFFER.clear()
    LOG.info("Visor de registros limpiado.")
    return web.json_response({"ok": True})


async def api_config(request):
    """Devuelve la instantanea de configuracion de instalador (si existe).

    Los valores marcados 'sensible' se enmascaran salvo que se pida ?reveal=1
    (el ingress ya exige autenticacion de Home Assistant)."""
    data = load_config_snapshot()
    if not data:
        return web.json_response({"available": False})
    reveal = request.query.get("reveal") == "1"
    cats = {}
    for cname, items in (data.get("categories") or {}).items():
        out = []
        for e in items:
            val = e.get("value")
            sens = bool(e.get("sensitive"))
            if sens and not reveal:
                val = MASK
            out.append({
                "type": e.get("type"), "i": e.get("cat_index"),
                "ti": e.get("type_index"), "p": e.get("partition"),
                "value": val, "sensitive": sens,
            })
        cats[cname] = out
    meta = {k: data.get(k) for k in (
        "account", "model", "device_type", "device_ver",
        "version_number", "version_date", "exported_utc", "option_count")}
    return web.json_response({"available": True, "meta": meta, "categories": cats})


async def api_config_upload(request):
    """Recibe una instantanea boss_config.json (subida desde el panel web) y la
    guarda en /data (persistente), sin necesidad de /share ni acceso por SSH."""
    try:
        raw = await request.read()
        data = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        return web.json_response({"error": f"JSON invalido: {e}"}, status=400)
    if not isinstance(data, dict) or "categories" not in data:
        return web.json_response(
            {"error": "No parece una instantanea de BOSS (falta 'categories')."}, status=400)
    try:
        os.makedirs("/data", exist_ok=True)
        with open("/data/boss_config.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:  # noqa: BLE001
        return web.json_response({"error": f"No pude guardar: {e}"}, status=500)
    _cfg_cache.update(path=None, mtime=0.0, data=None)  # invalida cache
    LOG.info("Instantanea importada por el panel web (%s opciones).", data.get("option_count"))
    return web.json_response({"ok": True, "option_count": data.get("option_count"),
                              "model": data.get("model")})


async def api_backup(request):
    """Descarga la copia de seguridad: la instantanea de configuracion guardada
    en /data, tal cual, para volver a importarla cuando haga falta. Contiene
    datos sensibles (codigos, telefonos): guardala en lugar seguro. El ingress ya
    exige autenticacion de Home Assistant."""
    path = "/data/boss_config.json"
    if not os.path.exists(path):
        return web.json_response(
            {"error": "No hay configuracion guardada que respaldar. Importa una primero."},
            status=404,
        )
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except Exception as e:  # noqa: BLE001
        return web.json_response({"error": f"No pude leer la copia: {e}"}, status=500)
    stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
    return web.Response(
        body=raw,
        content_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="boss_abs_install_backup_{stamp}.json"'
        },
    )


async def panel_page(request):
    return web.Response(text=PANEL_HTML, content_type="text/html")


async def _connect_loop(c):
    """Conecta con la central y reintenta sin parar, para que el add-on (y sus
    vistas de Configuracion/Registros) siga en pie aunque la central este apagada,
    ocupada o inalcanzable."""
    delay = 10
    while True:
        try:
            await c.start()
            LOG.info("Cliente ITv2 conectado -> %s:%s", CONF["panel_host"], CONF["panel_port"])
            return
        except Exception as e:  # noqa: BLE001
            LOG.warning("No pude conectar con la central (%s). Reintento en %ss.", e, delay)
            try:
                await c.stop()
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)


async def on_start(app):
    c = AbsolutaClient(
        CONF["panel_host"],
        CONF["access_code"],
        port=CONF["panel_port"],
        poll_interval=CONF["poll_seconds"],
    )
    app["client"] = c
    if not CONF["panel_host"]:
        LOG.warning("panel_host vacio: configura la IP de la central Absoluta (ABS-IP).")
        return
    # No bloquear el arranque del servidor web si la central no responde.
    app["connect_task"] = asyncio.create_task(_connect_loop(c))


async def on_cleanup(app):
    task = app.get("connect_task")
    if task:
        task.cancel()
    c = app.get("client")
    if c:
        await c.stop()


@web.middleware
async def _auth_mw(request, handler):
    """El bridge comparte la unica sesion ITv2 con otros add-ons (p.ej. la CRA).
    Las llamadas por ingress ya las autentica Supervisor (traen X-Ingress-Path);
    las llamadas directas de otro add-on deben traer el token del bridge."""
    if request.path.startswith("/api/") and "X-Ingress-Path" not in request.headers:
        token = CONF["bridge_token"]
        if not token or request.headers.get("X-Bridge-Token") != token:
            return web.json_response({"error": "unauthorized"}, status=401)
    return await handler(request)


def main():
    _setup_logging()
    app = web.Application(client_max_size=16 * 1024 * 1024, middlewares=[_auth_mw])
    app.router.add_get("/", panel_page)
    app.router.add_get("/api/state", api_state)
    app.router.add_post("/api/arm", api_arm)
    app.router.add_post("/api/disarm", api_disarm)
    app.router.add_post("/api/bypass", api_bypass)
    app.router.add_post("/api/refresh", api_refresh)
    app.router.add_get("/api/config", api_config)
    app.router.add_post("/api/config/upload", api_config_upload)
    app.router.add_get("/api/backup", api_backup)
    app.router.add_post("/api/clear", api_clear)
    app.router.add_get("/api/logs", api_logs)
    app.router.add_post("/api/logs/clear", api_logs_clear)
    app.on_startup.append(on_start)
    app.on_cleanup.append(on_cleanup)
    web.run_app(app, host="0.0.0.0", port=8099)


PANEL_HTML = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BOSS ABS Install</title>
<style>
 body{font-family:system-ui,sans-serif;margin:0;background:#0f1115;color:#e6e6e6}
 header{padding:14px 20px;background:#151924;border-bottom:1px solid #222;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
 h1{font-size:17px;margin:0} .sub{font-size:12px;color:#9aa}
 nav{display:flex;gap:6px}
 nav button{background:#232a38;color:#cdd}
 nav button.active{background:#2b6cff;color:#fff}
 .wrap{padding:16px;max-width:1000px;margin:0 auto}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
 .card{background:#151924;border:1px solid #222;border-radius:12px;padding:12px}
 .tag{display:inline-block;font-size:11px;padding:2px 7px;border-radius:999px;margin:2px 3px 0 0}
 .on{background:#3ad17a22;color:#3ad17a;border:1px solid #3ad17a55}
 .off{background:#2a2f3a;color:#9aa}
 .al{background:#ff6b6b22;color:#ff6b6b;border:1px solid #ff6b6b55}
 .ok{color:#3ad17a}.bad{color:#ff6b6b}
 button{background:#2b6cff;color:#fff;border:0;border-radius:8px;padding:6px 10px;margin:3px 3px 0 0;cursor:pointer;font-size:12px}
 button.d{background:#444b5a} button:disabled{opacity:.4;cursor:not-allowed}
 h2{font-size:13px;color:#9aa;margin:18px 0 8px;text-transform:uppercase;letter-spacing:.04em}
 .hidden{display:none}
 .toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
 input[type=search]{background:#0c0f14;border:1px solid #2a2f3a;color:#e6e6e6;border-radius:8px;padding:7px 10px;min-width:220px}
 label.chk{font-size:12px;color:#9aa;display:flex;gap:6px;align-items:center;cursor:pointer}
 details{background:#151924;border:1px solid #222;border-radius:10px;margin:8px 0;padding:4px 12px}
 details>summary{cursor:pointer;font-size:13px;padding:8px 0;color:#cdd}
 details>summary b{color:#fff}
 table{width:100%;border-collapse:collapse;font-size:12.5px}
 td{padding:4px 8px;border-top:1px solid #1d2230;vertical-align:top}
 td.k{color:#9aa;white-space:nowrap} td.ix{color:#67708a;text-align:right;width:46px}
 td.v{color:#e6e6e6;font-family:ui-monospace,Consolas,monospace}
 .lock{color:#c7a94a;font-size:11px;margin-left:5px}
 .note{color:#9aa;font-size:13px;line-height:1.5;background:#151924;border:1px solid #222;border-radius:10px;padding:14px}
 code{background:#0c0f14;border:1px solid #2a2f3a;border-radius:5px;padding:1px 5px;font-size:12px}
 pre.log{background:#0c0f14;border:1px solid #222;border-radius:10px;padding:12px;font-size:12px;line-height:1.45;white-space:pre-wrap;word-break:break-word;max-height:68vh;overflow:auto;margin:0;color:#cdd}
 button.warn{background:#8a5a1a}
</style></head>
<body>
<header>
 <div><h1>BOSS ABS Install</h1><div class="sub" id="sub">conectando…</div></div>
 <nav>
  <button id="tab-state" class="active" onclick="show('state')">Estado</button>
  <button id="tab-config" onclick="show('config')">Configuración</button>
  <button id="tab-logs" onclick="show('logs')">Registros</button>
  <button class="d" onclick="refresh()">Actualizar</button>
 </nav>
</header>

<div class="wrap" id="view-state">
 <h2>Avisos del panel</h2><div id="troubles"><span class="sub">—</span></div>
 <h2>Particiones</h2><div class="grid" id="parts"></div>
 <h2>Zonas</h2><div class="grid" id="zones"></div>
 <h2>Mantenimiento</h2>
 <div class="sub" style="margin-bottom:6px">Borra los avisos en memoria (fallos/tampers/alarmas) que impiden armar. Requiere estar conectado a la central.</div>
 <div>
  <button class="warn" onclick="clearAction('all','Borrar TODOS los avisos del panel (fallos, tampers y memoria de alarmas)?')">Borrar todos los avisos</button>
  <button class="d" onclick="clearAction('faults','Borrar los fallos memorizados?')">Borrar fallos</button>
  <button class="d" onclick="clearAction('tampers','Borrar los tampers memorizados?')">Borrar tampers</button>
  <button class="d" onclick="clearAction('alarm_memory','Borrar la memoria de alarmas?')">Borrar memoria de alarmas</button>
 </div>
</div>

<div class="wrap hidden" id="view-config">
 <div id="cfg-meta" class="sub"></div>
 <div class="toolbar">
  <input type="search" id="cfg-q" placeholder="Buscar (tipo o valor)…" oninput="renderConfig()">
  <label class="chk"><input type="checkbox" id="cfg-reveal" onchange="loadConfig()"> Mostrar valores sensibles</label>
  <input type="file" id="cfg-file" accept="application/json,.json" style="display:none" onchange="uploadCfg(this)">
  <button class="d" onclick="document.getElementById('cfg-file').click()">Importar .json</button>
  <button class="d" onclick="backupCfg()" title="Descarga la configuración guardada (contiene datos sensibles)">💾 Copia de seguridad</button>
 </div>
 <div id="cfg-body"></div>
</div>

<div class="wrap hidden" id="view-logs">
 <div class="toolbar">
  <input type="search" id="log-q" placeholder="Filtrar líneas…" oninput="renderLogs()">
  <label class="chk"><input type="checkbox" id="log-auto" checked> Auto-refresco</label>
  <button class="d" onclick="loadLogs()">Actualizar</button>
  <button class="warn" onclick="clearLogs()">Limpiar</button>
 </div>
 <pre class="log" id="log-body">—</pre>
</div>

<script>
let ARM=true, CFG=null, LOGS=[];
const CAT_ES={
 Zone:'Zonas',Partition:'Particiones',User:'Usuarios',PGM:'Salidas PGM',System:'Sistema',
 Communications:'Comunicaciones',Keypad:'Teclados',WirelessModule:'Módulo inalámbrico',
 EventSch:'Programación horaria',VoiceDialer:'Marcador de voz',SMSDialer:'Marcador SMS',
 KeyReader:'Lectores de proximidad',EventsAndActions:'Eventos y acciones',IPModule:'Módulo IP',
 GSMModule:'Módulo GSM',Email:'Correos electrónicos',EventBuffer:'Memoria de eventos',
 DLS:'Programación (DLS)',Function:'Funciones',PowerStation:'Fuente de alimentación',
 ExpIn:'Expansores de entradas',ExpOut:'Expansores de salidas',Temp:'Temporal',
 Timer:'Temporizadores',Status:'Estado',WirelessKey:'Mandos inalámbricos',
 ZoneExpander:'Expansor de zonas',Camera:'Cámaras',Keypad2:'Teclados',SerialOutput:'Salida serie',
 AccessControl:'Control de acceso',UserProfile:'Perfiles de usuario',TimerEvent:'Eventos de temporizador'
};
const TYPE_ES={
 Label:'Etiqueta',Description:'Descripción',ArmingMode:'Modo de armado',ZoneType:'Tipo de zona',
 Window:'Ventana',WirelessDevice:'Dispositivo inalámbrico',KeyLabel:'Etiqueta de llave',
 LanguageSelection:'Idioma',AccessCode:'Código de acceso',CardNumber:'Nº de tarjeta',
 PhoneNumber:'Nº de teléfono',AccountCode:'Código de cuenta',StaticIPAddress:'Dirección IP',
 StaticDNSServerAddress:'Servidor DNS',DefaultGateway:'Puerta de enlace',SubnetMask:'Máscara de subred',
 FirmwareVersion:'Versión de firmware',EntryDelay:'Retardo de entrada',ExitDelay:'Retardo de salida',
 BellTime:'Tiempo de sirena',Partition:'Partición',Enabled:'Habilitado',Enable:'Habilitar',
 Bypass:'Anulación',ChimeEnable:'Timbre',InputNumber:'Nº de entrada',OutputType:'Tipo de salida',
 ActivateOutput:'Activar salida',DeactivateOutput:'Desactivar salida',SuperKey1Macro:'Macro tecla 1',
 TimeTableTitle:'Tabla horaria',RFJamType:'Detección de inhibición RF'
};
function catEs(c){return CAT_ES[c]||c;}
function typeEs(t){return TYPE_ES[t]||t;}
function t(txt,cls){return '<span class="tag '+cls+'">'+txt+'</span>';}
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
async function post(u,b){await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});setTimeout(tick,400);}
function refresh(){post('api/refresh');}
async function arm(p,m){
 try{
   const r=await fetch('api/arm',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({partition:p,mode:m})});
   const d=await r.json().catch(()=>({}));
   if(d&&d.error) alert('No se pudo armar: '+d.error);
 }catch(e){ alert('Error: '+e); }
 setTimeout(tick,400);
}
async function disarm(p){
 try{
   const r=await fetch('api/disarm',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({partition:p})});
   const d=await r.json().catch(()=>({}));
   if(d&&d.error) alert('No se pudo desarmar: '+d.error);
 }catch(e){ alert('Error: '+e); }
 setTimeout(tick,400);
}
function show(v){
 for(const n of ['state','config','logs']){
   document.getElementById('view-'+n).classList.toggle('hidden',v!==n);
   document.getElementById('tab-'+n).classList.toggle('active',v===n);
 }
 if(v==='config' && CFG===null) loadConfig();
 if(v==='logs') loadLogs();
}
async function clearAction(action,msg){
 if(!confirm(msg||'¿Confirmar?')) return;
 try{
   const r=await fetch('api/clear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});
   const d=await r.json();
   if(!d.ok) alert('Rechazado: '+(d.error||'?'));
 }catch(e){ alert('Error: '+e); }
 setTimeout(tick,500);
}
async function loadLogs(){
 try{ const d=await (await fetch('api/logs?limit=1000')).json(); LOGS=d.lines||[]; }catch(e){ return; }
 renderLogs();
}
function renderLogs(){
 const q=(document.getElementById('log-q').value||'').toLowerCase();
 const el=document.getElementById('log-body');
 const near=el.scrollHeight-el.scrollTop-el.clientHeight<40;
 const lines=q?LOGS.filter(l=>l.toLowerCase().includes(q)):LOGS;
 el.textContent=lines.length?lines.join('\\n'):'(sin registros)';
 if(near) el.scrollTop=el.scrollHeight;
}
async function clearLogs(){
 if(!confirm('¿Limpiar el visor de registros?')) return;
 try{ await fetch('api/logs/clear',{method:'POST'}); }catch(e){}
 loadLogs();
}
async function tick(){
 let s; try{ s=await (await fetch('api/state')).json(); }catch(e){return;}
 ARM=s.arming_enabled;
 const pz=s.panel||{};
 document.getElementById('sub').innerHTML =
   (s.connected?'<span class=ok>CONECTADO</span>':'<span class=bad>desconectado ('+s.stage+')</span>')
   + ' · ' + s.host + ':' + s.port
   + (pz.firmware?(' · fw '+pz.firmware):'') + (s.system_label?(' · '+esc(s.system_label)):'');
 const P=document.getElementById('parts'); P.innerHTML='';
 for(const k in s.partitions){const p=s.partitions[k];
   let tags=''; tags+=p.armed?t(p.stay?'ARMADO STAY':(p.away?'ARMADO AWAY':'ARMADO'),'on'):t('desarmado','off');
   if(p.ready)tags+=t('lista','on'); if(p.alarm)tags+=t('ALARMA','al');
   if(p.entry_delay)tags+=t('entrada','al'); if(p.exit_delay)tags+=t('salida','al');
   if(p.troubles)tags+=t('avería','al');
   let btns = ARM ? ('<div>'
     + '<button onclick="arm('+p.id+',\\'away\\')">Armar AWAY</button>'
     + '<button onclick="arm('+p.id+',\\'stay\\')">Armar STAY</button>'
     + '<button class=d onclick="disarm('+p.id+')">Desarmar</button>'
     + '<button class=warn title="Arma aunque haya zonas abiertas (las anula)" onclick="arm('+p.id+',\\'force_away\\')">Forzar AWAY</button>'
     + '<button class=warn title="Arma parcial aunque haya zonas abiertas" onclick="arm('+p.id+',\\'force_stay\\')">Forzar STAY</button>'
     + '</div>') : '';
   P.innerHTML += '<div class="card"><b>'+esc(p.label)+'</b><div>'+tags+'</div>'+btns+'</div>';
 }
 const Z=document.getElementById('zones'); Z.innerHTML='';
 for(const k in s.zones){const z=s.zones[k];
   let tags=z.open?t('ABIERTA','al'):t('cerrada','on');
   if(z.bypassed)tags+=t('anulada','off'); if(z.alarm)tags+=t('ALARMA','al');
   if(z.tamper)tags+=t('tamper','al'); if(z.fault)tags+=t('fallo','al');
   if(z.low_battery)tags+=t('batería','al');
   Z.innerHTML += '<div class="card"><b>'+z.id+'. '+esc(z.label)+'</b><div>'+tags+'</div></div>';
 }
 const T=document.getElementById('troubles');
 const tr=s.troubles||[];
 T.innerHTML = tr.length
   ? tr.map(x=>'<span class="tag al">'+esc(x.name)+(x.status==='memory'?' (memoria)':'')+'</span>').join(' ')
   : '<span class="sub">Sin avisos activos.</span>';
}
async function loadConfig(){
 const rev=document.getElementById('cfg-reveal').checked?'?reveal=1':'';
 try{ CFG=await (await fetch('api/config'+rev)).json(); }catch(e){ CFG={available:false}; }
 renderConfig();
}
async function backupCfg(){
 try{
   const r=await fetch('api/backup');
   if(!r.ok){ const d=await r.json().catch(()=>({})); alert('No hay copia: '+(d.error||r.status)); return; }
   const blob=await r.blob();
   const cd=r.headers.get('Content-Disposition')||'';
   const m=cd.match(/filename="([^"]+)"/);
   const a=document.createElement('a');
   a.href=URL.createObjectURL(blob); a.download=m?m[1]:'boss_abs_install_backup.json';
   document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(a.href);
 }catch(e){ alert('Error descargando la copia: '+e); }
}
async function uploadCfg(inp){
 const f=inp.files[0]; if(!f){return;}
 let txt; try{ txt=await f.text(); }catch(e){ alert('No pude leer el fichero'); return; }
 try{
   const r=await fetch('api/config/upload',{method:'POST',headers:{'Content-Type':'application/json'},body:txt});
   const d=await r.json();
   if(d.ok){ document.getElementById('cfg-reveal').checked=false; loadConfig(); }
   else{ alert('Error: '+(d.error||'desconocido')); }
 }catch(e){ alert('Error subiendo: '+e); }
 inp.value='';
}
function renderConfig(){
 const body=document.getElementById('cfg-body'), meta=document.getElementById('cfg-meta');
 if(!CFG||!CFG.available){
   meta.textContent='';
   body.innerHTML='<div class="note"><b>No hay instantánea de configuración.</b><br><br>'
    +'1) Genera una en el PC con BOSS instalado:<br>'
    +'<code>python tools/boss_export.py "ruta\\\\a\\\\dlspronet.db" "NombreCuenta" boss_config.json</code><br><br>'
    +'2) Pulsa <b>Importar .json</b> (arriba) y elige el <code>boss_config.json</code>. '
    +'También puedes copiarlo a la carpeta <code>/share</code> de Home Assistant.<br><br>'
    +'Contiene datos sensibles del panel: mantenla privada, no la subas a ningún repositorio.</div>';
   return;
 }
 const m=CFG.meta||{};
 meta.innerHTML='Modelo <b>'+esc(m.model||'?')+'</b> · versión '+esc(m.version_number)
   +' ('+esc(m.version_date||'')+') · '+esc(m.option_count)+' opciones · exportado '+esc(m.exported_utc||'');
 const q=(document.getElementById('cfg-q').value||'').toLowerCase();
 const cats=CFG.categories||{};
 const names=Object.keys(cats).sort((a,b)=>cats[b].length-cats[a].length);
 let html='';
 for(const cn of names){
   let rows='';
   for(const e of cats[cn]){
     const hay=(e.type+' '+typeEs(e.type)+' '+catEs(cn)+' '+e.value).toLowerCase().includes(q);
     if(q&&!hay) continue;
     const ix=(e.ti!=null?e.ti:e.i);
     const tlabel=typeEs(e.type);
     const torig=(tlabel!==e.type)?' <span style="color:#5a6276">('+esc(e.type)+')</span>':'';
     rows+='<tr><td class="k">'+esc(tlabel)+torig+(e.sensitive?'<span class="lock">🔒</span>':'')
       +'</td><td class="ix">'+esc(ix!=null?ix:'')+'</td><td class="v">'+esc(e.value)+'</td></tr>';
   }
   if(!rows) continue;
   const n=cats[cn].length;
   html+='<details'+(q?' open':'')+'><summary><b>'+esc(catEs(cn))+'</b> · '+n+'</summary>'
     +'<table>'+rows+'</table></details>';
 }
 body.innerHTML=html||'<div class="note">Sin coincidencias.</div>';
}
setInterval(tick,2000); tick();
setInterval(function(){
 if(!document.getElementById('view-logs').classList.contains('hidden') && document.getElementById('log-auto').checked) loadLogs();
},3000);
</script>
</body></html>"""


if __name__ == "__main__":
    main()
