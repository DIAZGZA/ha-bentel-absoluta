<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Allarmi per Home Assistant</h1>

<p align="center">
  Due progetti in un solo repository:<br>
  <b>controlla il tuo allarme Bentel Absoluta</b> e <b>crea la tua centrale di ricezione allarmi</b>.
</p>

<p align="center">
  <a href="README.md">🇪🇸 Español</a> · <a href="README.en.md">🇬🇧 English</a> · <a href="README.fr.md">🇫🇷 Français</a> · <b>🇮🇹 Italiano</b> · <a href="README.de.md">🇩🇪 Deutsch</a> · <a href="README.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> Progetti **non ufficiali**, senza alcun legame con Bentel. Usali come complemento: la sirena, la tastiera e l'app della centrale restano lo strumento principale. CRA Receptora **non è un istituto di vigilanza certificato** e non chiama la polizia.

## 🧭 Quale mi serve?

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora |
|---|---|---|
| **A cosa serve** | Inserire, disinserire e controllare l'allarme Bentel | Ricevere e gestire i segnali di uno o più allarmi |
| **Quali allarmi** | Solo Bentel Absoluta | Quelli già in Home Assistant, o che inviano SIA DC-09 o Contact ID |
| **Che cos'è** | Integrazione, si installa con HACS | Applicazione (prima «componente aggiuntivo») |
| **Serve** | HACS e Home Assistant 2026.10 o successivo | Home Assistant OS |
| **Cartella** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) |
| **Manual** | [Apri](docs/BENTEL.it.md) | [Apri](cra_receptora/DOCS.it.md) |
| **Installa** | [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Install CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

Sono indipendenti: puoi installarne anche uno solo.

## 🛡️ Bentel Absoluta

1. Premi il pulsante HACS qui sopra, scarica l'integrazione e **riavvia Home Assistant**.
2. Chiudi l'app Bentel sul telefono e aggiungi l'integrazione con il **numero di serie** e il **PIN** della centrale.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

La planimetria, la connessione locale e la scheda della dashboard sono spiegate nel [manuale](docs/BENTEL.it.md).

## 🚨 CRA Receptora

Una coda di allarmi per priorità con piano d'azione, contatti, telecamere, voce e supervisione. Non inserisce né disinserisce mai una centrale.

1. Premi il pulsante di installazione qui sopra, accetta il repository e premi **Installa**.
2. Premi **Avvia** e attiva **Mostra nella barra laterale**.
3. Apri **CRA**, aggiungi il primo abbonato ed esegui una simulazione (**Simulacro**). La schermata è in spagnolo.

**L'avevi già installata da HA-CRA-Alarmas?** Continua a funzionare, ma le nuove versioni usciranno qui. Home Assistant le tratta come due applicazioni diverse: sposta i dati con **Ajustes → Exportar / Importar** (versione 0.5.0 o successiva in entrambe). Usano le stesse porte: ferma la vecchia prima di avviare la nuova.

La ricezione SIA DC-09 e su linea telefonica è stata provata solo con una centrale simulata e un Asterisk reale. Fibro è sperimentale: gli eventi si leggono, ma non si possono confermare alla centrale.

## 🔗 Usarli insieme

Con una Bentel Absoluta, installali entrambi: l'integrazione legge la centrale e CRA Receptora riceve da essa l'allarme, la zona e l'utente. Con **BOSS ABS Install**, CRA può anche **comandare la centrale condividendo la sua unica sessione ITv2** (bridge): imposta lo stesso token in entrambi e attiva `absoluta_bridge` nella CRA.

### 🧩 Come si collega l'integrazione (lo scegli in fase di installazione)

La centrale ammette **una sola sessione ITv2 alla volta**, quindi quando aggiungi l'integrazione scegli come legge la centrale. Modificabile in seguito senza perdere nulla:

| Modalità | Chiede | La sessione ITv2? | Insieme all'add-on? |
|---|---|---|---|
| **Cloud** | Seriale + PIN | Nessuno la occupa | ✅ Sì |
| **Rete di casa** | IP della centrale + PIN | L'integrazione | ❌ BOSS a richiesta |
| **Bridge (BOSS)** | Il token dell'add-on (**rilevato da solo**) | L'add-on, condivisa | ✅ Sì |

In modalità **bridge** l'add-on, l'integrazione e la CRA funzionano **contemporaneamente**: l'add-on mantiene la sessione e l'integrazione la legge. La telecamera della zona viene comunque registrata allo scatto dell'allarme; il registro dettagliato degli eventi lo gestisce la CRA via Fibro.

### 🧭 Un unico pannello «Bentel»

L'integrazione aggiunge **una sola voce «Bentel»** nella barra laterale, con tre schede: **Bentel Absoluta** (quella principale, l'allarme e la piantina), **CRA** e **ABS** (gli add-on incorporati). La barra non si riempie di tre icone: all'aggiornamento, le voci CRA e ABS vengono riunite sotto «Bentel» automaticamente e **senza perdere dati** (reversibile da ciascun add-on).

### 💾 Backup

- **Integrazione:** un pulsante nel pannello «Bentel» per **scaricare e ripristinare** la piantina e le impostazioni (telecamere, destinazioni, voce/Alexa).
- **BOSS ABS Install:** un pulsante **Backup** (scheda Configurazione) che scarica l'istantanea della configurazione installatore.
- **CRA Receptora:** export/import di abbonati e cronologia, con password facoltativa.

Contengono tutte dati sensibili (codici, password): conservali al sicuro.

## 🙏 Crediti e licenze

- **Bentel Absoluta:** [GPL-3.0](LICENSE). Basato sul lavoro di [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta). Connessione locale: protocollo ITv2 di [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT).
- **CRA Receptora:** [MIT](cra_receptora/LICENSE).

Bentel, Absoluta, DSC e Home Assistant sono marchi dei rispettivi proprietari.
