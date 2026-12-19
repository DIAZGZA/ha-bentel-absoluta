<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 CRA Receptora manual

<a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.md">🇪🇸 Español</a> · <b>🇬🇧 English</b> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.fr.md">🇫🇷 Français</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.it.md">🇮🇹 Italiano</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.de.md">🇩🇪 Deutsch</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.pt.md">🇵🇹 Português</a>

Your own alarm receiving centre, inside Home Assistant. Its pages are in Spanish, so this manual gives the Spanish button names with their meaning.

| I want to… | Section |
|---|---|
| Try it in five minutes | 🚀 Getting started |
| Use an alarm I already have in Home Assistant | 🏠 Home Assistant alarm |
| Connect a panel over the network | 🌐 Panel over the network |
| Connect a panel over its phone line | ☎️ Phone line |
| See the house or talk to it | 📷 Cameras and 🎙️ Voice |
| Turn on lights or something else with an alarm | 📱 Notifications and automations |

> [!IMPORTANT]
> This is not a certified receiving centre. Use it as an extra: it does not replace a contracted security service and does not call the police.

## 🚀 Getting started

1. Start the app and open **CRA** in the sidebar. Only Home Assistant administrators see it.
2. Under **Abonados** (subscribers), press **Añadir abonado** (add subscriber). A subscriber is a panel.
3. Choose how the signal arrives and save.
4. Press **Simulacro** (drill) to see how it behaves.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Incident queue, with invented data" width="760">

## 🏠 Home Assistant alarm

1. Under **Cómo llega la señal** (how the signal arrives), choose **Por Home Assistant**.
2. Tick its alarms in the list.
3. If it is a Bentel Absoluta with the `ha-bentel-absoluta` integration, tick that box too. It adds the zone and the user.

You make up the subscriber number.

## 🌐 Panel over the network

For panels that send SIA or Contact ID over the Internet. Program the panel with:

| Setting | Value |
|---|---|
| Protocol | SIA DC-09 (also shown as SIA-IP or SIA over IP) |
| Format | SIA-DCS or ADM-CID |
| Address | The IP of Home Assistant |
| Port | 9500, TCP or UDP |
| Subscriber number | The same one you enter here |
| AES key | The same one you enter here |
| Periodic test | Shorter than the subscriber's supervision time |

For AES-128 the key is 32 hexadecimal digits or 16 characters, depending on the panel. Both forms are accepted.

> [!WARNING]
> If the panel is in another house, always use encryption and open only port 9500 on the Home Assistant router. Without a key, anyone who knows the subscriber number could send false signals.

Nginx Proxy Manager is not needed for this.

### 🔎 If nothing arrives

Look at **Señales rechazadas** (rejected signals) in the **Comunicaciones** tab:

| Reason | What to do |
|---|---|
| Number not registered | Press **Dar de alta** (register) |
| The key does not match | Type it again in both places |
| The time is wrong | Set the panel clock. SIA DC-09 uses UTC |
| It arrives unencrypted | Turn on encryption in the panel or remove the subscriber's key |

If it is not there either, the signal does not reach Home Assistant: check the IP, the port and the router.

## 🖥️ Handling an alarm

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Handling an alarm, with invented data" width="760">

- **Monitor:** the incident queue. First those nobody is handling, then by priority (1 alarm, 2 no communication, 3 fault) and, within a priority, the oldest.
- **Atender** (handle) opens the page with the action plan, contacts in order, photos, signals, earlier alarms and log.
- **Bitácora** (log): records who did what and when. It cannot be edited.
- **Cerrar incidencia** (close incident) asks for the result and a report. Everything stays in **Histórico** (history).

The action plan and the contacts are written in the subscriber's form, one per line.

## 📷 Cameras

Any camera that already works in Home Assistant will do.

1. In the subscriber's form, open **Cámaras y voz** (cameras and voice) and tick them.
2. If you like, enter the zones each one sees. That camera comes first and appears in the phone notification.

Each alarm saves five photos per camera in about 20 seconds, for up to six cameras. If a camera is offline for five minutes, a fault is opened. No video is recorded.

Photos are left out of backups so these do not grow too large. They are deleted with their incident after the number of days set in **Ajustes** (settings).

