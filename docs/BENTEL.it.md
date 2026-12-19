<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Allarme Bentel Absoluta</h1>

<p align="center">
  Controlla il tuo allarme Bentel Absoluta da Home Assistant<br>
  e guarda sulla planimetria di casa quale sensore sta rilevando.
</p>

<p align="center">
  <a href="BENTEL.md">🇪🇸 Español</a> · <a href="BENTEL.en.md">🇬🇧 English</a> · <a href="BENTEL.fr.md">🇫🇷 Français</a> · <b>🇮🇹 Italiano</b> · <a href="BENTEL.de.md">🇩🇪 Deutsch</a> · <a href="BENTEL.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> Integrazione **non ufficiale**, senza alcun legame con Bentel. Usala come complemento: la sirena, la tastiera e l'app della centrale restano lo strumento principale.

## ✨ Funzioni

- Inserire e disinserire tutta la casa o ogni partizione: totale, parziale o senza ritardo.
- Stato di ogni zona, zone in allarme ed esclusione delle zone.
- Planimetria con sensori, tastiere e sirene, più sensori, telecamere e luci di altre marche, che si accendono al rilevamento. Questi altri dispositivi si vedono soltanto: non fanno scattare l'allarme.
- Vista dal vivo: cambiamenti immediati per 10 minuti, quando ti servono.
- Storico della centrale, un'entità evento e due automazioni già pronte.
- Codice facoltativo per disinserire e, se vuoi, anche per inserire.

## 🚀 Installazione rapida

Servono [HACS](https://hacs.xyz) e Home Assistant 2026.10 o successivo.

1. Scarica l'integrazione e **riavvia Home Assistant**.

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)
2. Chiudi l'app Bentel sul telefono e aggiungi l'integrazione con il **numero di serie** e il **PIN** della centrale.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

**Vieni dalla versione di CodeEcho-dev?** Rimuovila solo in HACS, non in *Dispositivi e servizi*, poi installa questa e riavvia. Impostazioni e storico si conservano.

## 🎛️ Scheda per la dashboard

<p align="center"><img src="panel.png" alt="Card with the alarm, floor plan, partitions and sensors" width="720"></p>

Modifica una dashboard, scegli **Aggiungi scheda** e cerca **Bentel Absoluta**, oppure usa:

```yaml
type: custom:bentel-absoluta-card
```

Per la planimetria, premi **Add your floor plan → Add images**, scegli un'immagine per piano, poi tocca ogni sensore e il suo posto. La planimetria resta nel tuo Home Assistant e la vedono solo gli utenti che hanno effettuato l'accesso.

## 🎥 Registrare quando scatta l'allarme

In **Impostazioni → Dispositivi e servizi → Bentel Absoluta → ⚙️** puoi assegnare una telecamera a ogni zona. Quando quella zona scatta, Home Assistant la registra e può inviare il video a una cartella di rete (SMB), SFTP, FTP o via e-mail. Scegli la durata e la cartella locale, `/media/bentel-absoluta` per impostazione predefinita, che deve essere consentita in Home Assistant. Le password restano nel tuo Home Assistant.

## 🎙️ Parlare con la casa

Un pulsante nella scheda chiama la centrale. Con la stazione audio **AS100** puoi ascoltare e parlare.

**Cosa serve:**

- La centrale collegata a una linea telefonica, o a un adattatore SIP registrato come interno del tuo centralino. Vanno bene gli interni **PJSIP** e **chan_sip**.
- Il **risponditore** della centrale attivo.
- Il PIN di un utente abilitato all'uso del telefono. Quello dell'utente numero 1 non funziona.

| Come chiamare | Serve |
|---|---|
| **Da questa pagina, con SIP Core** | L'integrazione [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), Home Assistant in **HTTPS** e un interno WebRTC per te nel centralino (Asterisk, Issabel o FreePBX) |
| **Con un'altra app SIP** | Un'app SIP sul telefono, registrata nel tuo centralino |
| **Con il telefono** | Nient'altro: chiama il numero di casa |

