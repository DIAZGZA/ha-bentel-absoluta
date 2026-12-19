<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 Manuale di CRA Receptora

<a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.md">🇪🇸 Español</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.en.md">🇬🇧 English</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.fr.md">🇫🇷 Français</a> · <b>🇮🇹 Italiano</b> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.de.md">🇩🇪 Deutsch</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.pt.md">🇵🇹 Português</a>

La tua centrale di ricezione allarmi, dentro Home Assistant. Le sue schermate sono in spagnolo: il manuale riporta i nomi spagnoli dei pulsanti con il loro significato.

| Voglio… | Sezione |
|---|---|
| Provarla in cinque minuti | 🚀 Per iniziare |
| Usare un allarme già presente in Home Assistant | 🏠 Allarme di Home Assistant |
| Collegare una centrale in rete | 🌐 Centrale in rete |
| Collegare una centrale con la sua linea telefonica | ☎️ Linea telefonica |
| Vedere la casa o parlarle | 📷 Telecamere e 🎙️ Voce |
| Accendere luci o altro con un allarme | 📱 Notifiche e automazioni |

> [!IMPORTANT]
> Non è un istituto di vigilanza certificato. Usala come complemento: non sostituisce un servizio di sicurezza a contratto e non chiama la polizia.

## 🚀 Per iniziare

1. Avvia l'applicazione e apri **CRA** nella barra laterale. La vedono solo gli amministratori di Home Assistant.
2. In **Abonados** (abbonati), premi **Añadir abonado** (aggiungi abbonato). Un abbonato è una centrale.
3. Scegli come arriva il segnale e salva.
4. Premi **Simulacro** (simulazione) per vedere come si comporta.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Coda degli eventi, con dati inventati" width="760">

## 🏠 Allarme di Home Assistant

1. In **Cómo llega la señal** (come arriva il segnale), scegli **Por Home Assistant**.
2. Spunta i suoi allarmi nell'elenco.
3. Se è una Bentel Absoluta con l'integrazione `ha-bentel-absoluta`, spunta anche quella casella. Così arrivano anche la zona e l'utente.

Il numero di abbonato lo inventi tu.

## 🌐 Centrale in rete

Per le centrali che inviano SIA o Contact ID via Internet. Programma nella centrale:

| Dato | Valore |
|---|---|
| Protocollo | SIA DC-09 (anche SIA-IP o SIA su IP) |
| Formato | SIA-DCS o ADM-CID |
| Indirizzo | L'IP di Home Assistant |
| Porta | 9500, TCP o UDP |
| Numero di abbonato | Lo stesso che inserisci qui |
| Chiave AES | La stessa che inserisci qui |
| Test periodico | Più breve della supervisione dell'abbonato |

Per AES-128 la chiave è di 32 cifre esadecimali o di 16 caratteri, secondo la centrale. Sono accettate entrambe.

> [!WARNING]
> Se la centrale è in un'altra casa, usa sempre la cifratura e apri sul router di Home Assistant solo la porta 9500. Senza chiave, chiunque conosca il numero di abbonato potrebbe inviare segnali falsi.

Nginx Proxy Manager non serve.

### 🔎 Se non arriva nulla

Guarda **Señales rechazadas** (segnali rifiutati) nella scheda **Comunicaciones**:

| Motivo | Cosa fare |
|---|---|
| Numero non registrato | Premi **Dar de alta** (registra) |
| La chiave non coincide | Riscrivila in entrambi i posti |
| L'ora non è corretta | Regola l'orologio della centrale. SIA DC-09 usa l'UTC |
| Arriva senza cifratura | Attiva la cifratura nella centrale o togli la chiave dell'abbonato |

Se non compare nemmeno lì, il segnale non arriva a Home Assistant: controlla IP, porta e router.

## 🖥️ Gestire un allarme

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Gestione di un allarme, con dati inventati" width="760">

