"""Contact ID and SIA event codes, with their meaning in Spanish."""

from __future__ import annotations

import re
from dataclasses import dataclass

ALARMA, AVERIA, ANULACION = "alarma", "averia", "anulacion"
ARMADO, DESARMADO, PRUEBA, INFO = "armado", "desarmado", "prueba", "info"


@dataclass
class Event:
    """What the panel says, already understood."""

    code: str
    text: str
    category: str
    restore: bool = False
    area: str = ""
    zone: str = ""
    user: str = ""
    name: str = ""


CID = {
    100: "Emergencia médica", 101: "Pulsador de emergencia personal", 102: "Sin señal de vida",
    110: "Incendio", 111: "Humo", 112: "Combustión", 113: "Flujo de agua", 114: "Calor",
    115: "Pulsador de incendio", 116: "Conducto", 117: "Llama", 118: "Prealarma de incendio",
    120: "Pánico", 121: "Coacción", 122: "Pánico silencioso", 123: "Pánico audible",
    124: "Coacción, acceso concedido", 125: "Coacción, salida concedida",
    130: "Robo", 131: "Robo, perímetro", 132: "Robo, interior", 133: "Robo, zona 24 horas",
    134: "Robo, entrada o salida", 135: "Robo, día o noche", 136: "Robo, exterior",
    137: "Sabotaje", 138: "Alarma cercana", 139: "Intrusión verificada",
    140: "Alarma general", 141: "Bus abierto", 142: "Bus en cortocircuito",
    143: "Fallo de módulo de expansión", 144: "Sabotaje de detector",
    145: "Sabotaje de módulo", 146: "Robo silencioso", 147: "Fallo de supervisión de detector",
    150: "Zona técnica 24 horas", 151: "Gas", 152: "Refrigeración", 153: "Falta de calefacción",
    154: "Fuga de agua", 155: "Rotura de lámina", 156: "Problema de día",
    157: "Nivel bajo de gas", 158: "Temperatura alta", 159: "Temperatura baja",
    161: "Falta de ventilación", 162: "Monóxido de carbono", 163: "Nivel de depósito",
    200: "Supervisión de incendio", 201: "Presión de agua baja", 202: "CO2 bajo",
    203: "Sensor de válvula", 204: "Nivel de agua bajo", 205: "Bomba activada",
    206: "Fallo de bomba",
    300: "Avería del sistema", 301: "Falta de corriente", 302: "Batería baja",
    303: "Error de memoria RAM", 304: "Error de memoria ROM", 305: "Reinicio del sistema",
    306: "Cambio en la programación", 307: "Fallo del autotest", 308: "Sistema parado",
    309: "Fallo en la prueba de batería", 310: "Fallo de tierra", 311: "Batería ausente o agotada",
    312: "Sobreconsumo", 313: "Reinicio por el instalador",
    320: "Avería de sirena o relé", 321: "Avería de sirena 1", 322: "Avería de sirena 2",
    330: "Avería de periférico", 331: "Bus abierto", 332: "Bus en cortocircuito",
    333: "Avería de módulo", 334: "Avería de repetidor", 337: "Fallo de alimentación de módulo",
    338: "Batería baja de módulo", 341: "Sabotaje de módulo", 342: "Sin corriente en módulo",
    343: "Fallo del autotest de módulo", 344: "Interferencia de radio",
    350: "Fallo de comunicación", 351: "Fallo de línea telefónica 1",
    352: "Fallo de línea telefónica 2", 353: "Avería de transmisor de radio",
    354: "No se pudo comunicar el evento", 355: "Sin supervisión de radio",
    356: "Sin sondeo de la central receptora",
    370: "Avería de lazo", 371: "Lazo abierto", 372: "Lazo en cortocircuito",
    373: "Avería de incendio", 374: "Error de salida", 378: "Zonas cruzadas",
    380: "Avería de detector", 381: "Detector vía radio sin señal",
    382: "Módulo sin supervisión", 383: "Sabotaje de detector",
    384: "Batería baja de detector", 385: "Detector de humo sucio",
    386: "Detector de humo sensible", 389: "Fallo del autotest de detector",
    391: "Detector sin actividad", 393: "Mantenimiento necesario",
    400: "Armado o desarmado", 401: "por usuario", 402: "de grupo", 403: "automático",
    404: "fuera de hora", 405: "aplazado", 406: "Alarma cancelada", 407: "a distancia",
    408: "rápido", 409: "con llave",
    411: "Petición de rellamada", 412: "Descarga de datos correcta", 413: "Acceso fallido",
    421: "Acceso denegado", 422: "Acceso de usuario", 423: "Acceso forzado",
    424: "Salida denegada", 425: "Salida concedida",
    441: "parcial", 442: "parcial con llave",
    450: "fuera de horario", 451: "antes de hora", 452: "después de hora",
    453: "No se ha desarmado a su hora", 454: "No se ha armado a su hora",
    455: "Fallo del armado automático", 456: "parcial", 457: "Error de salida del usuario",
    458: "Usuario en el interior", 459: "Alarma justo después de armar",
    461: "Código erróneo", 462: "Código correcto", 463: "Rearmado tras alarma",
    464: "Tiempo de armado ampliado", 465: "Pulsador de pánico restablecido",
    466: "Instalador en la instalación",
    501: "Lector desactivado", 520: "Sirena desactivada", 521: "Sirena 1 desactivada",
    522: "Sirena 2 desactivada", 531: "Módulo añadido", 532: "Módulo quitado",
    551: "Comunicador desactivado", 552: "Transmisor de radio desactivado",
    553: "Programación remota desactivada",
    570: "Zona anulada", 571: "Zona de incendio anulada", 572: "Zona 24 horas anulada",
    573: "Zona de robo anulada", 574: "Grupo anulado", 575: "Zona anulada por exceso de saltos",
    576: "Zona de acceso anulada", 577: "Punto de acceso anulado",
    601: "Prueba manual", 602: "Prueba periódica", 603: "Prueba periódica de radio",
    604: "Prueba de incendio", 605: "Informe de estado", 606: "Escucha a continuación",
    607: "Modo de prueba de paseo", 608: "Prueba periódica con avería",
    609: "Transmisor de vídeo activo", 611: "Punto probado correcto",
    612: "Punto no probado", 613: "Zona de intrusión probada", 614: "Zona de incendio probada",
    615: "Zona de pánico probada", 616: "Petición de servicio",
    621: "Memoria de eventos borrada", 622: "Memoria de eventos al 50 %",
    623: "Memoria de eventos al 90 %", 624: "Memoria de eventos llena",
    625: "Hora cambiada", 626: "Hora incorrecta", 627: "Entrada en programación",
    628: "Salida de programación", 629: "Marca de 32 horas en la memoria",
    631: "Cambio de calendario de excepciones", 654: "Sistema inactivo",
}
# Codes whose qualifier says "1 = disarm, 3 = arm" instead of "new / restore".
_CID_OPEN_CLOSE = {400, 401, 402, 403, 404, 405, 407, 408, 409, 441, 442, 450, 451, 452, 456}
# Codes where the last field is a user, not a zone.
_CID_USER = {121, 124, 125, 411, 412, 413, 421, 422, 423, 424, 425, 461, 462, 466, 607, 625, 627, 628}

