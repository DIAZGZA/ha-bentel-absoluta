<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 Handbuch zu CRA Receptora

<a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.md">🇪🇸 Español</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.en.md">🇬🇧 English</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.fr.md">🇫🇷 Français</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.it.md">🇮🇹 Italiano</a> · <b>🇩🇪 Deutsch</b> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.pt.md">🇵🇹 Português</a>

Deine eigene Alarmempfangsstelle in Home Assistant. Die Oberfläche ist auf Spanisch; dieses Handbuch nennt daher die spanischen Namen der Knöpfe mit ihrer Bedeutung.

| Ich möchte… | Abschnitt |
|---|---|
| Sie in fünf Minuten ausprobieren | 🚀 Erste Schritte |
| Eine Alarmanlage nutzen, die schon in Home Assistant ist | 🏠 Alarm aus Home Assistant |
| Eine Zentrale über das Netzwerk verbinden | 🌐 Zentrale über das Netzwerk |
| Eine Zentrale über ihre Telefonleitung verbinden | ☎️ Telefonleitung |
| Das Haus sehen oder mit ihm sprechen | 📷 Kameras und 🎙️ Sprache |
| Bei Alarm Licht oder anderes einschalten | 📱 Meldungen und Automationen |

> [!IMPORTANT]
> Dies ist keine zertifizierte Notrufleitstelle. Nutze sie als Ergänzung: Sie ersetzt keinen Sicherheitsdienst und ruft nicht die Polizei.

## 🚀 Erste Schritte

1. Starte die App und öffne **CRA** in der Seitenleiste. Nur Administratoren von Home Assistant sehen sie.
2. Drücke unter **Abonados** (Teilnehmer) auf **Añadir abonado** (Teilnehmer hinzufügen). Ein Teilnehmer ist eine Zentrale.
3. Wähle, wie das Signal ankommt, und speichere.
4. Drücke **Simulacro** (Übung), um das Verhalten zu sehen.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Liste der Vorfälle mit erfundenen Daten" width="760">

## 🏠 Alarm aus Home Assistant

1. Wähle unter **Cómo llega la señal** (wie das Signal ankommt) **Por Home Assistant**.
2. Kreuze die Alarme in der Liste an.
3. Bei einer Bentel Absoluta mit der Integration `ha-bentel-absoluta` kreuze auch dieses Feld an. So kommen auch Zone und Benutzer an.

Die Teilnehmernummer denkst du dir selbst aus.

## 🌐 Zentrale über das Netzwerk

Für Zentralen, die SIA oder Contact ID über das Internet senden. Programmiere in der Zentrale:

| Angabe | Wert |
|---|---|
| Protokoll | SIA DC-09 (auch SIA-IP oder SIA über IP) |
| Format | SIA-DCS oder ADM-CID |
| Adresse | Die IP von Home Assistant |
| Port | 9500, TCP oder UDP |
| Teilnehmernummer | Dieselbe wie hier |
| AES-Schlüssel | Derselbe wie hier |
| Routineruf | Kürzer als die Überwachungszeit des Teilnehmers |

Für AES-128 hat der Schlüssel je nach Zentrale 32 Hexadezimalziffern oder 16 Zeichen. Beides wird erkannt.

> [!WARNING]
> Steht die Zentrale in einem anderen Haus, verwende immer Verschlüsselung und öffne am Router von Home Assistant nur Port 9500. Ohne Schlüssel könnte jeder, der die Teilnehmernummer kennt, falsche Signale senden.

Nginx Proxy Manager ist dafür nicht nötig.

### 🔎 Wenn nichts ankommt

Sieh im Reiter **Comunicaciones** unter **Señales rechazadas** (abgelehnte Signale) nach:

| Grund | Was tun |
|---|---|
| Nummer nicht angelegt | Drücke **Dar de alta** (anlegen) |
| Der Schlüssel stimmt nicht | Gib ihn auf beiden Seiten neu ein |
| Die Uhrzeit stimmt nicht | Stelle die Uhr der Zentrale. SIA DC-09 verwendet UTC |
| Kommt unverschlüsselt an | Schalte die Verschlüsselung in der Zentrale ein oder entferne den Schlüssel des Teilnehmers |

Steht auch dort nichts, erreicht das Signal Home Assistant nicht: Prüfe IP, Port und Router.

## 🖥️ Einen Alarm bearbeiten

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Bearbeitung eines Alarms mit erfundenen Daten" width="760">