- **Monitor:** la coda degli eventi. Prima quelli che nessuno gestisce, poi per priorità (1 allarme, 2 senza comunicazione, 3 guasto) e, a parità, il più vecchio.
- **Atender** (gestisci) apre la schermata con piano d'azione, contatti in ordine, foto, segnali, allarmi precedenti e registro.
- **Bitácora** (registro): chi ha fatto cosa e a che ora. Non si può modificare.
- **Cerrar incidencia** (chiudi) chiede il risultato e un rapporto. Tutto resta in **Histórico** (storico).

Il piano d'azione e i contatti si scrivono nella scheda dell'abbonato, uno per riga.

## 📷 Telecamere

Va bene qualsiasi telecamera che già funzioni in Home Assistant.

1. Nella scheda dell'abbonato, apri **Cámaras y voz** (telecamere e voce) e spuntale.
2. Se vuoi, scrivi le zone che vede ciascuna. Quella telecamera apparirà per prima e nella notifica sul telefono.

Ogni allarme salva cinque foto per telecamera in circa 20 secondi, fino a sei telecamere. Se una telecamera resta scollegata cinque minuti, si apre un guasto. Non si registra video.

Le foto non entrano nei backup, per non farli crescere troppo. Si cancellano con il loro evento dopo i giorni impostati in **Ajustes** (impostazioni).

## 🎙️ Voce: parlare con la casa

**Hablar con la casa** (parla con la casa) chiama il numero indicato nella scheda:

- **SIP, da Home Assistant:** richiede l'integrazione [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) collegata al tuo centralino: l'applicazione [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) o un altro, come Issabel o FreePBX. Gli interni possono essere PJSIP o chan_sip. Si chiama senza uscire dalla CRA. Se SIP Core non è caricato nella pagina, si apre la dashboard indicata negli **Ajustes** della CRA.
- **SIP, con un'altra app:** apre l'app SIP del telefono.
- **Telefonata:** per centrali con linea fissa o GSM.

Se la casa ha una Bentel Absoluta con la stazione audio AS100, la centrale risponde e chiede un PIN. Nella finestra della chiamata, inseriscilo e premi **Escuchar** (ascoltare) o **Hablar y escuchar** (parlare e ascoltare). Il PIN non viene salvato, e quello dell'utente numero 1 non funziona per telefono. Da un altro telefono: `#`, il PIN, `#`, poi `1` per ascoltare o `2` per parlare e ascoltare. Con altre centrali, usa il **Teclado** (tastierino) della finestra.

### Far chiamare Alexa quando scatta l'allarme

Un Echo della casa chiama un contatto, che può ascoltare e parlare. Serve l'integrazione [Alexa Media Player](https://github.com/alandtse/alexa_media_player) nello stesso Home Assistant della CRA.

1. Modifica l'abbonato e apri **Cámaras y voz**.
2. In **Llamar por Alexa al saltar la alarma**, scegli un Echo **di quella casa** e scrivi la frase.
3. Salva e premi **Probar Alexa** (prova Alexa) nella sua scheda.

**La frase** è ciò che diresti ad alta voce, senza «Alexa», nella lingua del tuo Echo:

| Vuoi | Prova con |
|---|---|
| Chiamata vocale (provata in spagnolo con Alexa Media Player) | `chiama Ana` |
| Videochiamata, con un Echo con schermo | `videochiama Ana` |
| Che il contatto entri senza che nessuno risponda | `fai Drop In su Ana`, se vi siete dati il permesso nell'app Alexa |

**Prima:** il contatto deve essere in **Comunica** nella tua app Alexa e avere le chiamate attive. Squillerà nella sua app Alexa. Di' prima la frase ad alta voce all'Echo: se così non chiama, non lo farà nemmeno da qui.