# code: (meaning, category, is it a restore?, does the number mean a user?)
SIA = {
    "AR": ("Corriente recuperada", AVERIA, 1, 0), "AT": ("Falta de corriente", AVERIA, 0, 0),
    "BA": ("Robo", ALARMA, 0, 0), "BB": ("Zona de robo anulada", ANULACION, 0, 0),
    "BC": ("Alarma de robo cancelada", INFO, 0, 1), "BR": ("Robo", ALARMA, 1, 0),
    "BT": ("Avería en zona de robo", AVERIA, 0, 0), "BJ": ("Avería en zona de robo", AVERIA, 1, 0),
    "BU": ("Zona de robo anulada", ANULACION, 1, 0), "BV": ("Robo verificado", ALARMA, 0, 0),
    "BX": ("Prueba de robo", PRUEBA, 0, 0), "BZ": ("Detector sin supervisión", AVERIA, 0, 0),
    "CA": ("Armado automático", ARMADO, 0, 0), "CF": ("Armado forzado", ARMADO, 0, 1),
    "CG": ("Armado parcial", ARMADO, 0, 1), "CI": ("No se ha armado a su hora", AVERIA, 0, 0),
    "CL": ("Armado", ARMADO, 0, 1), "CP": ("Armado automático", ARMADO, 0, 0),
    "CQ": ("Armado a distancia", ARMADO, 0, 1), "CR": ("Alarma justo después de armar", ALARMA, 0, 0),
    "CS": ("Armado con llave", ARMADO, 0, 1), "EA": ("Alarma de salida", ALARMA, 0, 0),
    "EE": ("Error de salida", INFO, 0, 1), "ER": ("Módulo recuperado", AVERIA, 1, 0),
    "ET": ("Avería de módulo", AVERIA, 0, 0), "FA": ("Incendio", ALARMA, 0, 0),
    "FB": ("Zona de incendio anulada", ANULACION, 0, 0), "FH": ("Incendio", ALARMA, 1, 0),
    "FJ": ("Avería en zona de incendio", AVERIA, 1, 0), "FR": ("Incendio", ALARMA, 1, 0),
    "FT": ("Avería en zona de incendio", AVERIA, 0, 0), "FU": ("Zona de incendio anulada", ANULACION, 1, 0),
    "GA": ("Gas", ALARMA, 0, 0), "GR": ("Gas", ALARMA, 1, 0), "HA": ("Atraco", ALARMA, 0, 0),
    "HR": ("Atraco", ALARMA, 1, 0), "JA": ("Código erróneo varias veces", ALARMA, 0, 1),
    "JT": ("Hora cambiada", INFO, 0, 0), "KA": ("Calor", ALARMA, 0, 0), "KR": ("Calor", ALARMA, 1, 0),
    "LB": ("Entrada en programación", INFO, 0, 0), "LR": ("Línea telefónica recuperada", AVERIA, 1, 0),
    "LT": ("Fallo de línea telefónica", AVERIA, 0, 0), "LX": ("Salida de programación", INFO, 0, 0),
    "MA": ("Emergencia médica", ALARMA, 0, 0), "MR": ("Emergencia médica", ALARMA, 1, 0),
    "NA": ("Sin actividad", AVERIA, 0, 0), "NL": ("Armado parcial", ARMADO, 0, 1),
    "NR": ("Red recuperada", AVERIA, 1, 0), "NT": ("Fallo de red", AVERIA, 0, 0),
    "OA": ("Desarmado automático", DESARMADO, 0, 0), "OG": ("Desarmado de área", DESARMADO, 0, 1),
    "OP": ("Desarmado", DESARMADO, 0, 1), "OQ": ("Desarmado a distancia", DESARMADO, 0, 1),
    "OR": ("Desarmado tras alarma", DESARMADO, 0, 1), "OS": ("Desarmado con llave", DESARMADO, 0, 1),
    "PA": ("Pánico", ALARMA, 0, 0), "PR": ("Pánico", ALARMA, 1, 0), "QA": ("Emergencia", ALARMA, 0, 0),
    "QR": ("Emergencia", ALARMA, 1, 0), "RN": ("Reinicio de la central", INFO, 0, 0),
    "RP": ("Prueba periódica", PRUEBA, 0, 0), "RR": ("Central encendida", INFO, 0, 0),
    "RX": ("Prueba manual", PRUEBA, 0, 0), "TA": ("Sabotaje", ALARMA, 0, 0),
    "TB": ("Zona de sabotaje anulada", ANULACION, 0, 0), "TE": ("Fin de la prueba", PRUEBA, 1, 0),
    "TR": ("Sabotaje", ALARMA, 1, 0), "TS": ("Inicio de la prueba", PRUEBA, 0, 0),
    "TU": ("Zona de sabotaje anulada", ANULACION, 1, 0), "UA": ("Alarma sin definir", ALARMA, 0, 0),
    "UR": ("Alarma sin definir", ALARMA, 1, 0), "UT": ("Avería sin definir", AVERIA, 0, 0),
    "WA": ("Agua", ALARMA, 0, 0), "WR": ("Agua", ALARMA, 1, 0),
    "XQ": ("Interferencia de radio", AVERIA, 0, 0), "XH": ("Interferencia de radio", AVERIA, 1, 0),
    "XR": ("Batería de detector correcta", AVERIA, 1, 0), "XT": ("Batería baja de detector", AVERIA, 0, 0),
    "YC": ("Fallo de comunicación", AVERIA, 0, 0), "YK": ("Comunicación recuperada", AVERIA, 1, 0),
    "YM": ("Batería ausente", AVERIA, 0, 0), "YR": ("Batería correcta", AVERIA, 1, 0),
    "YT": ("Batería baja", AVERIA, 0, 0), "YX": ("Mantenimiento necesario", AVERIA, 0, 0),
    "ZA": ("Temperatura baja", ALARMA, 0, 0), "ZR": ("Temperatura baja", ALARMA, 1, 0),
}

