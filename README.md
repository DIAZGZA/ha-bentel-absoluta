<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarmas para Home Assistant</h1>

<p align="center">
  Dos proyectos en un solo repositorio:<br>
  <b>controla tu alarma Bentel Absoluta</b> y <b>monta tu propia central receptora</b>.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fmain%2Fcustom_components%2Fbentel_absoluta%2Fmanifest.json&query=%24.version&label=Bentel%20Absoluta&logo=homeassistant&logoColor=white&color=0b7fdc" alt="versión de Bentel Absoluta"></a>
  <a href="cra_receptora/CHANGELOG.md"><img src="https://img.shields.io/badge/dynamic/yaml?url=https%3A%2F%2Fraw.githubusercontent.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fmain%2Fcra_receptora%2Fconfig.yaml&query=%24.version&label=CRA%20Receptora&logo=homeassistant&logoColor=white&color=ff8c0f" alt="versión de CRA Receptora"></a>
  <a href="boss_abs_install/CHANGELOG.md"><img src="https://img.shields.io/badge/dynamic/yaml?url=https%3A%2F%2Fraw.githubusercontent.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fmain%2Fboss_abs_install%2Fconfig.yaml&query=%24.version&label=BOSS%20ABS%20Install&logo=homeassistant&logoColor=white&color=152ea9" alt="versión de BOSS ABS Install"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg?logo=homeassistantcommunitystore&logoColor=white" alt="HACS"></a>
</p>

<p align="center">
  <b>🇪🇸 Español</b> · <a href="README.en.md">🇬🇧 English</a> · <a href="README.fr.md">🇫🇷 Français</a> · <a href="README.it.md">🇮🇹 Italiano</a> · <a href="README.de.md">🇩🇪 Deutsch</a> · <a href="README.pt.md">🇵🇹 Português</a>
</p>

<p align="center">
  <a href="#-cuál-necesito">Cuál necesito</a> · <a href="#️-bentel-absoluta">Bentel Absoluta</a> · <a href="#-cra-receptora">CRA Receptora</a> · <a href="#-boss-abs-install">BOSS ABS Install</a> · <a href="#-usarlos-juntos">Juntos</a> · <a href="#-qué-debes-saber">Qué debes saber</a> · <a href="#-créditos-y-licencias">Créditos</a>
</p>

---

> [!IMPORTANT]
> Proyectos **no oficiales**, sin relación con Bentel. Úsalos como complemento: la sirena, el teclado y la app de tu central siguen siendo lo principal. La CRA **no es una central receptora homologada** ni avisa a la policía.