- Dipende da Internet e da Amazon, e **non c'è modo di sapere se la chiamata è partita**. Usala in più, non al posto delle notifiche sul telefono.
- L'Echo emette un suono quando chiama: chi è in casa lo sentirà.
- Amazon può smettere di permetterlo in qualsiasi momento.
- Non chiama per le simulazioni né per i guasti. Viene annotato nel registro.
- Se ce l'hai anche nell'integrazione Bentel Absoluta, configurala **in una sola delle due**. Altrimenti chiamerebbero entrambe.

## ☎️ Linea telefonica (Contact ID)

La centrale crede di telefonare a un istituto di vigilanza. Un adattatore SIP trasforma la sua linea in una chiamata ad Asterisk, che la passa a questa applicazione. La centrale riceve il tono di conferma solo quando il segnale è già salvato.

```
Centrale ─ linea telefonica ─ adattatore SIP (FXS) ─ rete ─ Asterisk ─ CRA Receptora
```

### Passo 1. CRA Receptora

In **Configurazione → Rete**, metti `4573` come porta della linea telefonica e salva. Non aprire quella porta sul router.

### Passo 2. L'adattatore in Asterisk

Aggiungi a `pjsip_custom.conf`, con una tua password:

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
password=DA_CAMBIARE
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Passo 3. Il numero 900

Nella scheda **Comunicaciones** della CRA, premi **Copiar** (copia) e incolla il testo alla fine di `extensions.conf`. Riavvia Asterisk.

Se c'è stato un allarme e la centrale tiene aperta la chiamata, quel testo fa squillare l'interno 100 perché tu possa parlare. Cambia `100` con il tuo.

### Passo 4. L'adattatore

Utente `200`, codec `PCMA` (G.711 A) e toni DTMF via **RFC 2833**. Non usare «In-audio»: nelle prove si perdevano cifre.

### Passo 5. La centrale

Numero di telefono `900`, protocollo Contact ID e un codice cliente di quattro cifre. Quello è il numero di abbonato.

### Passo 6. L'abbonato

Spunta **Aceptar también Contact ID por la línea telefónica** (accetta anche Contact ID dalla linea telefonica).

### 🔎 Verifica

Fai una prova dalla centrale e guarda **Comunicaciones → Línea telefónica**:

| Risultato | Cosa controllare |
|---|---|
| La centrale non ha inviato toni | Non sente il saluto o usa un altro protocollo |
| Arrivano toni, ma con errori | RFC 2833 e il codec dell'adattatore |
| Abbonato non registrato | Il codice della centrale, e che la casella sia spuntata |

Se lo stesso allarme arriva anche da Home Assistant o dalla rete entro due minuti, viene annotato senza avvisare di nuovo.

> [!CAUTION]
> Non aprire le porte di Asterisk sul router. Per usarlo da fuori, collegati con una VPN.

L'adattatore, il router e Home Assistant devono stare su un gruppo di continuità.

## 📡 Supervisione

Se un abbonato non invia nulla per più minuti di quelli indicati, si apre un evento **Sin comunicación** (senza comunicazione). Si chiude da solo quando torna. Dopo un riavvio ci sono due minuti di margine.

## 📱 Notifiche e automazioni

In **Ajustes** scegli i telefoni che ricevono gli allarmi e le perdite di comunicazione. Con le telecamere, l'allarme porta l'immagine del momento. I guasti non avvisano il telefono.

Vengono lanciati anche due eventi. Questo esempio accende una luce a ogni nuovo allarme:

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
<summary><b>Dati di ogni evento</b></summary>

- `cra_receptora_evento`: ogni segnale. Dati: `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` e `prueba`.
- `cra_receptora_incidencia`: ogni cambiamento di un evento in coda. Dati: `numero`, `nombre`, `tipo` (`alarma`, `averia` o `conexion`), `estado`, `texto`, `nueva` e `prueba`.

</details>

## 🧪 Fibro (sperimentale)

Fibro è un protocollo chiuso. Ecco cosa funziona con una Bentel ABS-IP senza cifratura:

