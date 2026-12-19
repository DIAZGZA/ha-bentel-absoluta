<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarms for Home Assistant</h1>

<p align="center">
  Two projects in one repository:<br>
  <b>control your Bentel Absoluta alarm</b> and <b>run your own alarm receiving centre</b>.
</p>

<p align="center">
  <a href="README.md">🇪🇸 Español</a> · <b>🇬🇧 English</b> · <a href="README.fr.md">🇫🇷 Français</a> · <a href="README.it.md">🇮🇹 Italiano</a> · <a href="README.de.md">🇩🇪 Deutsch</a> · <a href="README.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> **Unofficial** projects, not related to Bentel. Use them as an extra: your siren, keypad and the panel's own app remain the main ones. CRA Receptora is **not a certified receiving centre** and does not call the police.

## 🧭 Which one do I need?

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora |
|---|---|---|
| **What it is for** | Arm, disarm and watch your Bentel alarm | Receive and handle the signals of one or more alarms |
| **Which alarms** | Bentel Absoluta only | Any alarm already in Home Assistant, or sending SIA DC-09 or Contact ID |
| **What it is** | Integration, installed with HACS | App (formerly "add-on") |
| **You need** | HACS and Home Assistant 2026.10 or later | Home Assistant OS |
| **Folder** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) |
| **Manual** | [Open](docs/BENTEL.en.md) | [Open](cra_receptora/DOCS.en.md) |
| **Install** | [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Install CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

They are independent: you can install just one.

## 🛡️ Bentel Absoluta

1. Press the HACS button above, download the integration and **restart Home Assistant**.
2. Close the Bentel mobile app and add the integration with your panel's **serial number** and **PIN**.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

The floor plan, the local connection and the dashboard card are covered in the [manual](docs/BENTEL.en.md).

## 🚨 CRA Receptora

A prioritised alarm queue with an action plan, contacts, cameras, voice and supervision. It never arms or disarms a panel.

1. Press the install button above, accept the repository and press **Install**.
2. Press **Start** and turn on **Show in sidebar**.
3. Open **CRA**, add your first subscriber and run a drill (**Simulacro**).

**Already installed from HA-CRA-Alarmas?** It keeps working, but new versions will be published here. Home Assistant treats them as two different apps: move your data with **Ajustes → Exportar / Importar** (version 0.5.0 or later in both). They use the same ports, so stop the old one before starting the new one.

SIA DC-09 and phone-line reception have only been tested with a simulated panel and a real Asterisk. Fibro is experimental: events are read but cannot be acknowledged to the panel.

## 🔗 Using both

With a Bentel Absoluta, install both: the integration reads the panel, and CRA Receptora gets the alarm, the zone and the user from it.

## 🙏 Credits and licences

- **Bentel Absoluta:** [GPL-3.0](LICENSE). Based on the work of [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta). Local connection: ITv2 protocol by [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT).
- **CRA Receptora:** [MIT](cra_receptora/LICENSE).

Bentel, Absoluta, DSC and Home Assistant are trademarks of their owners.
