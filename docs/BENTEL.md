<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarma Bentel Absoluta</h1>

<p align="center">
  Controla tu alarma Bentel Absoluta desde Home Assistant<br>
  y mira en el plano de tu casa qué sensor está detectando.
</p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg?logo=homeassistantcommunitystore&logoColor=white" alt="HACS"></a>
  <a href="../CHANGELOG.md"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fmain%2Fcustom_components%2Fbentel_absoluta%2Fmanifest.json&query=%24.version&label=versi%C3%B3n&logo=homeassistant&logoColor=white&color=0b7fdc" alt="versión"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/licencia-GPL--3.0-ff8c0f" alt="licencia: GPL-3.0"></a>
</p>

<p align="center">
  <b>🇪🇸 Español</b> · <a href="BENTEL.en.md">🇬🇧 English</a> · <a href="BENTEL.fr.md">🇫🇷 Français</a> · <a href="BENTEL.it.md">🇮🇹 Italiano</a> · <a href="BENTEL.de.md">🇩🇪 Deutsch</a> · <a href="BENTEL.pt.md">🇵🇹 Português</a>
</p>

<p align="center">
  <a href="#-instalación-rápida">Instalación</a> · <a href="#️-el-panel">El panel</a> · <a href="#️-el-plano-de-tu-casa">El plano</a> · <a href="#-automatizaciones">Automatizaciones</a> · <a href="#-qué-debes-saber">Qué debes saber</a> · <a href="#-créditos">Créditos</a>
</p>

---

> [!IMPORTANT]
> Integración **no oficial**, sin relación con Bentel. Úsala como complemento: la sirena, el teclado y la app de tu central siguen siendo lo principal.

## ✨ Qué hace

| | |
|---|---|
| 🛡️ **Alarma** | Arma y desarma toda la casa o cada partición: total, parcial o sin retardo |
| 🚪 **Sensores** | Estado de cada zona, zonas en alarma y exclusión de zonas |
| 🗺️ **Plano** | Los sensores y el teclado sobre el plano de tu casa, que se encienden al detectar |
| 📡 **En directo** | Cambios al momento durante 10 minutos, cuando lo necesites |
| 📹 **Cámaras** | Al saltar la alarma las ves en vivo y puede **grabar** la cámara de la zona y enviarla |
| 🎙️ **Voz** | Llama a la central desde la tarjeta para escuchar y hablar con la casa |
| 🔔 **Avisos** | Historial de la central y automatizaciones para el móvil |
| 🔢 **Código opcional** | Para desarmar y, si quieres, también para armar |

## 🚀 Instalación rápida

