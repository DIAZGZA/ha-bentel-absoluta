<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Bentel Absoluta alarm</h1>

<p align="center">
  Control your Bentel Absoluta alarm from Home Assistant<br>
  and see on your own floor plan which sensor is active.
</p>

<p align="center">
  <a href="BENTEL.md">🇪🇸 Español</a> · <b>🇬🇧 English</b> · <a href="BENTEL.fr.md">🇫🇷 Français</a> · <a href="BENTEL.it.md">🇮🇹 Italiano</a> · <a href="BENTEL.de.md">🇩🇪 Deutsch</a> · <a href="BENTEL.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> **Unofficial** integration, not related to Bentel. Use it as an extra: your siren, keypad and the panel's own app remain the main ones.

## ✨ Features

- Arm and disarm the whole house or each partition: away, stay or no delay.
- State of every zone, zones in alarm, and zone bypass.
- Floor plan with your sensors, keypad and sirens, plus sensors, cameras and lights from other brands, which light up when they detect. Those other devices are only shown: they do not trigger the alarm.
- Live view: instant changes for 10 minutes, when you need them.
- Panel history, an event entity and two ready-made automations.
- Optional code to disarm, and also to arm if you want.

## 🚀 Quick install

You need [HACS](https://hacs.xyz) and Home Assistant 2026.10 or later.

1. Download the integration and **restart Home Assistant**.

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)
2. Close the Bentel mobile app and add the integration with your panel's **serial number** and **PIN**.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

**Coming from the CodeEcho-dev version?** Remove it in HACS only, not in *Devices & services*, then install this one and restart. Your settings and history are kept.

## 🎛️ Dashboard card

<p align="center"><img src="panel.png" alt="Card with the alarm, floor plan, partitions and sensors" width="720"></p>

Edit a dashboard, choose **Add card** and look for **Bentel Absoluta**, or use:

```yaml
type: custom:bentel-absoluta-card
```

To set up the plan, press **Add your floor plan → Add images**, choose one image per floor, then tap each sensor and its place. The plan stays in your Home Assistant and only signed-in users can see it.

## 🎥 Recording when the alarm goes off

In **Settings → Devices & services → Bentel Absoluta → ⚙️** you can assign a camera to each zone. When that zone goes off, Home Assistant records it and can send the video to a network folder (SMB), SFTP, FTP or email. You choose the length and the local folder, `/media/bentel-absoluta` by default, which must be allowed in Home Assistant. Passwords stay in your Home Assistant.

## 🎙️ Talking to the house

A button on the card calls the panel. With the **AS100** audio station you can listen and talk.

**What you need:**

- The panel connected to a phone line, or to a SIP adapter registered as an extension of your PBX. **PJSIP** and **chan_sip** extensions both work.
- The panel's **answering function** turned on.
- The PIN of a user allowed to use the phone. The one of user number 1 does not work.

| How to call | Needs |
|---|---|
| **From this page, with SIP Core** | The [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) integration, Home Assistant over **HTTPS** and a WebRTC extension for you on the PBX (Asterisk, Issabel or FreePBX) |
| **With another SIP app** | A SIP app on your phone, registered on your PBX |
| **With the phone** | Nothing else: it calls the house number |

**Set it up** in **Settings → Devices & services → Bentel Absoluta → ⚙️ → Talk to the house** and reload the page.

**With SIP Core:** press **Talk to the house**, enter the PIN and choose **Listen** or **Talk and listen**. The PIN is not stored.

**With another app or the phone:** dial `#`, the PIN and `#`. Then `1` to listen, `2` to talk and listen at once and `*` to hang up.

- In SIP Core, put your PBX address in `pbx_server` and, if you do not use the Asterisk app, its `wss://` address in `custom_wss_url`. The certificate has to be valid. PJSIP is easier for your WebRTC extension.
- Ten wrong PINs in a row raise a tamper alarm.
- Do not let outside calls reach the panel's extension.

## 📞 Calling through Alexa

When the alarm goes off, an Echo in the house can call a contact to listen and talk, with video if it has a screen. Set it up in **Options → Call through Alexa** with Alexa Media Player or Alexa Devices, then press **Test the Alexa call**. The phrase is what you would say out loud, such as `call Ana`.

It needs the internet and Amazon, and nothing confirms that the call was made: use it as an extra, not instead of notifications. If you also run CRA Receptora, set it up in only one of them.

## 🧹 Clearing notifications and alarms

**Clear notifications** empties the list in Home Assistant; the panel keeps its own log. **Clear alarm memory**, only with the local connection, asks the panel to forget which zones went off. Disarm first. Neither arms nor disarms anything.

## 🏠 Local connection (no internet)

If the panel's **ABS-IP** module is on the same network as Home Assistant, the cloud is not needed: close the mobile app and BOSS, wait two minutes, then go to **Settings → Devices & services → Bentel Absoluta → ⋮ → Reconfigure** and enter its IP address (port **3064**). Zones are read every 5 seconds. Leave the address empty to go back to the cloud.

The mobile app and BOSS take priority, so the alarm is unavailable while they are connected. Events do not say who armed. Never open port 3064 to the internet: the connection is not encrypted.

## 💡 Good to know

- The panel accepts **one connection at a time**. While the live view is on, the mobile app cannot connect.
- Without the live view, zones are read every 10 minutes (2 at least), so a brief detection is not shown. Alarms do arrive, every 30 seconds.
- "No delay" appears as **Night** in Home Assistant's standard alarm card.
- Without a code, anyone with access to your Home Assistant can disarm the alarm. The code does not protect zone bypass.
- Tamper, low battery and mains loss are not told apart yet: only the number of warnings.
- Diagnostics leave out the PIN, code, serial and name, but **include your zone names**. Check the file before sharing it.

## 🙏 Credits

- Local connection: ITv2 protocol by [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), MIT licence.

Based on the work of **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, who worked out how to talk to the panel and created the original integration.

[GPL-3.0](../LICENSE) licence. Bentel and Absoluta are trademarks of their owners.
