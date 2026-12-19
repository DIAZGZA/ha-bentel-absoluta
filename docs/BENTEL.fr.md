<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarme Bentel Absoluta</h1>

<p align="center">
  Pilotez votre alarme Bentel Absoluta depuis Home Assistant<br>
  et voyez sur le plan de votre maison quel capteur détecte.
</p>

<p align="center">
  <a href="BENTEL.md">🇪🇸 Español</a> · <a href="BENTEL.en.md">🇬🇧 English</a> · <b>🇫🇷 Français</b> · <a href="BENTEL.it.md">🇮🇹 Italiano</a> · <a href="BENTEL.de.md">🇩🇪 Deutsch</a> · <a href="BENTEL.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> Intégration **non officielle**, sans lien avec Bentel. Utilisez-la en complément : la sirène, le clavier et l'application de votre centrale restent l'essentiel.

## ✨ Fonctions

- Armer et désarmer toute la maison ou chaque partition : total, partiel ou sans délai.
- État de chaque zone, zones en alarme et exclusion de zones.
- Plan de la maison avec vos capteurs, claviers et sirènes, ainsi que les capteurs, caméras et lumières d'autres marques, qui s'allument à la détection. Ces autres appareils sont seulement affichés : ils ne déclenchent pas l'alarme.
- Vue en direct : changements instantanés pendant 10 minutes, quand vous en avez besoin.
- Historique de la centrale, une entité d'événement et deux automatisations prêtes à l'emploi.
- Code facultatif pour désarmer, et aussi pour armer si vous le voulez.

## 🚀 Installation rapide

Il vous faut [HACS](https://hacs.xyz) et Home Assistant 2026.10 ou plus récent.

1. Téléchargez l'intégration et **redémarrez Home Assistant**.

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)
2. Fermez l'application mobile Bentel et ajoutez l'intégration avec le **numéro de série** et le **code PIN** de votre centrale.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

**Vous venez de la version de CodeEcho-dev ?** Supprimez-la uniquement dans HACS, pas dans *Appareils et services*, puis installez celle-ci et redémarrez. Vos réglages et l'historique sont conservés.

## 🎛️ Carte du tableau de bord

<p align="center"><img src="panel.png" alt="Card with the alarm, floor plan, partitions and sensors" width="720"></p>

Modifiez un tableau de bord, choisissez **Ajouter une carte** et cherchez **Bentel Absoluta**, ou utilisez :

```yaml
type: custom:bentel-absoluta-card
```

Pour le plan, cliquez sur **Add your floor plan → Add images**, choisissez une image par étage, puis touchez chaque capteur et son emplacement. Le plan reste dans votre Home Assistant et seuls les utilisateurs connectés le voient.

## 🎥 Enregistrer quand l'alarme se déclenche

Dans **Paramètres → Appareils et services → Bentel Absoluta → ⚙️**, vous pouvez associer une caméra à chaque zone. Quand cette zone se déclenche, Home Assistant l'enregistre et peut envoyer la vidéo vers un dossier réseau (SMB), SFTP, FTP ou par e-mail. Vous choisissez la durée et le dossier local, `/media/bentel-absoluta` par défaut, qui doit être autorisé dans Home Assistant. Les mots de passe restent dans votre Home Assistant.

## 🎙️ Parler à la maison

Un bouton de la carte appelle la centrale. Avec la station audio **AS100**, vous pouvez écouter et parler.

**Ce qu'il faut :**

- La centrale reliée à une ligne téléphonique, ou à un adaptateur SIP enregistré comme poste de votre PBX. Les postes **PJSIP** et **chan_sip** conviennent.
- Le **répondeur** de la centrale activé.
- Le code PIN d'un utilisateur autorisé à utiliser le téléphone. Celui de l'utilisateur numéro 1 ne fonctionne pas.

| Comment appeler | Nécessite |
|---|---|
| **Depuis cette page, avec SIP Core** | L'intégration [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), Home Assistant en **HTTPS** et un poste WebRTC pour vous sur le PBX (Asterisk, Issabel ou FreePBX) |
| **Avec une autre application SIP** | Une application SIP sur le téléphone, enregistrée sur votre PBX |
| **Avec le téléphone** | Rien de plus : il appelle le numéro de la maison |