| Messaggio della centrale | Stato |
|---|---|
| Saluto e supervisione | ✅ Risposta corretta |
| Eventi Contact ID | ✅ Compresi, salvati e notificati |
| Conferma degli eventi | 🔎 Parziale: la centrale sa che il pacchetto è arrivato, ma ripete l'evento e può segnalare un guasto del ricevitore |
| Messaggi cifrati | ❌ Non compresi |

Con una centrale reale, **nessuna delle 50 risposte provate ha confermato l'evento**. Intanto la centrale ripete ogni evento e fa attendere gli altri: possono arrivare con **diversi minuti di ritardo**. Serve a vedere gli eventi, non a sorvegliare una casa.

1. Nella centrale, punta il ricevitore all'IP di Home Assistant, porta **3061 UDP**, protocollo Contact ID su Fibro, **senza cifratura** e con la supervisione attiva.
2. Nella centrale, spunta **Ricevitore** negli eventi che vuoi ricevere.
3. Solo per le prove, disattiva nella centrale l'**annullamento degli eventi del ricevitore** al disinserimento: cancella quelli in attesa di conferma.
4. Registra qui l'abbonato con **lo stesso numero** che ha nella centrale e senza chiave di cifratura.

### Rispondere alla centrale

In **Comunicaciones**, premi **Empezar a escuchar** (inizia ad ascoltare) e spunta **Contestar a la central** (rispondi alla centrale). A ogni evento il ricevitore prova varie risposte finché trova quella giusta. Allora appare `evento confirmado con «…»` nel registro e nelle catture.

Se la trovi, apri una segnalazione su GitHub con quella riga: servirà a tutti.

Il file di **Descargar capturas** (scarica catture) non contiene indirizzi IP, ma può contenere il numero di abbonato e un identificativo della centrale. Non pubblicarlo senza controllarlo.

> [!CAUTION]
> Finché la centrale non riceve la conferma giusta può segnalare un guasto del ricevitore e **rifiutarsi di inserirsi**. Non usare Fibro come unica via di avviso né con una centrale che sta proteggendo qualcosa.

## 🔒 Dati salvati

Tutto resta in Home Assistant ed entra nei suoi backup, comprese le chiavi di cifratura, gli indirizzi e i telefoni dei contatti. Conserva quei backup in un luogo sicuro.

### Passare i dati a un altro ricevitore

Serve per cambiare dispositivo, o per passare dall'applicazione del vecchio repository HA-CRA-Alarmas a quella di ha-bentel-absoluta. Entrambe devono avere la versione 0.5.0 o successiva. Usa il browser di un computer: l'app mobile potrebbe non scaricare il file.

1. Nel vecchio ricevitore, apri **Ajustes → Exportar** (esporta), metti una password e scarica il file.
2. **Ferma il vecchio.** Usano le stesse porte e non possono funzionare insieme.
3. Avvia il nuovo, apri **Ajustes → Importar** (importa), scegli il file e scrivi la password.
4. Leggi il riepilogo e accetta.
5. Fai una simulazione e controlla che arrivino i segnali. Poi puoi disinstallare il vecchio e cancellare il file.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Esportare e importare nella scheda Ajustes" width="760">

- Se esiste già un abbonato con lo stesso numero, **viene sostituito da quello del file**. Gli altri non cambiano.
- Le impostazioni vengono sostituite da quelle del file, tranne l'ascolto Fibro, che resta spento.
- Le foto non si trasferiscono.
- Se esporti **senza password**, il file non contiene le chiavi di cifratura e dovrai riscriverle. Fino ad allora quegli abbonati accettano segnali non cifrati.

> [!CAUTION]
> Il file contiene indirizzi e telefoni. Cancellalo quando hai finito.

## 💬 Aiuto

Se qualcosa non va, apri una segnalazione su [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) con ciò che mostra la scheda **Registro**. Prima togli chiavi, telefoni, indirizzi e numeri di abbonato.

Fatto per [Home Assistant](https://www.home-assistant.io). Progetto non ufficiale: il nome e il logo di Home Assistant sono marchi della Open Home Foundation.