- **Monitor:** die Liste der Vorfälle. Zuerst die unbearbeiteten, dann nach Priorität (1 Alarm, 2 keine Verbindung, 3 Störung) und bei gleicher Priorität der älteste.
- **Atender** (bearbeiten) öffnet die Seite mit Maßnahmenplan, Kontakten der Reihe nach, Fotos, Signalen, früheren Alarmen und Protokoll.
- **Bitácora** (Protokoll): wer wann was getan hat. Es lässt sich nicht ändern.
- **Cerrar incidencia** (Vorfall schließen) fragt nach Ergebnis und Bericht. Alles bleibt unter **Histórico** (Verlauf).

Maßnahmenplan und Kontakte stehen im Formular des Teilnehmers, je einer pro Zeile.

## 📷 Kameras

Jede Kamera, die schon in Home Assistant läuft, ist geeignet.

1. Öffne im Formular des Teilnehmers **Cámaras y voz** (Kameras und Sprache) und kreuze sie an.
2. Wenn du möchtest, gib die Zonen an, die jede sieht. Diese Kamera kommt zuerst und erscheint in der Handymeldung.

Jeder Alarm speichert fünf Fotos pro Kamera in etwa 20 Sekunden, bei bis zu sechs Kameras. Ist eine Kamera fünf Minuten offline, wird eine Störung angelegt. Video wird nicht aufgezeichnet.

Fotos sind nicht in den Backups, damit diese nicht zu groß werden. Sie werden mit ihrem Vorfall nach den Tagen gelöscht, die unter **Ajustes** (Einstellungen) stehen.

## 🎙️ Sprache: mit dem Haus sprechen

**Hablar con la casa** (mit dem Haus sprechen) ruft die Nummer aus dem Formular an:

- **SIP, aus Home Assistant:** braucht die Integration [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), verbunden mit deiner Telefonanlage: der App [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) oder einer anderen wie Issabel oder FreePBX. Die Nebenstellen können PJSIP oder chan_sip sein. Der Anruf läuft, ohne die CRA zu verlassen. Ist SIP Core auf der Seite nicht geladen, öffnet sich das Dashboard aus den **Ajustes** der CRA.
- **SIP, mit einer anderen App:** öffnet die SIP-App des Handys.
- **Telefonanruf:** für Zentralen mit Festnetz oder GSM.

Hat das Haus eine Bentel Absoluta mit der Audiostation AS100, nimmt die Zentrale ab und verlangt eine PIN. Gib sie im Anruffenster ein und drücke **Escuchar** (zuhören) oder **Hablar y escuchar** (sprechen und zuhören). Die PIN wird nicht gespeichert, und die von Benutzer Nummer 1 geht am Telefon nicht. Von einem anderen Telefon: `#`, die PIN, `#`, dann `1` zum Zuhören oder `2` zum Sprechen und Zuhören. Bei anderen Zentralen nimm das **Teclado** (Tastenfeld) im Fenster.

### Alexa bei Alarm anrufen lassen