_CID_DATA = re.compile(r"^(?:#?([0-9A-F]*)\|)?([136])([0-9A-F]{3}) ?([0-9A-F]{2}) ?([0-9A-F]{3})$")
_SIA_CODE = re.compile(r"^([A-Z]{2})([0-9A-F]{0,6})(?:\^([^^]*)\^?)?$")


class DataError(Exception):
    """The envelope is right but the event inside is not understood."""


def _num(value: str) -> str:
    return value.lstrip("0")


def contact_id(data: str) -> tuple[str, list[Event]]:
    """`#1234|1131 01 015` -> (account, events)."""
    match = _CID_DATA.match(data.strip())
    if not match:
        raise DataError("Contact ID mal formado")
    account, qualifier, code, area, last = match.groups()
    number = int(code) if code.isdigit() else 0
    text = CID.get(number, f"Código {code}")
    restore = qualifier == "3"
    event = Event(code=f"{qualifier}{code}", text=text, category=INFO, restore=restore, area=_num(area))
    if number in _CID_OPEN_CLOSE:
        event.category = ARMADO if qualifier in "36" else DESARMADO
        event.text = "Armado" if event.category == ARMADO else "Desarmado"
        if number not in (400, 401):
            event.text += f" {text}"
        event.restore = False
        event.user = _num(last)
        return account or "", [event]
    if number in _CID_USER:
        event.user = _num(last)
    else:
        event.zone = _num(last)
    if 100 <= number < 200:
        event.category = ALARMA
    elif 200 <= number < 400 or number in (453, 454, 455):
        event.category = AVERIA
    elif 500 <= number < 600:
        event.category = ANULACION
    elif 600 <= number < 620:
        event.category = PRUEBA
        event.restore = False
    if qualifier == "6" and event.category == ALARMA:
        # "Still active": useful in the log, but not a new alarm.
        event.category, event.text = INFO, f"Sigue activa: {text}"
    return account or "", [event]