## 🧭 Cuál necesito

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora | 🔧 BOSS ABS Install |
|---|---|---|---|
| **Para qué sirve** | Armar, desarmar y ver tu alarma Bentel | Recibir y gestionar los avisos de una o varias alarmas | Ver la configuración de instalador y controlar/limpiar avisos de una Absoluta por IP |
| **Con qué alarmas** | Solo Bentel Absoluta | Las que ya estén en Home Assistant y las que envíen SIA DC-09 o Contact ID | Solo Bentel Absoluta (módulo ABS-IP, ITv2) |
| **Qué es** | Integración, se instala con HACS | Aplicación (antes «complemento») | Aplicación (add-on de HA OS) |
| **Qué necesitas** | HACS y Home Assistant 2026.10 o posterior | Home Assistant OS | Home Assistant OS |
| **Carpeta** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) | [`boss_abs_install`](boss_abs_install) |
| **Manual** | [Abrir](docs/BENTEL.md) · [Plano y cámaras](docs/PLANO-Y-CAMARAS.md) | [Abrir](cra_receptora/DOCS.md) | [Abrir](boss_abs_install/DOCS.md) |
| **Instalar** | [![Abrir en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Instalar CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) | [![Instalar BOSS ABS Install](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_boss_abs_install&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

Son independientes: puedes instalar solo uno.

## 🛡️ Bentel Absoluta

<p align="center">
  <img src="docs/panel.png" alt="Tarjeta con el estado de la alarma, el plano, las particiones y los sensores" width="680">
</p>

**Úsala para:**

- Armar y desarmar toda la casa o cada partición: total, parcial o sin retardo.
- Ver en el plano de tu casa qué sensor está detectando.
- Ver las cámaras en vivo cuando salta la alarma, grabar la de esa zona y enviar el vídeo.
- Recibir avisos en el móvil y crear automatizaciones.
- Conectar con la central por la red de casa, sin internet, si tiene el módulo ABS-IP.

### 🚀 Instalación rápida

**1.** Pulsa el botón, descarga la integración y **reinicia Home Assistant**.

[![Abrir en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)

**2.** Cierra la app de Bentel en el móvil y pulsa este otro. Te pedirá el **número de serie** de la central y el **PIN**, los mismos que usa la app.

[![Añadir la integración](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

<details>
<summary><b>Si el botón no funciona</b></summary>

1. En HACS, abre el menú **⋮ → Repositorios personalizados**.
2. Pega esta dirección y elige el tipo **Integración**:
   ```
   https://github.com/DIAZGZA/ha-bentel-absoluta
   ```
3. Busca **Bentel Absoluta**, descárgala y reinicia Home Assistant.

</details>

🗺️ **[Guía: poner el plano de tu vivienda y las cámaras](docs/PLANO-Y-CAMARAS.md)**, paso a paso y con imágenes.

📖 Las grabaciones, la conexión local y las automatizaciones están en el **[manual de Bentel Absoluta](docs/BENTEL.md)**.

## 🚨 CRA Receptora

<p align="center">
  <img src="docs/cra/monitor.png" alt="Cola de incidencias por prioridad, abonados y últimas señales" width="760">
</p>

**Úsala para:**

- Tener en una sola pantalla las alarmas de varias casas, ordenadas por prioridad.
- Seguir un plan de acción con contactos y una bitácora con la hora de todo.
- Ver las cámaras y guardar fotos del momento en que salta una alarma.
- Saber cuándo una central o una cámara deja de comunicar.
- Hablar con la casa, por SIP o por teléfono.
- Hacer simulacros sin que salte la alarma.

Nunca arma ni desarma una central.

| Qué recibe | |
|---|---|
| Alarmas que ya están en Home Assistant | ✅ |
| SIA DC-09, con eventos SIA o Contact ID y cifrado AES | ✅ |
| Contact ID por línea telefónica | ✅ Con Asterisk y un adaptador SIP |
| Fibro (Bentel y DSC) | 🧪 En pruebas: lee los eventos, pero no sabe confirmarlos a la central |

### 🚀 Instalación rápida

**1.** Pulsa el botón, acepta añadir el repositorio y pulsa **Instalar**.

[![Instalar CRA Receptora en mi Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta)

**2.** Pulsa **Iniciar** y activa **Mostrar en la barra lateral**.

**3.** Abre **CRA**, añade tu primer abonado y pulsa **Simulacro**.

<details>
<summary><b>Si el botón no funciona</b></summary>

1. Abre **Ajustes → Aplicaciones → Tienda de aplicaciones**.
2. En el menú **⋮ → Repositorios**, pega esta dirección:
   ```
   https://github.com/DIAZGZA/ha-bentel-absoluta
   ```
3. Busca **CRA Receptora** e instálala.

</details>

<details>
<summary><b>Si ya la tenías desde el repositorio HA-CRA-Alarmas</b></summary>

La que tienes sigue funcionando, pero las versiones nuevas saldrán aquí. Home Assistant las trata como dos aplicaciones distintas:

- Los datos no pasan solos: usa **Ajustes → Exportar** en la anterior e **Importar** en la nueva. [Cómo se hace](cra_receptora/DOCS.md#pasar-los-datos-a-otra-receptora). Las dos necesitan la versión 0.5.0 o posterior.
- Para la anterior antes de iniciar la nueva, porque usan los mismos puertos.
- No desinstales la anterior hasta comprobar que la nueva recibe las señales.

</details>

<details>
<summary><b>Ver la gestión de una alarma y la versión para móvil</b></summary>
<p align="center"><img src="docs/cra/gestion.png" alt="Plan de acción, contactos, bitácora, fotos y señales de una alarma" width="760"></p>
<p align="center"><img src="docs/cra/movil.png" alt="Monitor y gestión de una alarma en el móvil" width="560"></p>
</details>

📖 Cómo programar la central, las cámaras y la voz está en el **[manual de CRA Receptora](cra_receptora/DOCS.md)**.

## 🔧 BOSS ABS Install

Add-on de Home Assistant OS para una central **Bentel Absoluta por IP** (módulo **ABS-IP**, protocolo **ITv2**, sin cifrado). Desde su panel web puedes:

- Ver **zonas y particiones** y **armar / desarmar** (incluido **forzar**).
- Ver los **avisos del panel** (fallos, tampers…) y **borrarlos** (lo que suele desbloquear el armado).
- Ver la **configuración de instalador** como una instantánea legible exportada de BOSS (con los datos sensibles ocultos).
- Un **visor de registros** para depurar.

Es el **dueño de la única sesión ITv2** de la central y puede **compartirla** con otros add-ons (ver abajo).

[![Instalar BOSS ABS Install en mi Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_boss_abs_install&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta)

📖 Detalles en el **[manual de BOSS ABS Install](boss_abs_install/DOCS.md)**.

## 🔗 Usarlos juntos

Con una Bentel Absoluta, instala los dos: la integración lee la central y la CRA recibe de ella la alarma, la zona y el usuario. Y con **BOSS ABS Install** la CRA puede, además, **controlar la central compartiendo su única sesión ITv2** (bridge): pon el mismo token en los dos y activa `absoluta_bridge` en la CRA.

```mermaid
flowchart LR
  B["🛡️ Central Bentel"] --> I["Integración<br>Bentel Absoluta"]
  I --> H["🏠 Panel, plano<br>y automatizaciones"]
  I --> R["🚨 CRA Receptora"]
  O["Otras alarmas<br>de Home Assistant"] --> R
  S["Centrales con<br>SIA DC-09 o Contact ID"] --> R
  R --> M["🖥️ Gestión y<br>aviso al móvil"]
  A["🔧 BOSS ABS Install<br>(sesión ITv2)"] -. bridge .-> R
  B --> A
```

### 🧩 Cómo se conecta la integración (eliges al instalar)

La central **solo admite una sesión ITv2 a la vez**, así que al añadir la integración eliges cómo lee la central. Puedes cambiarlo luego sin perder nada:

| Modo | Qué pide | ¿La sesión ITv2? | ¿A la vez con el add-on? |
|---|---|---|---|
| **Nube** | Serie + PIN | Nadie la ocupa | ✅ Sí |
| **Red de casa** | IP de la central + PIN | La integración | ❌ BOSS a demanda |
| **Bridge (BOSS)** | Token del add-on (se **autodescubre**) | El add-on, compartida | ✅ Sí |

Con el modo **bridge**, el add-on, la integración y la CRA funcionan **a la vez**: el add-on mantiene la sesión y la integración la lee. La cámara de la zona se sigue grabando al saltar; el registro fino de eventos lo lleva la CRA por Fibro.

### 🧭 Un solo panel «Bentel»

La integración añade **una sola entrada «Bentel»** en la barra lateral con tres pestañas: **Bentel Absoluta** (principal, la alarma y el plano), **CRA** y **ABS** (los add-ons embebidos). Así la barra no se llena con tres iconos: al actualizar, los de CRA y ABS se recogen bajo «Bentel» de forma automática y **sin perder datos** (reversible desde cada add-on).

### 💾 Copias de seguridad

- **Integración:** botón en el panel «Bentel» para **descargar y restaurar** el plano y los ajustes (cámaras, destinos, voz/Alexa).
- **BOSS ABS Install:** botón **Copia de seguridad** (pestaña Configuración) que descarga la instantánea de configuración de instalador.
- **CRA Receptora:** export/import de abonados e histórico, con contraseña opcional.

Todas contienen datos sensibles (códigos, contraseñas): guárdalas en lugar seguro.

## 💡 Qué debes saber

- **Sin luz o sin red no hay avisos.** Pon Home Assistant y el router en un SAI.
- **La central Bentel solo admite una conexión a la vez.** Mientras la usa la app del móvil, Home Assistant espera, y al revés.
- **La CRA no se ha probado con centrales reales por SIA DC-09 ni por teléfono**, solo con una central simulada y un Asterisk real.
- **Cada proyecto tiene su propia versión.** Las [versiones publicadas](https://github.com/DIAZGZA/ha-bentel-absoluta/releases) son las de la integración; los cambios de la CRA están en [su historial](cra_receptora/CHANGELOG.md).

## 🆘 Ayuda

Abre una [incidencia](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) y di cuál de los dos usas. Quita antes claves, teléfonos, direcciones, números de abonado y nombres de zonas.

<sub>Todos los nombres, teléfonos e imágenes de estas páginas son inventados.</sub>

## 🙏 Créditos y licencias

| Proyecto | Licencia | Basado en |
|---|---|---|
| Bentel Absoluta | [GPL-3.0](LICENSE) | [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta), que descifró la conexión con la central y creó la integración original. Conexión local: protocolo ITv2 de [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT) |
| CRA Receptora | [MIT](cra_receptora/LICENSE) | Proyecto propio |
| BOSS ABS Install | [GPL-3.0](boss_abs_install/LICENSE) | Proyecto propio. Conexión local: protocolo ITv2 de [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT) |

Bentel, Absoluta, DSC y Home Assistant son marcas de sus propietarios.
