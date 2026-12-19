<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 Manuel de CRA Receptora

<a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.md">🇪🇸 Español</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.en.md">🇬🇧 English</a> · <b>🇫🇷 Français</b> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.it.md">🇮🇹 Italiano</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.de.md">🇩🇪 Deutsch</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.pt.md">🇵🇹 Português</a>

Votre propre centre de télésurveillance, dans Home Assistant. Ses écrans sont en espagnol : ce manuel donne donc les noms espagnols des boutons avec leur sens.

| Je veux… | Section |
|---|---|
| L'essayer en cinq minutes | 🚀 Premiers pas |
| Utiliser une alarme déjà dans Home Assistant | 🏠 Alarme de Home Assistant |
| Connecter une centrale par le réseau | 🌐 Centrale par le réseau |
| Connecter une centrale par sa ligne téléphonique | ☎️ Ligne téléphonique |
| Voir la maison ou lui parler | 📷 Caméras et 🎙️ Voix |
| Allumer des lumières ou autre chose lors d'une alarme | 📱 Notifications et automatisations |

> [!IMPORTANT]
> Ce n'est pas un centre de télésurveillance certifié. Utilisez-le en complément : il ne remplace pas un service de sécurité sous contrat et n'appelle pas la police.

## 🚀 Premiers pas

1. Démarrez l'application et ouvrez **CRA** dans la barre latérale. Seuls les administrateurs de Home Assistant la voient.
2. Dans **Abonados** (abonnés), cliquez sur **Añadir abonado** (ajouter un abonné). Un abonné est une centrale.
3. Choisissez comment arrive le signal et enregistrez.
4. Cliquez sur **Simulacro** (exercice) pour voir son comportement.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="File des incidents, avec des données inventées" width="760">

## 🏠 Alarme de Home Assistant

1. Dans **Cómo llega la señal** (comment arrive le signal), choisissez **Por Home Assistant**.
2. Cochez ses alarmes dans la liste.
3. Si c'est une Bentel Absoluta avec l'intégration `ha-bentel-absoluta`, cochez aussi cette case. La zone et l'utilisateur arrivent alors aussi.

Vous inventez vous-même le numéro d'abonné.

## 🌐 Centrale par le réseau

Pour les centrales qui envoient SIA ou Contact ID par Internet. Programmez dans la centrale :

| Réglage | Valeur |
|---|---|
| Protocole | SIA DC-09 (aussi appelé SIA-IP ou SIA sur IP) |
| Format | SIA-DCS ou ADM-CID |
| Adresse | L'IP de Home Assistant |
| Port | 9500, TCP ou UDP |
| Numéro d'abonné | Le même qu'ici |
| Clé AES | La même qu'ici |
| Test périodique | Plus court que la supervision de l'abonné |

Pour AES-128, la clé comporte 32 chiffres hexadécimaux ou 16 caractères, selon la centrale. Les deux formes sont acceptées.

> [!WARNING]
> Si la centrale est dans une autre maison, utilisez toujours le chiffrement et n'ouvrez que le port 9500 sur le routeur de Home Assistant. Sans clé, toute personne connaissant le numéro d'abonné pourrait envoyer de faux signaux.

Nginx Proxy Manager n'est pas nécessaire.

### 🔎 Si rien n'arrive

Regardez **Señales rechazadas** (signaux refusés) dans l'onglet **Comunicaciones** :

| Motif | Que faire |
|---|---|
| Numéro non enregistré | Cliquez sur **Dar de alta** (enregistrer) |
| La clé ne correspond pas | Ressaisissez-la des deux côtés |
| L'heure est incorrecte | Réglez l'horloge de la centrale. SIA DC-09 utilise l'UTC |
| Arrive sans chiffrement | Activez le chiffrement dans la centrale ou retirez la clé de l'abonné |

Si rien n'apparaît là non plus, le signal n'atteint pas Home Assistant : vérifiez l'IP, le port et le routeur.

## 🖥️ Traiter une alarme

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Traitement d'une alarme, avec des données inventées" width="760">

