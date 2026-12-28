#!/usr/bin/env python3
"""Exporta la configuracion de un panel desde la base de datos de BOSS a un JSON
legible que el add-on "BOSS ABS Install" muestra en su pestana "Configuracion".

Uso (en el PC donde este instalado BOSS):

    python boss_export.py "<ruta a dlspronet.db>" "<NombreCuenta>" boss_config.json

La base de datos suele estar en:
    C:\\Program Files\\Bentel\\BOSS\\Database\\SQLite\\dlspronet.db

Despues copia boss_config.json a la carpeta /share (o /config) de Home Assistant.

La base de datos se abre en SOLO LECTURA (no se modifica nada).

IMPORTANTE - PRIVACIDAD: el JSON resultante contiene la configuracion real del
panel, con datos sensibles (codigos/PIN, claves de cifrado, numeros de telefono,
emails, direcciones IP...). NO lo subas a ningun repositorio ni lo compartas.
Los valores sensibles se marcan con "sensitive": true para que el add-on los
enmascare en su interfaz.
"""
import sqlite3
import sys
import json
import re
import datetime

# Tipos de opcion cuyo VALOR es sensible (se marca para enmascarar en el panel).
SENSITIVE = re.compile(
    r'code|pin|password|passphrase|encryptionkey|phonenumber|telephone|email|serial'
    r'|imei|iccid|macaddress|accountcode|accountnumber|downlook|cardnumber|keylabel'
    r'|staticipaddress|dnsserver|gatewayaddress|ipaddress',
    re.I)


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    db, account, out = sys.argv[1], sys.argv[2], sys.argv[3]
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    cur = con.cursor()

    acc = cur.execute(
        "SELECT fldAAccountID,fldAccountName FROM tblAccount WHERE lower(fldAccountName)=lower(?)",
        (account,)).fetchone()
    if not acc:
        names = [r[0] for r in cur.execute("SELECT fldAccountName FROM tblAccount")]
        print(f"Cuenta '{account}' no encontrada. Disponibles: {names}", file=sys.stderr)
        sys.exit(1)
    accid = acc[0]

    dev = cur.execute(
        """SELECT ad.fldAAccountDeviceID, dv.fldADeviceID, dv.fldDeviceType, dv.fldDeviceVer,
                  dv.fldABasePhraseID
           FROM tblAccountDevice ad JOIN tblDevice dv ON dv.fldADeviceID=ad.fldADeviceID
           WHERE ad.fldAAccountID=? AND dv.fldDeviceCategoryID=1""", (accid,)).fetchone()
    if not dev:
        print("La cuenta no tiene panel (dispositivo de categoria Panel).", file=sys.stderr)
        sys.exit(1)
    accdevid, devid, dtype, dver, bpid = dev
    row = cur.execute("SELECT fldBasePhrase FROM tblBasePhrases WHERE fldABasePhraseID=?",
                      (bpid,)).fetchone()
    model = row[0] if row else dtype

    ver = cur.execute(
        """SELECT fldAAccountDeviceOptionVersionID, fldVersionNumber, fldCreatedDateUTC
           FROM tblAccountDeviceOptionVersion WHERE fldAAccountDeviceID=?
           ORDER BY fldVersionNumber DESC LIMIT 1""", (accdevid,)).fetchone()
    if not ver:
        print("El panel no tiene ninguna version de opciones guardada.", file=sys.stderr)
        sys.exit(1)
    vid, vnum, vdate = ver

    tn = {r[0]: r[1] for r in cur.execute("SELECT fldATypeID,fldTypeName FROM tblOptionType")}
    cat = {r[0]: r[1] for r in cur.execute("SELECT fldACategoryID,fldCategoryName FROM tblOptionCategory")}
    sel = {}
    for stid, idx, desc in cur.execute(
            "SELECT fldOptionSelectionTypeID,fldSelectionIndex,fldSelectionDescription "
            "FROM tblOptionSelectionTypeList"):
        sel[(stid, idx)] = desc

    q = """SELECT o.fldACategoryID,o.fldCategoryIndex,o.fldATypeID,o.fldTypeIndex,o.fldPartitionIndex,
                  o.fldOptionSelectionTypeID,
                  a.fldStringValue,a.fldIntValue,a.fldBoolValue,a.fldSelectionValue,a.fldDateTimeValue
           FROM tblAccountDeviceOption a JOIN tblOption o ON o.fldAOptionID=a.fldAOptionID
           WHERE a.fldAAccountDeviceOptionVersionID=?"""
    groups = {}
    n = 0
    for row in cur.execute(q, (vid,)):
        c, ci, ty, tyi, pi, stid, sv, iv, bv, selv, dtv = row
        tname = tn.get(ty, f"type{ty}")
        cname = cat.get(c, f"cat{c}")
        if sv not in (None, ""):
            val = sv
        elif selv is not None and stid:
            val = sel.get((stid, selv), f"#{selv}")
        elif iv is not None:
            val = iv
        elif bv is not None:
            val = bool(bv)
        elif dtv not in (None, ""):
            val = dtv
        else:
            continue
        groups.setdefault(cname, []).append({
            "type": tname, "cat_index": ci, "type_index": tyi, "partition": pi,
            "value": val, "sensitive": bool(SENSITIVE.search(tname)),
        })
        n += 1

    data = {
        "account": account, "model": model, "device_type": dtype, "device_ver": dver,
        "version_number": vnum, "version_date": vdate,
        "exported_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "option_count": n, "categories": groups,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    nsens = sum(1 for items in groups.values() for e in items if e["sensitive"])
    print(f"Cuenta: {account}   Modelo: {model}   Version: {vnum} ({vdate})")
    print(f"Exportadas {n} opciones en {len(groups)} categorias ({nsens} sensibles marcadas).")
    print(f"Escrito: {out}")
    print("Recuerda: contiene datos sensibles. Mantenlo privado; copialo a /share en Home Assistant.")


if __name__ == "__main__":
    main()