Ein Echo im Haus ruft einen Kontakt an, der mithören und sprechen kann. Dafür ist die Integration [Alexa Media Player](https://github.com/alandtse/alexa_media_player) im selben Home Assistant wie die CRA nötig.

1. Bearbeite den Teilnehmer und öffne **Cámaras y voz**.
2. Wähle unter **Llamar por Alexa al saltar la alarma** einen Echo **in diesem Haus** und gib den Satz ein.
3. Speichere und drücke im Formular **Probar Alexa** (Alexa testen).

**Der Satz** ist das, was du laut sagen würdest, ohne „Alexa“ und in der Sprache deines Echo:

| Du möchtest | Versuche |
|---|---|
| Sprachanruf (auf Spanisch mit Alexa Media Player getestet) | `ruf Ana an` |
| Videoanruf, mit einem Echo mit Bildschirm | `starte einen Videoanruf mit Ana` |
| Dass der Kontakt ohne Abheben hineinhören kann | `starte Drop In bei Ana`, wenn ihr es euch in der Alexa-App erlaubt habt |

**Vorher:** Der Kontakt muss in deiner Alexa-App unter **Kommunizieren** stehen und Anrufe aktiviert haben. Es klingelt in seiner Alexa-App. Sag den Satz erst laut zum Echo: Ruft er so nicht an, dann auch nicht von hier.

- Es hängt vom Internet und von Amazon ab, und **es lässt sich nicht feststellen, ob der Anruf zustande kam**. Nutze es zusätzlich, nicht anstelle der Handymeldungen.
- Der Echo macht beim Anrufen Geräusche: Wer im Haus ist, hört es.
- Amazon kann es jederzeit unterbinden.
- Bei Übungen und Störungen ruft er nicht an. Es wird im Protokoll vermerkt.
- Hast du es auch in der Integration Bentel Absoluta, richte es **nur in einer von beiden** ein. Sonst rufen beide an.

## ☎️ Telefonleitung (Contact ID)

Die Zentrale glaubt, eine Leitstelle anzurufen. Ein SIP-Adapter macht aus ihrer Leitung einen Anruf an Asterisk, und Asterisk gibt ihn an diese App weiter. Die Zentrale erhält den Quittungston erst, wenn das Signal gespeichert ist.

```
Zentrale ─ Telefonleitung ─ SIP-Adapter (FXS) ─ Netzwerk ─ Asterisk ─ CRA Receptora
```

### Schritt 1. CRA Receptora

Trage unter **Konfiguration → Netzwerk** als Port der Telefonleitung `4573` ein und speichere. Öffne diesen Port nicht am Router.

### Schritt 2. Der Adapter in Asterisk

Ergänze `pjsip_custom.conf`, mit deinem eigenen Passwort:

```ini
[200]
type=endpoint
context=cra
disallow=all
allow=alaw
dtmf_mode=rfc4733
direct_media=no
rtp_symmetric=yes
force_rport=yes
auth=200
aors=200
[200]
type=auth
auth_type=userpass
username=200
password=BITTE_AENDERN
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Schritt 3. Die Nummer 900

Drücke im Reiter **Comunicaciones** der CRA auf **Copiar** (kopieren) und füge den Text am Ende von `extensions.conf` ein. Starte Asterisk neu.

Gab es einen Alarm und hält die Zentrale den Anruf offen, lässt dieser Text die Nebenstelle 100 klingeln, damit du sprechen kannst. Ersetze `100` durch deine.

### Schritt 4. Der Adapter

Benutzer `200`, Codec `PCMA` (G.711 A) und DTMF-Töne über **RFC 2833**. Nimm nicht „In-audio“: In den Tests gingen Ziffern verloren.

### Schritt 5. Die Zentrale

Telefonnummer `900`, Protokoll Contact ID und ein vierstelliger Kundencode. Er ist die Teilnehmernummer.

### Schritt 6. Der Teilnehmer

Kreuze **Aceptar también Contact ID por la línea telefónica** an (Contact ID auch über die Telefonleitung annehmen).

### 🔎 Prüfen

Löse an der Zentrale einen Test aus und sieh unter **Comunicaciones → Línea telefónica** nach:

| Ergebnis | Was prüfen |
|---|---|
| Die Zentrale hat keine Töne gesendet | Sie hört die Begrüßung nicht oder nutzt ein anderes Protokoll |
| Töne kommen an, aber fehlerhaft | RFC 2833 und den Codec des Adapters |
| Teilnehmer nicht angelegt | Den Code der Zentrale, und ob das Feld angekreuzt ist |

Kommt derselbe Alarm innerhalb von zwei Minuten auch über Home Assistant oder das Netzwerk, wird er ohne erneute Meldung vermerkt.

> [!CAUTION]
> Öffne die Ports von Asterisk nicht am Router. Von außen verbindest du dich über ein VPN.

Adapter, Router und Home Assistant sollten an einer USV hängen.

## 📡 Überwachung

Sendet ein Teilnehmer länger als die eingestellten Minuten nichts, entsteht ein Vorfall **Sin comunicación** (keine Verbindung). Er schließt sich von selbst, wenn die Verbindung zurück ist. Nach einem Neustart gibt es zwei Minuten Spielraum.

## 📱 Meldungen und Automationen

Unter **Ajustes** wählst du die Handys, die Alarme und Verbindungsverluste erhalten. Mit Kameras enthält der Alarm das Bild des Moments. Störungen werden nicht aufs Handy gemeldet.

Außerdem werden zwei Ereignisse ausgelöst. Dieses Beispiel schaltet bei jedem neuen Alarm ein Licht ein:

```yaml
triggers:
  - trigger: event
    event_type: cra_receptora_incidencia
    event_data:
      tipo: alarma
      nueva: true
actions:
  - action: light.turn_on
    target:
      entity_id: light.pasillo
```

<details>
<summary><b>Daten der Ereignisse</b></summary>

- `cra_receptora_evento`: jedes Signal. Daten: `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` und `prueba`.
- `cra_receptora_incidencia`: jede Änderung eines Vorfalls. Daten: `numero`, `nombre`, `tipo` (`alarma`, `averia` oder `conexion`), `estado`, `texto`, `nueva` und `prueba`.

</details>

## 🧪 Fibro (experimentell)

Fibro ist ein geschlossenes Protokoll. Das funktioniert mit einer unverschlüsselten Bentel ABS-IP:

| Nachricht der Zentrale | Stand |
|---|---|
| Begrüßung und Überwachung | ✅ Werden richtig beantwortet |
| Contact-ID-Ereignisse | ✅ Verstanden, gespeichert und gemeldet |
| Bestätigung der Ereignisse | 🔎 Teilweise: Die Zentrale weiß, dass das Paket ankam, wiederholt das Ereignis aber und kann einen Empfängerfehler melden |
| Verschlüsselte Nachrichten | ❌ Nicht verstanden |

Mit einer echten Zentrale hat **keine der 50 getesteten Antworten das Ereignis bestätigt**. Die Zentrale wiederholt daher jedes Ereignis und lässt die anderen warten: Sie können **mehrere Minuten verspätet** ankommen. Zum Ansehen der Ereignisse reicht das, nicht zum Überwachen eines Hauses.

1. Richte in der Zentrale den Empfänger auf die IP von Home Assistant, Port **3061 UDP**, Protokoll Contact ID über Fibro, **ohne Verschlüsselung** und mit Überwachung.
2. Kreuze in der Zentrale bei den gewünschten Ereignissen **Empfänger** an.
3. Nur für Tests: Schalte in der Zentrale das **Löschen der Empfängerereignisse** beim Unscharfschalten aus. Es entfernt Ereignisse, die auf Bestätigung warten.
4. Lege den Teilnehmer hier mit **derselben Nummer** wie in der Zentrale und ohne Schlüssel an.

### Der Zentrale antworten

Drücke unter **Comunicaciones** auf **Empezar a escuchar** (Empfang starten) und kreuze **Contestar a la central** (der Zentrale antworten) an. Bei jedem Ereignis probiert der Empfänger mehrere Antworten, bis er die richtige findet. Dann erscheint `evento confirmado con «…»` im Protokoll und in den Mitschnitten.

Findest du sie, öffne auf GitHub ein Issue mit dieser Zeile: Das hilft allen.

Die Datei aus **Descargar capturas** (Mitschnitte herunterladen) enthält keine IP-Adressen, aber eventuell die Teilnehmernummer und eine Kennung der Zentrale. Veröffentliche sie nicht ungeprüft.

> [!CAUTION]
> Solange die richtige Bestätigung fehlt, kann die Zentrale einen Empfängerfehler melden und sich **nicht scharf schalten lassen**. Nutze Fibro nicht als einzigen Meldeweg und nicht mit einer Zentrale, die gerade etwas schützt.

## 🔒 Gespeicherte Daten

Alles bleibt in Home Assistant und landet in dessen Backups, auch Schlüssel, Adressen und Telefonnummern der Kontakte. Bewahre diese Backups sicher auf.

### Daten in einen anderen Empfänger übertragen

Für einen Gerätewechsel oder den Umzug von der App aus dem alten Repository HA-CRA-Alarmas zu der aus ha-bentel-absoluta. Beide brauchen Version 0.5.0 oder neuer. Nimm den Browser eines Computers: Die Handy-App lädt die Datei eventuell nicht herunter.

1. Öffne im alten Empfänger **Ajustes → Exportar** (exportieren), vergib ein Passwort und lade die Datei herunter.
2. **Stoppe den alten.** Beide nutzen dieselben Ports und können nicht gleichzeitig laufen.
3. Starte den neuen, öffne **Ajustes → Importar** (importieren), wähle die Datei und gib das Passwort ein.
4. Lies die Zusammenfassung und bestätige.
5. Mach eine Übung und prüfe, ob Signale ankommen. Danach kannst du den alten deinstallieren und die Datei löschen.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Exportieren und Importieren im Reiter Ajustes" width="760">

- Gibt es schon einen Teilnehmer mit derselben Nummer, **wird er durch den aus der Datei ersetzt**. Die übrigen bleiben unverändert.
- Die Einstellungen werden durch die aus der Datei ersetzt, außer dem Fibro-Empfang, der ausgeschaltet bleibt.
- Fotos werden nicht übertragen.
- Exportierst du **ohne Passwort**, fehlen die Schlüssel in der Datei und du musst sie neu eingeben. Bis dahin nehmen diese Teilnehmer unverschlüsselte Signale an.

> [!CAUTION]
> Die Datei enthält Adressen und Telefonnummern. Lösche sie, wenn du fertig bist.

## 💬 Hilfe

Wenn etwas nicht klappt, öffne ein Issue auf [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) mit dem Inhalt des Reiters **Protokoll**. Entferne vorher Schlüssel, Telefonnummern, Adressen und Teilnehmernummern.

Gemacht für [Home Assistant](https://www.home-assistant.io). Inoffizielles Projekt: Name und Logo von Home Assistant sind Marken der Open Home Foundation.