- **Monitor :** la file des incidents. D'abord ceux que personne ne traite, puis par priorité (1 alarme, 2 sans communication, 3 panne) et, à priorité égale, le plus ancien.
- **Atender** (traiter) ouvre l'écran avec plan d'action, contacts dans l'ordre, photos, signaux, alarmes précédentes et journal.
- **Bitácora** (journal) : qui a fait quoi, et à quelle heure. Il n'est pas modifiable.
- **Cerrar incidencia** (clore l'incident) demande le résultat et un rapport. Tout reste dans **Histórico** (historique).

Le plan d'action et les contacts s'écrivent dans la fiche de l'abonné, un par ligne.

## 📷 Caméras

Toute caméra qui fonctionne déjà dans Home Assistant convient.

1. Dans la fiche de l'abonné, ouvrez **Cámaras y voz** (caméras et voix) et cochez-les.
2. Si vous le souhaitez, indiquez les zones que voit chacune. Cette caméra apparaîtra en premier et dans la notification du téléphone.

Chaque alarme enregistre cinq photos par caméra en 20 secondes environ, jusqu'à six caméras. Si une caméra reste cinq minutes hors ligne, une panne est ouverte. Aucune vidéo n'est enregistrée.

Les photos ne sont pas dans les sauvegardes, pour limiter leur taille. Elles sont supprimées avec leur incident après le nombre de jours fixé dans **Ajustes** (réglages).

## 🎙️ Voix : parler à la maison

**Hablar con la casa** (parler à la maison) appelle le numéro de la fiche :

- **SIP, depuis Home Assistant :** nécessite l'intégration [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) reliée à votre PBX : l'application [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) ou un autre, comme Issabel ou FreePBX. Les postes peuvent être PJSIP ou chan_sip. L'appel se fait sans quitter la CRA. Si SIP Core n'est pas chargé dans la page, le tableau de bord indiqué dans les **Ajustes** de la CRA s'ouvre.
- **SIP, avec une autre application :** ouvre l'application SIP du téléphone.
- **Appel téléphonique :** pour les centrales avec ligne fixe ou GSM.

Si la maison a une Bentel Absoluta avec la station audio AS100, la centrale répond et demande un PIN. Dans la fenêtre d'appel, saisissez-le et appuyez sur **Escuchar** (écouter) ou **Hablar y escuchar** (parler et écouter). Le PIN n'est pas conservé, et celui de l'utilisateur numéro 1 ne fonctionne pas par téléphone. Depuis un autre téléphone : `#`, le PIN, `#`, puis `1` pour écouter ou `2` pour parler et écouter. Avec d'autres centrales, utilisez le **Teclado** (clavier) de la fenêtre.

### Faire appeler Alexa quand l'alarme se déclenche

Un Echo de la maison appelle un contact, qui peut écouter et parler. Il faut l'intégration [Alexa Media Player](https://github.com/alandtse/alexa_media_player) dans le même Home Assistant que la CRA.

1. Modifiez l'abonné et ouvrez **Cámaras y voz**.
2. Dans **Llamar por Alexa al saltar la alarma**, choisissez un Echo **de cette maison** et écrivez la phrase.
3. Enregistrez et cliquez sur **Probar Alexa** (tester Alexa) dans sa fiche.

**La phrase** est ce que vous diriez à voix haute, sans « Alexa », dans la langue de votre Echo :

| Vous voulez | Essayez |
|---|---|
| Appel vocal (testé en espagnol avec Alexa Media Player) | `appelle Ana` |
| Appel vidéo, avec un Echo à écran | `lance un appel vidéo avec Ana` |
| Que le contact entre sans que personne ne décroche | `fais un Drop In avec Ana`, si vous vous y êtes autorisés dans l'app Alexa |

**Avant :** le contact doit être dans **Communiquer** de votre app Alexa, avec les appels activés. Cela sonnera dans son app Alexa. Dites d'abord la phrase à voix haute à l'Echo : s'il n'appelle pas ainsi, il n'appellera pas d'ici non plus.

- Cela dépend d'Internet et d'Amazon, et **rien ne permet de savoir si l'appel a eu lieu**. À utiliser en plus des notifications, pas à leur place.
- L'Echo sonne en appelant : toute personne présente l'entendra.
- Amazon peut cesser de l'autoriser à tout moment.
- Il n'appelle ni pour les exercices ni pour les pannes. C'est noté dans le journal.
- Si vous l'avez aussi dans l'intégration Bentel Absoluta, configurez-le **dans une seule des deux**. Sinon, les deux appelleraient.

## ☎️ Ligne téléphonique (Contact ID)

La centrale croit téléphoner à un centre de télésurveillance. Un adaptateur SIP transforme sa ligne en appel vers Asterisk, qui le transmet à cette application. La centrale ne reçoit la tonalité d'acquittement qu'une fois le signal enregistré.

```
Centrale ─ ligne téléphonique ─ adaptateur SIP (FXS) ─ réseau ─ Asterisk ─ CRA Receptora
```

### Étape 1. CRA Receptora

Dans **Configuration → Réseau**, mettez `4573` comme port de la ligne téléphonique et enregistrez. N'ouvrez pas ce port sur le routeur.

### Étape 2. L'adaptateur dans Asterisk

Ajoutez à `pjsip_custom.conf`, avec votre propre mot de passe :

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
password=A_CHANGER
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Étape 3. Le numéro 900

Dans l'onglet **Comunicaciones** de la CRA, cliquez sur **Copiar** (copier) et collez le texte à la fin de `extensions.conf`. Redémarrez Asterisk.

S'il y a eu une alarme et que la centrale garde l'appel ouvert, ce texte fait sonner le poste 100 pour que vous puissiez parler. Remplacez `100` par le vôtre.

### Étape 4. L'adaptateur

Utilisateur `200`, codec `PCMA` (G.711 A) et tonalités DTMF en **RFC 2833**. N'utilisez pas « In-audio » : des chiffres se perdaient lors des tests.

### Étape 5. La centrale

Numéro de téléphone `900`, protocole Contact ID et un code client à quatre chiffres. C'est le numéro d'abonné.

### Étape 6. L'abonné

Cochez **Aceptar también Contact ID por la línea telefónica** (accepter aussi Contact ID par la ligne téléphonique).

### 🔎 Vérifier

Faites un test depuis la centrale et regardez **Comunicaciones → Línea telefónica** :

| Résultat | À vérifier |
|---|---|
| La centrale n'a envoyé aucune tonalité | Elle n'entend pas l'accueil ou utilise un autre protocole |
| Des tonalités arrivent, avec des erreurs | RFC 2833 et le codec de l'adaptateur |
| Abonné non enregistré | Le code de la centrale, et la case cochée |

Si la même alarme arrive aussi par Home Assistant ou par le réseau dans les deux minutes, elle est notée sans nouvelle alerte.

> [!CAUTION]
> N'ouvrez pas les ports d'Asterisk sur le routeur. Pour l'utiliser de l'extérieur, passez par un VPN.

L'adaptateur, le routeur et Home Assistant doivent être sur un onduleur.

## 📡 Supervision

Si un abonné n'envoie rien pendant plus de minutes que prévu, un incident **Sin comunicación** (sans communication) s'ouvre. Il se ferme seul au retour. Après un redémarrage, il y a deux minutes de marge.

## 📱 Notifications et automatisations

Dans **Ajustes**, choisissez les téléphones qui reçoivent les alarmes et les pertes de communication. Avec des caméras, l'alarme porte l'image du moment. Les pannes ne sont pas notifiées sur le téléphone.

Deux événements sont aussi émis. Cet exemple allume une lumière à chaque nouvelle alarme :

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
<summary><b>Données de chaque événement</b></summary>

- `cra_receptora_evento` : chaque signal. Données : `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` et `prueba`.
- `cra_receptora_incidencia` : chaque changement d'un incident. Données : `numero`, `nombre`, `tipo` (`alarma`, `averia` ou `conexion`), `estado`, `texto`, `nueva` et `prueba`.

</details>

## 🧪 Fibro (expérimental)

Fibro est un protocole fermé. Voici ce qui fonctionne avec une Bentel ABS-IP sans chiffrement :

| Message de la centrale | État |
|---|---|
| Accueil et supervision | ✅ Réponse correcte |
| Événements Contact ID | ✅ Compris, enregistrés et notifiés |
| Confirmation des événements | 🔎 Partielle : la centrale sait que le paquet est arrivé, mais répète l'événement et peut signaler un défaut du récepteur |
| Messages chiffrés | ❌ Non compris |

Avec une centrale réelle, **aucune des 50 réponses essayées n'a confirmé l'événement**. La centrale répète donc chaque événement et fait attendre les autres : ils peuvent arriver avec **plusieurs minutes de retard**. Utile pour voir les événements, pas pour surveiller une maison.

1. Dans la centrale, dirigez le récepteur vers l'IP de Home Assistant, port **3061 UDP**, protocole Contact ID sur Fibro, **sans chiffrement** et avec supervision.
2. Dans la centrale, cochez **Récepteur** pour les événements voulus.
3. Pour les tests uniquement, désactivez dans la centrale l'**annulation des événements du récepteur** au désarmement : elle efface ceux qui attendent une confirmation.
4. Enregistrez ici l'abonné avec **le même numéro** que dans la centrale et sans clé de chiffrement.

### Répondre à la centrale

Dans **Comunicaciones**, cliquez sur **Empezar a escuchar** (commencer l'écoute) et cochez **Contestar a la central** (répondre à la centrale). À chaque événement, le récepteur essaie plusieurs réponses jusqu'à trouver la bonne. `evento confirmado con «…»` apparaît alors dans le journal et les captures.

Si vous la trouvez, ouvrez un ticket sur GitHub avec cette ligne : elle servira à tous.

Le fichier **Descargar capturas** (télécharger les captures) ne contient pas d'adresses IP, mais peut contenir le numéro d'abonné et un identifiant de la centrale. Ne le publiez pas sans le vérifier.

> [!CAUTION]
> Tant que la centrale ne reçoit pas la bonne confirmation, elle peut signaler un défaut du récepteur et **refuser de s'armer**. N'utilisez pas Fibro comme seule voie d'alerte, ni avec une centrale qui protège quelque chose.

## 🔒 Données enregistrées

Tout reste dans Home Assistant et entre dans ses sauvegardes, y compris les clés de chiffrement, les adresses et les téléphones des contacts. Gardez ces sauvegardes en lieu sûr.

### Transférer les données vers un autre récepteur

Pour changer de machine, ou passer de l'application de l'ancien dépôt HA-CRA-Alarmas à celle de ha-bentel-absoluta. Les deux doivent être en version 0.5.0 ou plus. Utilisez le navigateur d'un ordinateur : l'application mobile peut ne pas télécharger le fichier.

1. Dans l'ancien récepteur, ouvrez **Ajustes → Exportar** (exporter), choisissez un mot de passe et téléchargez le fichier.
2. **Arrêtez l'ancien.** Les deux utilisent les mêmes ports et ne peuvent pas tourner ensemble.
3. Démarrez le nouveau, ouvrez **Ajustes → Importar** (importer), choisissez le fichier et saisissez le mot de passe.
4. Lisez le résumé et acceptez.
5. Faites un exercice et vérifiez que les signaux arrivent. Vous pourrez ensuite désinstaller l'ancien et supprimer le fichier.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Exporter et importer dans l'onglet Ajustes" width="760">

- Si un abonné existe déjà avec le même numéro, **il est remplacé par celui du fichier**. Les autres ne changent pas.
- Les réglages sont remplacés par ceux du fichier, sauf l'écoute Fibro, qui reste désactivée.
- Les photos ne sont pas transférées.
- Si vous exportez **sans mot de passe**, le fichier ne contient pas les clés de chiffrement et vous devrez les ressaisir. D'ici là, ces abonnés acceptent des signaux non chiffrés.

> [!CAUTION]
> Le fichier contient des adresses et des téléphones. Supprimez-le une fois terminé.

## 💬 Aide

En cas de problème, ouvrez un ticket sur [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) avec le contenu de l'onglet **Journal**. Retirez d'abord clés, téléphones, adresses et numéros d'abonné.

Conçu pour [Home Assistant](https://www.home-assistant.io). Projet non officiel : le nom et le logo de Home Assistant sont des marques de l'Open Home Foundation.