## 🎙️ Voice: talking to the house

**Hablar con la casa** (talk to the house) calls the number in the form:

- **SIP, from Home Assistant:** needs the [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) integration connected to your PBX: the [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) app or another one, such as Issabel or FreePBX. Extensions can be PJSIP or chan_sip. The call is made without leaving the CRA. If SIP Core is not loaded on the page, the dashboard set in the CRA's **Ajustes** opens instead.
- **SIP, with another app:** opens the SIP app on your phone.
- **Phone call:** for panels with a landline or GSM.

If the house has a Bentel Absoluta with the AS100 audio station, the panel answers and asks for a PIN. In the call window, enter it and press **Escuchar** (listen) or **Hablar y escuchar** (talk and listen). The PIN is not stored, and the one of user number 1 does not work over the phone. From another phone: `#`, the PIN, `#`, then `1` to listen or `2` to talk and listen. With other panels, use the window's **Teclado** (keypad).

### Having Alexa call when the alarm goes off

An Echo in the house calls a contact, who can listen and talk. It needs the [Alexa Media Player](https://github.com/alandtse/alexa_media_player) integration in the same Home Assistant as the CRA.

1. Edit the subscriber and open **Cámaras y voz**.
2. Under **Llamar por Alexa al saltar la alarma**, choose an Echo **in that house** and type the phrase.
3. Save and press **Probar Alexa** (test Alexa) in its form.

**The phrase** is what you would say aloud, without “Alexa”, in the language of your Echo:

| You want | Try |
|---|---|
| Voice call (tested in Spanish with Alexa Media Player) | `call Ana` |
| Video call, with an Echo that has a screen | `video call Ana` |
| The contact to come in without anyone answering | `drop in on Ana`, if you have allowed each other in the Alexa app |

**First:** the contact must be in **Communicate** in your Alexa app and have calling turned on. It rings in their Alexa app. Say the phrase aloud to the Echo first: if it does not call, it will not work from here either.

- It depends on the Internet and Amazon, and **there is no way to know whether the call was made**. Use it as an extra, not instead of phone notifications.
- The Echo makes a sound when calling: anyone in the house will hear it.
- Amazon may stop allowing it at any time.
- It does not call for drills or faults. It is noted in the log.
- If you also have it in the Bentel Absoluta integration, set it up in **only one of them**. Otherwise both would call.

## ☎️ Phone line (Contact ID)

The panel thinks it is phoning a receiving centre. A SIP adapter turns its line into a call to Asterisk, which passes it to this app. The panel only gets the acknowledgement tone once the signal is stored.

```
Panel ─ phone line ─ SIP adapter (FXS) ─ network ─ Asterisk ─ CRA Receptora
```

### Step 1. CRA Receptora

Under **Configuration → Network**, enter `4573` as the phone-line port and save. Do not open that port on the router.

### Step 2. The adapter in Asterisk

Add this to `pjsip_custom.conf`, with your own password:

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
password=CHANGE_THIS
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Step 3. Number 900

In the CRA's **Comunicaciones** tab, press **Copiar** (copy) and paste the text at the end of `extensions.conf`. Restart Asterisk.

If there was an alarm and the panel keeps the call open, that text rings extension 100 so you can talk. Change `100` to yours.

### Step 4. The adapter

User `200`, codec `PCMA` (G.711 A) and DTMF tones over **RFC 2833**. Do not use “In-audio”: digits were lost in our tests.

### Step 5. The panel

Phone number `900`, protocol Contact ID and a four-digit customer code. That code is the subscriber number.

### Step 6. The subscriber

Tick **Aceptar también Contact ID por la línea telefónica** (also accept Contact ID over the phone line).

### 🔎 Checking it

Run a test from the panel and look at **Comunicaciones → Línea telefónica**:

| Result | What to check |
|---|---|
| The panel sent no tones | It does not hear the greeting or uses another protocol |
| Tones arrive, with errors | RFC 2833 and the adapter's codec |
| Subscriber not registered | The panel's code, and that the box is ticked |

If the same alarm also arrives through Home Assistant or the network within two minutes, it is noted without alerting again.

> [!CAUTION]
> Do not open the Asterisk ports on the router. To use it from outside, connect through a VPN.

The adapter, the router and Home Assistant should be on a UPS.

## 📡 Supervision

If a subscriber sends nothing for longer than the minutes you set, a **Sin comunicación** (no communication) incident opens. It closes by itself when the panel is back. After the receiver restarts there are two minutes of grace.

## 📱 Notifications and automations

In **Ajustes** you can choose the phones that get alarms and communication losses. With cameras, the alarm carries the picture of that moment. Faults do not notify phones.

Two events are also fired. This example turns on a light with every new alarm:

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
<summary><b>Data in each event</b></summary>

- `cra_receptora_evento`: every signal. Data: `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` and `prueba`.
- `cra_receptora_incidencia`: every change of an incident. Data: `numero`, `nombre`, `tipo` (`alarma`, `averia` or `conexion`), `estado`, `texto`, `nueva` and `prueba`.

</details>

## 🧪 Fibro (experimental)

Fibro is a closed protocol. This is what works with an unencrypted Bentel ABS-IP:

| Message from the panel | Status |
|---|---|
| Greeting and supervision | ✅ Answered correctly |
| Contact ID events | ✅ Understood, stored and notified |
| Event acknowledgement | 🔎 Partial: the panel knows the packet arrived, but repeats the event and may report a receiver fault |
| Encrypted messages | ❌ Not understood |

With a real panel, **none of the 50 replies the receiver tries acknowledged the event**. Meanwhile the panel repeats each event and holds back the others: they may arrive **several minutes late**. It is good for viewing events, not for guarding a house.

1. In the panel, point the receiver to the IP of Home Assistant, port **3061 UDP**, protocol Contact ID over Fibro, **without encryption** and with supervision on.
2. In the panel, tick **Receiver** for the events you want to get.
3. Only for testing, turn off the panel options that **cancel receiver events** on disarming: they delete events waiting for acknowledgement.
4. Register the subscriber here with **the same number** it has in the panel and no encryption key.

### Answering the panel

In **Comunicaciones**, press **Empezar a escuchar** (start listening) and tick **Contestar a la central** (answer the panel). With each event the receiver tries several replies until it finds the right one. Then `evento confirmado con «…»` appears in the log and in the captures.

If you find it, open an issue on GitHub with that line: it will help everyone.

The **Descargar capturas** (download captures) file has no IP addresses, but may hold the subscriber number and a panel identifier. Do not publish it without checking.

> [!CAUTION]
> Until the panel gets the right acknowledgement it may report a receiver fault and **refuse to arm**. Do not use Fibro as your only alert path, nor with a panel that is protecting something.

## 🔒 Stored data

Everything stays in Home Assistant and goes into its backups, including encryption keys, addresses and contact phone numbers. Keep those backups somewhere safe.

### Moving the data to another receiver

For changing machines, or for moving from the app in the old HA-CRA-Alarmas repository to the one in ha-bentel-absoluta. Both must be on version 0.5.0 or later. Use a computer's browser: the mobile app may not download the file.

1. In the old receiver, open **Ajustes → Exportar** (export), set a password and download the file.
2. **Stop the old one.** Both use the same ports and cannot run at once.
3. Start the new one, open **Ajustes → Importar** (import), choose the file and type the password.
4. Read the summary and accept.
5. Run a drill and check that signals arrive. Then you can uninstall the old one and delete the file.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Export and import in the Ajustes tab" width="760">

- If a subscriber with the same number exists, **it is replaced by the one in the file**. The others are left alone.
- Settings are replaced by those in the file, except Fibro listening, which stays off.
- Photos are not moved.
- If you export **without a password**, the file leaves out the encryption keys and you will have to type them again. Until then, those subscribers accept unencrypted signals.

> [!CAUTION]
> The file holds addresses and phone numbers. Delete it when you finish.

## 💬 Help

If something fails, open an issue on [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) with what the **Log** tab shows. First remove keys, phone numbers, addresses and subscriber numbers.

Made for [Home Assistant](https://www.home-assistant.io). Unofficial project: the Home Assistant name and logo are trademarks of the Open Home Foundation.