def sia_dcs(data: str) -> tuple[str, list[Event]]:
    """`#1234|Nri1/BA015` -> (account, events). One message may carry several."""
    # Encrypted messages may leave out the account, which is already outside.
    head, _, content = data.partition("|") if data.startswith("#") else ("", "", data)
    content, _, note = content.partition("|")
    if content[:1] in ("N", "O"):
        # N = new, O = stored earlier. Two capitals in a row are already a code.
        if len(content) < 2 or not content[1].isupper() or re.match(r"^[NO][A-Z]{2}\d*", content):
            content = content[1:]
    area = user = ""
    events = []
    for part in filter(None, content.split("/")):
        if part[:2] in ("ri", "id", "ti", "pi", "da", "pt", "va", "cp", "ni"):
            if part[:2] == "ri":
                area = _num(part[2:])
            elif part[:2] == "id":
                user = _num(part[2:])
            continue
        match = _SIA_CODE.match(part)
        if not match:
            continue
        code, number, name = match.groups()
        text, category, restore, is_user = SIA.get(code, (f"Código {code}", INFO, 0, 0))
        event = Event(code=code, text=text, category=category, restore=bool(restore), area=area,
                      user=user, name=(name or note.lstrip("A").strip("^"))[:60])
        if is_user:
            event.user = _num(number) or user
        else:
            event.zone = _num(number)
        events.append(event)
    if not events:
        raise DataError("SIA sin ningún código")
    return head.lstrip("#"), events


def decode(kind: str, data: str) -> tuple[str, list[Event]]:
    if kind == "ADM-CID":
        return contact_id(data)
    if kind == "SIA-DCS":
        return sia_dcs(data)
    raise DataError(f"Tipo {kind} no admitido")
