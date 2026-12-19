<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarmanlage Bentel Absoluta</h1>

<p align="center">
  Steuere deine Bentel Absoluta aus Home Assistant<br>
  und sieh auf deinem Grundriss, welcher Sensor gerade auslöst.
</p>

<p align="center">
  <a href="BENTEL.md">🇪🇸 Español</a> · <a href="BENTEL.en.md">🇬🇧 English</a> · <a href="BENTEL.fr.md">🇫🇷 Français</a> · <a href="BENTEL.it.md">🇮🇹 Italiano</a> · <b>🇩🇪 Deutsch</b> · <a href="BENTEL.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> **Inoffizielle** Integration ohne Verbindung zu Bentel. Nutze sie als Ergänzung: Sirene, Bedienteil und die App der Zentrale bleiben das Wichtigste.

## ✨ Funktionen

- Das ganze Haus oder einzelne Bereiche scharf und unscharf schalten: vollständig, teilweise oder ohne Verzögerung.
- Zustand jeder Zone, Zonen im Alarm und Sperren von Zonen.
- Grundriss mit Sensoren, Bedienteilen und Sirenen sowie Sensoren, Kameras und Lampen anderer Marken, die beim Auslösen aufleuchten. Diese anderen Geräte werden nur angezeigt: Sie lösen keinen Alarm aus.
- Live-Ansicht: sofortige Änderungen für 10 Minuten, wenn du sie brauchst.
- Ereignisspeicher der Zentrale, eine Ereignis-Entität und zwei fertige Automationen.
- Optionaler Code zum Unscharfschalten und, wenn du willst, auch zum Scharfschalten.

## 🚀 Schnellinstallation

Du brauchst [HACS](https://hacs.xyz) und Home Assistant 2026.10 oder neuer.

1. Lade die Integration herunter und **starte Home Assistant neu**.

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)
2. Schließe die Bentel-App auf dem Handy und füge die Integration mit **Seriennummer** und **PIN** deiner Zentrale hinzu.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

**Du kommst von der Version von CodeEcho-dev?** Entferne sie nur in HACS, nicht unter *Geräte & Dienste*, installiere dann diese und starte neu. Einstellungen und Verlauf bleiben erhalten.

## 🎛️ Dashboard-Karte

<p align="center"><img src="panel.png" alt="Card with the alarm, floor plan, partitions and sensors" width="720"></p>

Bearbeite ein Dashboard, wähle **Karte hinzufügen** und suche **Bentel Absoluta**, oder nimm:

```yaml
type: custom:bentel-absoluta-card
```

Für den Grundriss drücke **Add your floor plan → Add images**, wähle ein Bild pro Stockwerk und tippe dann jeden Sensor und seinen Platz an. Der Grundriss bleibt in deinem Home Assistant, und nur angemeldete Benutzer sehen ihn.

## 🎥 Aufzeichnen bei Alarm

Unter **Einstellungen → Geräte & Dienste → Bentel Absoluta → ⚙️** kannst du jeder Zone eine Kamera zuweisen. Löst diese Zone aus, zeichnet Home Assistant sie auf und kann das Video an einen Netzwerkordner (SMB), SFTP, FTP oder per E-Mail senden. Du wählst die Dauer und den lokalen Ordner, standardmäßig `/media/bentel-absoluta`; er muss in Home Assistant freigegeben sein. Passwörter bleiben in deinem Home Assistant.

## 🎙️ Mit dem Haus sprechen

Eine Schaltfläche auf der Karte ruft die Zentrale an. Mit der Audiostation **AS100** kannst du zuhören und sprechen.

**Was du brauchst:**

- Die Zentrale hängt an einer Telefonleitung oder an einem SIP-Adapter, der als Nebenstelle deiner Telefonanlage angemeldet ist. **PJSIP**- und **chan_sip**-Nebenstellen gehen beide.
- Der **Anrufbeantworter** der Zentrale ist eingeschaltet.
- Die PIN eines Benutzers, der das Telefon nutzen darf. Die von Benutzer Nummer 1 geht nicht.

| Anrufart | Braucht |
|---|---|
| **Von dieser Seite, mit SIP Core** | Die Integration [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), Home Assistant über **HTTPS** und eine WebRTC-Nebenstelle für dich in der Telefonanlage (Asterisk, Issabel oder FreePBX) |
| **Mit einer anderen SIP-App** | Eine SIP-App auf dem Handy, angemeldet an deiner Telefonanlage |
| **Mit dem Telefon** | Sonst nichts: ruft die Nummer des Hauses an |