Necesitas [HACS](https://hacs.xyz) y Home Assistant 2026.10 o posterior.

**1.** Pulsa el botón, descarga la integración y **reinicia Home Assistant**.

[![Abrir en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)

**2.** Cierra la app de Bentel en el móvil y pulsa este otro. Te pedirá un nombre, el **número de serie** de la central y el **PIN**: los mismos datos que usa la app.

[![Añadir la integración](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

<details>
<summary><b>Si el botón no funciona: añadir el repositorio a mano en HACS</b></summary>

1. En HACS, abre el menú **⋮ → Repositorios personalizados**.
2. Pega esta dirección y elige el tipo **Integración**:
   ```
   https://github.com/DIAZGZA/ha-bentel-absoluta
   ```
3. Busca **Bentel Absoluta**, descárgala y reinicia Home Assistant.

</details>

<details>
<summary><b>Si ya usabas la versión de CodeEcho-dev</b></summary>

1. En HACS, abre **Bentel Absoluta → ⋮ → Eliminar**. No borres la integración en *Ajustes → Dispositivos y servicios*.
2. Instala esta con el botón de arriba y reinicia.

Se conservan la configuración, las entidades y su historial.

</details>

## 🎛️ El panel

<p align="center">
  <img src="panel.png" alt="Tarjeta con el estado de la alarma, el plano, las particiones y los sensores" width="720">
</p>

La tarjeta viene incluida y encuentra sola tus zonas y particiones:

1. Abre un panel y pulsa **Editar → Añadir tarjeta**.
2. Busca **Bentel Absoluta** y guarda.

Para que ocupe toda la página, crea una vista de tipo **Panel (una sola tarjeta)** con este contenido:

```yaml
type: custom:bentel-absoluta-card
```

Antes de armar, te avisa si hay algo abierto.

<details>
<summary><b>Ver el panel en modo oscuro, con la alarma sonando</b></summary>
<p align="center"><img src="panel-oscuro.png" alt="La misma tarjeta en modo oscuro con una zona en alarma" width="720"></p>
</details>

## 🗺️ El plano de tu casa

👉 Paso a paso y con imágenes, en la **[guía del plano y las cámaras](PLANO-Y-CAMARAS.md)**.

1. En la tarjeta, pulsa **Añadir el plano de la casa → Añadir imágenes** y elige una imagen por planta (PNG, JPG, WebP o SVG). El nombre del archivo será el de la planta.
2. Toca un sensor, el **teclado** o la **sirena** en la lista y después su sitio en el plano. Puedes poner varias sirenas.
   - Con **Añadir otro sensor de Home Assistant** buscas los de otras marcas: puertas, humo, inundación, cámaras, luces, persianas o cerraduras.
3. Arrastra los que quieras mover y pulsa **Guardar**.

| Color | Significado |
|---|---|
| ⚪ Blanco | En reposo o cerrado |
| 🟠 Naranja, con destello | Detecta movimiento o está abierto |
| 🔴 Rojo, con destello | En alarma |
| Borde discontinuo | Excluido o sin datos |

Al tocar el teclado del plano puedes armar o desarmar. La sirena se pone en rojo cuando la alarma ha saltado: la central no dice si está sonando. Los sensores de otras marcas **solo se ven en el plano, no hacen saltar la alarma**.

📹 **Cámaras al saltar la alarma.** Si pones cámaras en el plano, cuando la alarma salta la tarjeta las enseña **en vivo**, arriba del todo. Primero la cámara más cercana a la zona que ha saltado y después las demás. Toca una para verla a pantalla completa.

🎥 **Grabar al saltar la alarma.** Además de verlas, Home Assistant puede **grabar** la cámara de la zona que salta y enviar el vídeo. Lo configuras en [Opciones](#️-opciones).

🔒 El plano se guarda en tu Home Assistant y solo lo ven los usuarios con la sesión iniciada. Solo un administrador puede cambiarlo.

## 🧹 Borrar avisos y alarmas

<p align="center"><img src="guia/avisos.png" alt="Lista de últimos avisos con los botones para borrar" width="720"></p>

| Botón | Qué hace | Conexión |
|---|---|---|
| **Borrar avisos** | Vacía la lista en Home Assistant. La central conserva su historial | Nube y local |
| **Borrar memoria de alarma** | Pide a la central que olvide las zonas que saltaron. Antes hay que desarmar | Solo local |

Los dos preguntan antes y no arman ni desarman nada. También están como botones del dispositivo, para usarlos en automatizaciones.

## 🔔 Automatizaciones

| | |
|---|---|
| **Aviso al móvil** cuando salta la alarma, se arma o se desarma | [![Importar](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fbentel_absoluta%2Faviso_alarma.yaml) |
| **Te has ido sin armar**: avisa y te dice qué está abierto | [![Importar](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fbentel_absoluta%2Folvido_armar.yaml) |

## ⚙️ Opciones

En **Ajustes → Dispositivos y servicios → Bentel Absoluta → ⚙️**. Hay un menú con cinco apartados. **Hablar con la casa** y **Llamar por Alexa** se explican más abajo.

**Lectura y código**

| Opción | De serie |
|---|---|
| Cada cuánto se consultan los avisos (armado, desarmado, alarma) | 30 segundos |
| Cada cuánto se leen todas las zonas | 10 minutos (mínimo, 2) |
| Código para desarmar | Ninguno |

Sin código, cualquier persona con acceso a tu Home Assistant puede desarmar la alarma. El código no protege la exclusión de zonas.

**Grabar al saltar la alarma**

Activas la grabación y asignas **una cámara a cada zona**. Cuando esa zona salta, se graba su cámara con el servicio `camera.record`. Eliges los segundos a grabar, los segundos *de antes* del disparo (si la cámara mantiene búfer) y la carpeta local (de serie `/media/bentel-absoluta`, que debe estar permitida en Home Assistant).

**Dónde enviar las grabaciones**

Puedes mandar el vídeo a varios sitios a la vez. Cada bloque es opcional: solo se usa si rellenas su dirección.

| Destino | Lo que necesita |
|---|---|
| **Carpeta local** | se guarda siempre (puedes decidir si conservar la copia tras enviarla) |
| **SMB** (carpeta de red) | servidor, recurso compartido, carpeta, usuario y contraseña |
| **SFTP / SSH** | servidor, puerto (22), carpeta, usuario y contraseña |
| **FTP** | servidor, puerto (21), carpeta, usuario, contraseña y si usa TLS |
| **Correo** | servidor SMTP, puerto (587/465), usuario, contraseña, remitente y destinatario |

Las contraseñas se guardan en la configuración de Home Assistant, nunca en el repositorio.

## 🎙️ Hablar con la casa

Un botón en la tarjeta llama a la central. Con la estación de audio **AS100** puedes escuchar y hablar.

**Qué necesitas:**

- La central conectada a una línea de teléfono, o a un adaptador SIP registrado como una extensión de tu centralita. Pueden ser extensiones **PJSIP** o **chan_sip**.
- El **contestador automático** de la central activado.
- El PIN de un usuario con permiso para usar el teléfono. El del usuario número 1 no sirve.

| Cómo llamar | Necesita |
|---|---|
| **Desde esta página, con SIP Core** | La integración [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), Home Assistant por **HTTPS** y una extensión WebRTC para ti en la centralita (Asterisk, Issabel o FreePBX) |
| **Con otra aplicación SIP** | Una aplicación SIP en el móvil, registrada en tu centralita |
| **Con el teléfono** | Nada más: llama al número de la casa |

**Configúralo** en **Ajustes → Dispositivos y servicios → Bentel Absoluta → ⚙️ → Hablar con la casa** y recarga la página.

**Con SIP Core:** pulsa **Hablar con la casa**, escribe el PIN y elige **Escuchar** o **Hablar y escuchar**. El PIN no se guarda.

**Con otra aplicación o con el teléfono:** marca `#`, el PIN y `#`. Después, `1` para escuchar, `2` para hablar y escuchar a la vez y `*` para colgar.

- En SIP Core, pon la dirección de tu centralita en `pbx_server` y, si no usas la aplicación Asterisk, su dirección `wss://` en `custom_wss_url`. El certificado tiene que ser válido. Para tu extensión WebRTC es más fácil PJSIP.
- Diez PIN equivocados seguidos disparan el aviso de sabotaje.
- No dejes que las llamadas de la calle lleguen a la extensión de la central.

## 📞 Llamar por Alexa

Cuando salta la alarma, un Echo de la casa llama a un contacto para que escuche y hable.

1. Instala **Alexa Media Player** o **Alexa Devices** en Home Assistant.
2. Abre **Ajustes → Dispositivos y servicios → Bentel Absoluta → ⚙️ → Llamar por Alexa**.
3. Elige el Echo, escribe la frase y guarda.
4. Pulsa el botón **Probar la llamada de Alexa** de la central.

**La frase** es lo que dirías en voz alta, sin «Alexa»:

| Quieres | Prueba con |
|---|---|
| Llamada de voz (probada con Alexa Media Player) | `llama a Ana` |
| Videollamada, con un Echo con pantalla | `haz una videollamada a Ana` |
| Que el contacto entre sin que nadie descuelgue | `haz drop in en Ana`, si os habéis dado permiso en la app Alexa |

**Antes:** el contacto tiene que estar en **Comunicar** de tu app Alexa y tener activadas las llamadas. Le sonará en su app Alexa. Di primero la frase en voz alta al Echo: si así no llama, tampoco lo hará desde aquí.

- Depende de internet y de Amazon, y **no hay forma de saber si la llamada se ha hecho**. Úsalo como un extra, no en lugar de los avisos del móvil.
- El Echo suena al llamar: quien esté en la casa lo oirá.
- Amazon puede dejar de permitirlo en cualquier momento.
- Si también usas la CRA Receptora, configúralo **solo en una de las dos**. Si no, llamarían las dos.

## 🏠 Conexión local (sin internet)

Si tu central tiene el módulo **ABS-IP** en la misma red que Home Assistant, puedes prescindir de la nube.

1. Reserva en el router la dirección IP del módulo, para que no cambie.
2. Cierra la app del móvil y el BOSS, y espera dos minutos.
3. **Ajustes → Dispositivos y servicios → Bentel Absoluta → ⋮ → Reconfigurar**.
4. Escribe la IP. El puerto es el **3064**, salvo que el instalador lo cambiara.

| | Nube | Local |
|---|---|---|
| Necesita internet | Sí | **No** |
| Puertas y ventanas | Cada 10 minutos | **Cada 5 segundos** |
| Dice quién ha armado | **Sí** | No |

- Para volver a la nube, entra en **Reconfigurar** y deja la IP vacía.
- La app y el BOSS tienen prioridad. Mientras estén conectados, la alarma sale «No disponible» en Home Assistant; vuelve sola uno o dos minutos después.
- **No abras nunca el puerto 3064 en el router:** la conexión no va cifrada. Por eso tampoco funciona si la central tiene activado el cifrado en ese puerto.

## 💡 Qué debes saber

- **La central solo admite una conexión.** Mientras usas **Ver en directo**, la app del móvil no puede conectarse. Se apaga solo a los 10 minutos.
- **Sin el modo en directo, una detección breve no se ve en el plano**, porque las zonas se leen cada varios minutos. Las alarmas sí llegan con los avisos.
- **«Sin retardo»** arma todo al instante, sin tiempo de salida. En la tarjeta estándar de Home Assistant aparece como **Noche**.
- Todavía no se distinguen sabotaje, batería baja ni corte de luz: solo el número de averías.
- Si el instalador añade zonas a la central, aparecen solas en la siguiente lectura.
- Sin la conexión local, usa la nube de Bentel, que no es pública ni está documentada. Puede variar según la central.

## 🆘 Ayuda

Abre una [incidencia](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) con el archivo de diagnóstico. Se quitan el PIN, el código, el número de serie y el nombre, pero **sí aparecen los nombres de tus zonas**: revísalo antes de publicarlo.

## 🙏 Créditos

- Conexión local: protocolo ITv2 de [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), licencia MIT.

Parte del trabajo de **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, que descifró la conexión con la central y creó la integración original.

Licencia [GPL-3.0](../LICENSE). Bentel y Absoluta son marcas de sus propietarios.
