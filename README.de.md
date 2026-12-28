<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarmanlagen für Home Assistant</h1>

<p align="center">
  Zwei Projekte in einem Repository:<br>
  <b>steuere deine Bentel Absoluta</b> und <b>betreibe deine eigene Alarmempfangsstelle</b>.
</p>

<p align="center">
  <a href="README.md">🇪🇸 Español</a> · <a href="README.en.md">🇬🇧 English</a> · <a href="README.fr.md">🇫🇷 Français</a> · <a href="README.it.md">🇮🇹 Italiano</a> · <b>🇩🇪 Deutsch</b> · <a href="README.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> **Inoffizielle** Projekte ohne Verbindung zu Bentel. Nutze sie als Ergänzung: Sirene, Bedienteil und die App der Zentrale bleiben das Wichtigste. CRA Receptora ist **keine zertifizierte Notrufleitstelle** und ruft nicht die Polizei.

## 🧭 Welches brauche ich?

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora |
|---|---|---|
| **Wofür** | Deine Bentel-Anlage scharf und unscharf schalten und beobachten | Meldungen einer oder mehrerer Alarmanlagen empfangen und bearbeiten |
| **Welche Anlagen** | Nur Bentel Absoluta | Alle, die schon in Home Assistant sind oder SIA DC-09 oder Contact ID senden |
| **Was es ist** | Integration, Installation über HACS | App (früher „Add-on“) |
| **Du brauchst** | HACS und Home Assistant 2026.10 oder neuer | Home Assistant OS |
| **Ordner** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) |
| **Manual** | [Öffnen](docs/BENTEL.de.md) | [Öffnen](cra_receptora/DOCS.de.md) |
| **Installieren** | [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Install CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

Sie sind unabhängig: Du kannst auch nur eines installieren.

## 🛡️ Bentel Absoluta

1. Drücke oben auf den HACS-Knopf, lade die Integration herunter und **starte Home Assistant neu**.
2. Schließe die Bentel-App auf dem Handy und füge die Integration mit **Seriennummer** und **PIN** deiner Zentrale hinzu.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

Grundriss, lokale Verbindung und Dashboard-Karte beschreibt das [Handbuch](docs/BENTEL.de.md).

## 🚨 CRA Receptora

Eine nach Priorität geordnete Alarmliste mit Maßnahmenplan, Kontakten, Kameras, Sprache und Überwachung. Sie schaltet nie eine Zentrale scharf oder unscharf.

1. Drücke oben auf den Installationsknopf, bestätige das Repository und drücke **Installieren**.
2. Drücke **Starten** und aktiviere **In der Seitenleiste anzeigen**.
3. Öffne **CRA**, füge den ersten Teilnehmer hinzu und starte eine Übung (**Simulacro**). Die Oberfläche ist auf Spanisch.

**Schon aus HA-CRA-Alarmas installiert?** Sie läuft weiter, neue Versionen erscheinen aber hier. Home Assistant behandelt sie als zwei verschiedene Apps: Übertrage deine Daten mit **Ajustes → Exportar / Importar** (beide ab Version 0.5.0). Beide nutzen dieselben Ports: Stoppe die alte, bevor du die neue startest.

Der Empfang über SIA DC-09 und Telefonleitung wurde nur mit einer simulierten Zentrale und einem echten Asterisk getestet. Fibro ist experimentell: Ereignisse werden gelesen, können der Zentrale aber nicht bestätigt werden.

## 🔗 Beide zusammen

Mit einer Bentel Absoluta installierst du beide: Die Integration liest die Zentrale, und CRA Receptora erhält von ihr Alarm, Zone und Benutzer. Mit **BOSS ABS Install** kann CRA die Zentrale zusätzlich **steuern, indem sie deren einzige ITv2-Sitzung teilt** (Bridge): denselben Token in beiden setzen und `absoluta_bridge` in CRA aktivieren.

### 🧩 Wie sich die Integration verbindet (du wählst bei der Installation)

Die Zentrale erlaubt **nur eine ITv2-Sitzung gleichzeitig**, daher wählst du beim Hinzufügen der Integration, wie sie die Zentrale liest. Später ohne Datenverlust änderbar:

| Modus | Fragt nach | Die ITv2-Sitzung? | Gleichzeitig mit dem Add-on? |
|---|---|---|---|
| **Cloud** | Seriennummer + PIN | Niemand belegt sie | ✅ Ja |
| **Heimnetz** | IP der Zentrale + PIN | Die Integration | ❌ BOSS nach Bedarf |
| **Bridge (BOSS)** | Der Token des Add-ons (**wird selbst gefunden**) | Das Add-on, geteilt | ✅ Ja |

Im **Bridge**-Modus laufen das Add-on, die Integration und CRA **gleichzeitig**: Das Add-on hält die Sitzung, die Integration liest sie. Die Kamera der Zone wird bei Alarm weiterhin aufgezeichnet; das detaillierte Ereignisprotokoll übernimmt CRA über Fibro.

### 🧭 Ein einziges „Bentel"-Panel

Die Integration fügt **einen einzigen Eintrag „Bentel"** in der Seitenleiste hinzu, mit drei Reitern: **Bentel Absoluta** (der Haupt­reiter, Alarm und Grundriss), **CRA** und **ABS** (die eingebetteten Add-ons). Die Leiste wird nicht mit drei Symbolen überladen: beim Update werden die Einträge von CRA und ABS automatisch unter „Bentel" zusammengeführt und **ohne Datenverlust** (pro Add-on umkehrbar).

### 💾 Sicherungen

- **Integration:** eine Schaltfläche im „Bentel"-Panel zum **Herunterladen und Wiederherstellen** von Grundriss und Einstellungen (Kameras, Ziele, Sprache/Alexa).
- **BOSS ABS Install:** eine Schaltfläche **Sicherung** (Reiter Konfiguration), die den Schnappschuss der Errichter-Konfiguration herunterlädt.
- **CRA Receptora:** Export/Import von Teilnehmern und Verlauf, mit optionalem Passwort.

Alle enthalten sensible Daten (Codes, Passwörter): sicher aufbewahren.

## 🙏 Danksagung und Lizenzen

- **Bentel Absoluta:** [GPL-3.0](LICENSE). Basiert auf der Arbeit von [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta). Lokale Verbindung: ITv2-Protokoll von [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT).
- **CRA Receptora:** [MIT](cra_receptora/LICENSE).

Bentel, Absoluta, DSC und Home Assistant sind Marken ihrer jeweiligen Inhaber.
