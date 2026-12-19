<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarmes pour Home Assistant</h1>

<p align="center">
  Deux projets dans un seul dépôt :<br>
  <b>pilotez votre alarme Bentel Absoluta</b> et <b>créez votre propre centre de télésurveillance</b>.
</p>

<p align="center">
  <a href="README.md">🇪🇸 Español</a> · <a href="README.en.md">🇬🇧 English</a> · <b>🇫🇷 Français</b> · <a href="README.it.md">🇮🇹 Italiano</a> · <a href="README.de.md">🇩🇪 Deutsch</a> · <a href="README.pt.md">🇵🇹 Português</a>
</p>

> [!IMPORTANT]
> Projets **non officiels**, sans lien avec Bentel. Utilisez-les en complément : la sirène, le clavier et l'application de votre centrale restent l'essentiel. CRA Receptora **n'est pas un centre de télésurveillance certifié** et n'appelle pas la police.

## 🧭 Lequel choisir ?

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora |
|---|---|---|
| **À quoi ça sert** | Armer, désarmer et surveiller votre alarme Bentel | Recevoir et traiter les signaux d'une ou plusieurs alarmes |
| **Quelles alarmes** | Uniquement Bentel Absoluta | Celles déjà présentes dans Home Assistant, ou qui envoient SIA DC-09 ou Contact ID |
| **Ce que c'est** | Intégration, installée avec HACS | Application (anciennement « module complémentaire ») |
| **Il vous faut** | HACS et Home Assistant 2026.10 ou plus récent | Home Assistant OS |
| **Dossier** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) |
| **Manual** | [Ouvrir](docs/BENTEL.fr.md) | [Ouvrir](cra_receptora/DOCS.fr.md) |
| **Installer** | [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Install CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

Ils sont indépendants : vous pouvez n'en installer qu'un.

## 🛡️ Bentel Absoluta

1. Appuyez sur le bouton HACS ci-dessus, téléchargez l'intégration et **redémarrez Home Assistant**.
2. Fermez l'application mobile Bentel et ajoutez l'intégration avec le **numéro de série** et le **code PIN** de votre centrale.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

Le plan de la maison, la connexion locale et la carte du tableau de bord sont expliqués dans le [manuel](docs/BENTEL.fr.md).

## 🚨 CRA Receptora

Une file d'alarmes par priorité avec plan d'action, contacts, caméras, voix et supervision. Elle n'arme ni ne désarme jamais une centrale.

1. Appuyez sur le bouton d'installation ci-dessus, acceptez le dépôt et appuyez sur **Installer**.
2. Appuyez sur **Démarrer** et activez **Afficher dans la barre latérale**.
3. Ouvrez **CRA**, ajoutez votre premier abonné et lancez un exercice (**Simulacro**). L'écran est en espagnol.

**Déjà installée depuis HA-CRA-Alarmas ?** Elle continue de fonctionner, mais les nouvelles versions paraîtront ici. Home Assistant les considère comme deux applications différentes : transférez vos données avec **Ajustes → Exportar / Importar** (version 0.5.0 ou plus dans les deux). Elles utilisent les mêmes ports : arrêtez l'ancienne avant de démarrer la nouvelle.

La réception SIA DC-09 et par ligne téléphonique n'a été testée qu'avec une centrale simulée et un Asterisk réel. Fibro est expérimental : les événements sont lus, mais ne peuvent pas être confirmés à la centrale.

## 🔗 Utiliser les deux

Avec une Bentel Absoluta, installez les deux : l'intégration lit la centrale et CRA Receptora en reçoit l'alarme, la zone et l'utilisateur.

## 🙏 Crédits et licences

- **Bentel Absoluta:** [GPL-3.0](LICENSE). Basé sur le travail de [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta). Connexion locale : protocole ITv2 de [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT).
- **CRA Receptora:** [MIT](cra_receptora/LICENSE).

Bentel, Absoluta, DSC et Home Assistant sont des marques de leurs propriétaires.