**Configuralo** in **Impostazioni → Dispositivi e servizi → Bentel Absoluta → ⚙️ → Talk to the house** e ricarica la pagina.

**Con SIP Core:** premi **Talk to the house**, inserisci il PIN e scegli **Listen** (ascoltare) o **Talk and listen** (parlare e ascoltare). Il PIN non viene salvato.

**Con un'altra app o con il telefono:** digita `#`, il PIN e `#`. Poi `1` per ascoltare, `2` per parlare e ascoltare insieme e `*` per riagganciare.

- In SIP Core, metti l'indirizzo del centralino in `pbx_server` e, se non usi l'applicazione Asterisk, il suo indirizzo `wss://` in `custom_wss_url`. Il certificato deve essere valido. Per il tuo interno WebRTC è più semplice PJSIP.
- Dieci PIN sbagliati di fila generano un allarme di manomissione.
- Non lasciare che le chiamate esterne raggiungano l'interno della centrale.

## 📞 Chiamata con Alexa

Quando scatta l'allarme, un Echo della casa può chiamare un contatto per ascoltare e parlare, con video se ha uno schermo. Impostalo in **Opzioni → Call through Alexa** con Alexa Media Player o Alexa Devices, poi premi **Test the Alexa call**. La frase è ciò che diresti ad alta voce nella lingua del tuo Echo, come `chiama Ana`.

Servono Internet e Amazon, e nulla conferma che la chiamata sia partita: usala in più, non al posto delle notifiche. Se usi anche CRA Receptora, impostala in una sola delle due.

## 🧹 Cancellare notifiche e allarmi

**Clear notifications** svuota l'elenco in Home Assistant; la centrale conserva il proprio storico. **Clear alarm memory**, solo con la connessione locale, chiede alla centrale di dimenticare le zone scattate. Prima disinserisci. Nessuno dei due inserisce o disinserisce nulla.

## 🏠 Connessione locale (senza Internet)

Se il modulo **ABS-IP** della centrale è nella stessa rete di Home Assistant, il cloud non serve: chiudi l'app e BOSS, aspetta due minuti, poi vai in **Impostazioni → Dispositivi e servizi → Bentel Absoluta → ⋮ → Riconfigura** e inserisci il suo indirizzo IP (porta **3064**). Le zone si leggono ogni 5 secondi. Lascia vuoto l'indirizzo per tornare al cloud.

L'app e BOSS hanno la precedenza, quindi l'allarme non è disponibile mentre sono collegati. Gli eventi non dicono chi ha inserito. Non aprire mai la porta 3064 su Internet: la connessione non è cifrata.

## 💡 Da sapere

- La centrale accetta **una connessione alla volta**. Con la vista dal vivo attiva, l'app non può collegarsi.
- Senza la vista dal vivo, le zone si leggono ogni 10 minuti (minimo 2), quindi un rilevamento breve non si vede. Gli allarmi invece arrivano, ogni 30 secondi.
- «Senza ritardo» appare come **Notte** nella scheda di allarme standard di Home Assistant.
- Senza codice, chiunque abbia accesso al tuo Home Assistant può disinserire l'allarme. Il codice non protegge l'esclusione delle zone.
- Manomissione, batteria scarica e mancanza di rete elettrica non si distinguono ancora: solo il numero di avvisi.
- La diagnostica toglie PIN, codice, numero di serie e nome, ma **contiene i nomi delle zone**. Controlla il file prima di condividerlo.

## 🙏 Crediti

- Connessione locale: protocollo ITv2 di [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), licenza MIT.

Basato sul lavoro di **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, che ha capito come comunicare con la centrale e ha creato l'integrazione originale.

Licenza [GPL-3.0](../LICENSE). Bentel e Absoluta sono marchi dei rispettivi proprietari.