**Einrichten** unter **Einstellungen → Geräte & Dienste → Bentel Absoluta → ⚙️ → Talk to the house**, dann die Seite neu laden.

**Mit SIP Core:** tippe auf **Talk to the house**, gib die PIN ein und wähle **Listen** (zuhören) oder **Talk and listen** (sprechen und zuhören). Die PIN wird nicht gespeichert.

**Mit einer anderen App oder dem Telefon:** wähle `#`, die PIN und `#`. Danach `1` zum Zuhören, `2` zum gleichzeitigen Sprechen und Zuhören und `*` zum Auflegen.

- Trage in SIP Core die Adresse deiner Telefonanlage in `pbx_server` ein und, ohne die App Asterisk, ihre `wss://`-Adresse in `custom_wss_url`. Das Zertifikat muss gültig sein. Für deine WebRTC-Nebenstelle ist PJSIP einfacher.
- Zehn falsche PINs hintereinander lösen einen Sabotagealarm aus.
- Lass keine Anrufe von außen zur Nebenstelle der Zentrale durch.

## 📞 Anruf über Alexa

Bei Alarm kann ein Echo im Haus einen Kontakt anrufen, der mithört und spricht, mit Video, wenn er einen Bildschirm hat. Richte es unter **Optionen → Call through Alexa** mit Alexa Media Player oder Alexa Devices ein und drücke dann **Test the Alexa call**. Der Satz ist das, was du laut in der Sprache deines Echo sagen würdest, etwa `ruf Ana an`.

Dafür sind Internet und Amazon nötig, und nichts bestätigt, dass der Anruf zustande kam: Nutze es zusätzlich, nicht anstelle der Meldungen. Verwendest du auch CRA Receptora, richte es nur in einer von beiden ein.

## 🧹 Meldungen und Alarme löschen

**Clear notifications** leert die Liste in Home Assistant; die Zentrale behält ihren eigenen Speicher. **Clear alarm memory**, nur bei lokaler Verbindung, lässt die Zentrale die ausgelösten Zonen vergessen. Schalte vorher unscharf. Keines von beiden schaltet etwas scharf oder unscharf.

## 🏠 Lokale Verbindung (ohne Internet)

Ist das Modul **ABS-IP** der Zentrale im selben Netzwerk wie Home Assistant, brauchst du die Cloud nicht: Schließe die App und BOSS, warte zwei Minuten, öffne **Einstellungen → Geräte & Dienste → Bentel Absoluta → ⋮ → Neu konfigurieren** und gib die IP-Adresse ein (Port **3064**). Die Zonen werden alle 5 Sekunden gelesen. Lass die Adresse leer, um zur Cloud zurückzukehren.

App und BOSS haben Vorrang; solange sie verbunden sind, ist der Alarm nicht verfügbar. Die Ereignisse sagen nicht, wer scharf geschaltet hat. Öffne Port 3064 niemals zum Internet: Die Verbindung ist nicht verschlüsselt.

## 💡 Gut zu wissen

- Die Zentrale akzeptiert **nur eine Verbindung gleichzeitig**. Während der Live-Ansicht kann sich die App nicht verbinden.
- Ohne Live-Ansicht werden die Zonen alle 10 Minuten gelesen (mindestens 2), eine kurze Auslösung ist also nicht zu sehen. Alarme kommen dagegen an, alle 30 Sekunden.
- „Ohne Verzögerung“ erscheint in der Standard-Alarmkarte von Home Assistant als **Nacht**.
- Ohne Code kann jeder mit Zugang zu deinem Home Assistant den Alarm unscharf schalten. Der Code schützt nicht das Sperren von Zonen.
- Sabotage, schwache Batterie und Stromausfall werden noch nicht unterschieden: Es gibt nur die Anzahl der Warnungen.
- Die Diagnose lässt PIN, Code, Seriennummer und Namen weg, **enthält aber die Namen deiner Zonen**. Prüfe die Datei, bevor du sie teilst.

## 🙏 Danksagung

- Lokale Verbindung: ITv2-Protokoll von [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), MIT-Lizenz.

Basiert auf der Arbeit von **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, der die Kommunikation mit der Zentrale entschlüsselt und die ursprüngliche Integration erstellt hat.

Lizenz [GPL-3.0](../LICENSE). Bentel und Absoluta sind Marken ihrer jeweiligen Inhaber.