**Réglez-le** dans **Paramètres → Appareils et services → Bentel Absoluta → ⚙️ → Talk to the house**, puis rechargez la page.

**Avec SIP Core :** appuyez sur **Talk to the house**, saisissez le PIN et choisissez **Listen** (écouter) ou **Talk and listen** (parler et écouter). Le PIN n'est pas conservé.

**Avec une autre application ou le téléphone :** composez `#`, le PIN et `#`. Ensuite `1` pour écouter, `2` pour parler et écouter à la fois et `*` pour raccrocher.

- Dans SIP Core, indiquez l'adresse de votre PBX dans `pbx_server` et, sans l'application Asterisk, son adresse `wss://` dans `custom_wss_url`. Le certificat doit être valide. Pour votre poste WebRTC, PJSIP est plus simple.
- Dix PIN erronés de suite déclenchent une alerte de sabotage.
- Ne laissez pas les appels extérieurs atteindre le poste de la centrale.

## 📞 Appel par Alexa

Quand l'alarme se déclenche, un Echo de la maison peut appeler un contact pour écouter et parler, avec vidéo s'il a un écran. Réglez-le dans **Options → Call through Alexa** avec Alexa Media Player ou Alexa Devices, puis cliquez sur **Test the Alexa call**. La phrase est ce que vous diriez à voix haute dans la langue de votre Echo, comme `appelle Ana`.

Il faut Internet et Amazon, et rien ne confirme que l'appel a eu lieu : à utiliser en plus des notifications, pas à leur place. Si vous utilisez aussi CRA Receptora, configurez-le dans une seule des deux.

## 🧹 Effacer les notifications et les alarmes

**Clear notifications** vide la liste dans Home Assistant ; la centrale garde son propre historique. **Clear alarm memory**, seulement en connexion locale, demande à la centrale d'oublier les zones déclenchées. Désarmez d'abord. Aucun des deux n'arme ni ne désarme quoi que ce soit.

## 🏠 Connexion locale (sans Internet)

Si le module **ABS-IP** de la centrale est sur le même réseau que Home Assistant, le cloud n'est pas nécessaire : fermez l'application mobile et BOSS, attendez deux minutes, puis allez dans **Paramètres → Appareils et services → Bentel Absoluta → ⋮ → Reconfigurer** et saisissez son adresse IP (port **3064**). Les zones sont lues toutes les 5 secondes. Laissez l'adresse vide pour revenir au cloud.

L'application mobile et BOSS ont la priorité : l'alarme est indisponible tant qu'ils sont connectés. Les événements ne disent pas qui a armé. N'ouvrez jamais le port 3064 sur Internet : la connexion n'est pas chiffrée.

## 💡 Bon à savoir

- La centrale n'accepte qu'**une connexion à la fois**. Pendant la vue en direct, l'application mobile ne peut pas se connecter.
- Sans la vue en direct, les zones sont lues toutes les 10 minutes (2 au minimum) : une détection brève n'apparaît pas. Les alarmes, elles, arrivent toutes les 30 secondes.
- « Sans délai » apparaît comme **Nuit** dans la carte d'alarme standard de Home Assistant.
- Sans code, toute personne ayant accès à votre Home Assistant peut désarmer l'alarme. Le code ne protège pas l'exclusion de zones.
- Sabotage, batterie faible et coupure de courant ne sont pas encore distingués : seulement le nombre d'avertissements.
- Le diagnostic retire PIN, code, numéro de série et nom, mais **contient les noms de vos zones**. Vérifiez le fichier avant de le partager.

## 🙏 Crédits

- Connexion locale : protocole ITv2 de [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), licence MIT.

Basé sur le travail de **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, qui a compris comment dialoguer avec la centrale et créé l'intégration d'origine.

Licence [GPL-3.0](../LICENSE). Bentel et Absoluta sont des marques de leurs propriétaires.
