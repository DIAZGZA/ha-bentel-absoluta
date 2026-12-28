<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 Manual de CRA Receptora

<b>🇪🇸 Español</b> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.en.md">🇬🇧 English</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.fr.md">🇫🇷 Français</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.it.md">🇮🇹 Italiano</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.de.md">🇩🇪 Deutsch</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.pt.md">🇵🇹 Português</a>

Tu propia central receptora de alarmas, dentro de Home Assistant.

| Quiero… | Apartado |
|---|---|
| Probarla en cinco minutos | 🚀 Empezar |
| Usar una alarma que ya tengo en Home Assistant | 🏠 Alarma de Home Assistant |
| Conectar una central por red | 🌐 Central por red |
| Conectar una central por su línea de teléfono | ☎️ Línea telefónica |
| Ver la casa o hablar con ella | 📷 Cámaras y 🎙️ Voz |
| Encender luces u otra cosa con una alarma | 📱 Avisos y automatizaciones |

> [!IMPORTANT]
> No es una central receptora homologada. Úsala como complemento: no sustituye a un servicio de seguridad contratado ni avisa a la policía.

## 🚀 Empezar

1. Inicia la aplicación y abre **CRA** en la barra lateral. Solo la ven los administradores de Home Assistant.
2. En **Abonados**, pulsa **Añadir abonado**. Un abonado es una central.
3. Elige cómo llega la señal y guarda.
4. Pulsa **Simulacro** para ver cómo se comporta.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Cola de incidencias, con datos inventados" width="760">

## 🏠 Alarma de Home Assistant

1. En **Cómo llega la señal**, elige **Por Home Assistant**.
2. Marca sus alarmas en la lista.
3. Si es una Bentel Absoluta con la integración `ha-bentel-absoluta`, marca también esa casilla. Así llegan la zona y el usuario.

El número de abonado lo inventas tú.

## 🌐 Central por red

Para centrales que envían SIA o Contact ID por Internet. Programa en la central:

| Dato | Valor |
|---|---|
| Protocolo | SIA DC-09 (también aparece como SIA-IP o SIA sobre IP) |
| Formato | SIA-DCS o ADM-CID |
| Dirección | La IP de Home Assistant |
| Puerto | 9500, TCP o UDP |
| Número de abonado | El mismo que pongas aquí |
| Clave AES | La misma que pongas aquí |
| Prueba periódica | Más corta que la supervisión del abonado |

Para AES-128, la clave es de 32 cifras hexadecimales o de 16 caracteres, según la central. La receptora reconoce las dos formas.

> [!WARNING]
> Si la central está en otra casa, usa siempre cifrado y abre en el router de Home Assistant solo el puerto 9500. Sin clave, cualquiera que conozca el número de abonado podría enviar señales falsas.

Nginx Proxy Manager no hace falta para esto.

### 🔎 Si no llega nada

Mira **Señales rechazadas** en la pestaña **Comunicaciones**:

| Qué dice | Qué hacer |
|---|---|
| Número sin dar de alta | Pulsa **Dar de alta** |
| La clave no coincide | Escríbela otra vez en los dos sitios |
| La hora no es correcta | Pon en hora la central. La hora de SIA DC-09 va en UTC |
| Llega sin cifrar | Activa el cifrado en la central o quita la clave del abonado |

Si tampoco aparece ahí, la señal no llega a Home Assistant: revisa la IP, el puerto y el router.

## 🖥️ Atender una alarma

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Gestión de una alarma, con datos inventados" width="760">

- **Monitor:** la cola de incidencias. Primero las que nadie atiende, después por prioridad (1 alarma, 2 sin comunicación, 3 avería) y, a igual prioridad, la más antigua.
- **Atender** abre la pantalla de gestión: plan de acción, contactos por orden, fotos, señales, alarmas anteriores y bitácora.
- **Bitácora:** guarda quién hizo cada cosa y a qué hora. No se puede editar.
- **Cerrar incidencia** pide el resultado y un informe. Todo queda en **Histórico**.

El plan de acción y los contactos se escriben en la ficha del abonado, uno por línea.

## 📷 Cámaras

Sirve cualquier cámara que ya funcione en Home Assistant.

1. En la ficha del abonado, abre **Cámaras y voz** y márcalas.
2. Si quieres, escribe las zonas que ve cada una. Esa saldrá la primera y en el aviso del móvil.

Con cada alarma se guardan cinco fotos por cámara en unos 20 segundos, hasta seis cámaras. Si una cámara pasa cinco minutos sin conexión, se abre una avería. No se graba vídeo.

Las fotos no entran en las copias de seguridad, para que no crezcan demasiado. Se borran con su incidencia al cumplirse los días de **Ajustes**.

## 🎙️ Voz: hablar con la casa

El botón **Hablar con la casa** llama al número que pongas en la ficha:

- **SIP, desde Home Assistant:** necesita la integración [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) conectada a tu centralita: la aplicación [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) u otra, como Issabel o FreePBX. Las extensiones pueden ser PJSIP o chan_sip. Se llama sin salir de la CRA. Si SIP Core no está cargado en la página, se abre el panel que pongas en **Ajustes** de la CRA.
- **SIP, con otra aplicación:** abre la aplicación SIP del móvil.
- **Llamada de teléfono:** para centrales con línea fija o GSM.

Si la casa tiene una Bentel Absoluta con la estación de audio AS100, la central contesta y pide un PIN. En la ventana de la llamada, escríbelo y pulsa **Escuchar** o **Hablar y escuchar**. El PIN no se guarda, y el del usuario número 1 no sirve por teléfono. Desde otro teléfono: `#`, el PIN, `#` y después `1` para escuchar o `2` para hablar y escuchar. Con otras centrales, usa el **Teclado** de la ventana.

### Que llame Alexa al saltar la alarma

Un Echo de la casa llama a un contacto para que escuche y hable. Necesita la integración [Alexa Media Player](https://github.com/alandtse/alexa_media_player) en el mismo Home Assistant que la CRA.

1. Edita el abonado y abre **Cámaras y voz**.
2. En **Llamar por Alexa al saltar la alarma**, elige un Echo **de esa casa** y escribe la frase.
3. Guarda y pulsa **Probar Alexa** en su ficha.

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
- No llama en los simulacros ni en las averías. Queda apuntado en la bitácora.
- Si también lo tienes en la integración Bentel Absoluta, configúralo **solo en una de las dos**. Si no, llamarían las dos.

## ☎️ Línea telefónica (Contact ID)

La central cree que llama por teléfono a una receptora. Un adaptador SIP convierte su línea en una llamada a Asterisk, y Asterisk se la pasa a esta aplicación. La central solo recibe el tono de conformidad cuando la señal ya está guardada.

```
Central ─ línea telefónica ─ adaptador SIP (FXS) ─ red ─ Asterisk ─ CRA Receptora
```

### Paso 1. CRA Receptora

En **Configuración → Red**, pon `4573` en el puerto de la línea telefónica y guarda. No abras ese puerto en el router.

### Paso 2. El adaptador en Asterisk

Añade a `pjsip_custom.conf`, con tu propia contraseña:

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
password=CAMBIA_ESTO
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Paso 3. El número 900

En la pestaña **Comunicaciones** de la CRA, pulsa **Copiar** y pega el texto al final de `extensions.conf`. Reinicia Asterisk.

Si ha habido una alarma y la central mantiene abierta la llamada, ese texto hace sonar la extensión 100 para que puedas hablar. Cambia `100` por la tuya.

### Paso 4. El adaptador

Usuario `200`, códec `PCMA` (G.711 A) y tonos DTMF por **RFC 2833**. No uses «In-audio»: en las pruebas se perdían dígitos.

### Paso 5. La central

Número de teléfono `900`, protocolo Contact ID y un código de cliente de cuatro cifras. Ese es el número de abonado.

### Paso 6. El abonado

Marca **Aceptar también Contact ID por la línea telefónica**.

### 🔎 Comprobarlo

Haz una prueba desde la central y mira **Comunicaciones → Línea telefónica**:

| Qué dice | Qué revisar |
|---|---|
| La central no ha enviado ningún tono | No oye el saludo o usa otro protocolo |
| Llegan tonos, pero con errores | RFC 2833 y el códec del adaptador |
| Abonado sin dar de alta | El código de la central, y que la casilla esté marcada |

Si la misma alarma llega también por Home Assistant o por red en los dos minutos siguientes, se apunta sin avisar otra vez.

> [!CAUTION]
> No abras los puertos de Asterisk en el router. Para usarlo desde fuera, conéctate con una VPN.

El adaptador, el router y Home Assistant deben estar en un SAI.

## 📡 Supervisión

Si un abonado pasa más minutos de los indicados sin enviar nada, se abre una incidencia de **Sin comunicación**. Se cierra sola cuando vuelve. Tras reiniciar la receptora hay dos minutos de margen.

## 📱 Avisos y automatizaciones

En **Ajustes** puedes poner los móviles que reciben las alarmas y las pérdidas de comunicación. Si hay cámaras, la alarma lleva la imagen del momento. Las averías no avisan al móvil.

También se lanzan dos eventos. Este ejemplo enciende una luz con cada alarma nueva:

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
<summary><b>Datos que lleva cada evento</b></summary>

- `cra_receptora_evento`: cada señal. Datos: `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` y `prueba`.
- `cra_receptora_incidencia`: cada cambio de una incidencia. Datos: `numero`, `nombre`, `tipo` (`alarma`, `averia` o `conexion`), `estado`, `texto`, `nueva` y `prueba`.

</details>

## 🧪 Fibro (en pruebas)

Fibro es un protocolo cerrado. Esto es lo que se sabe hacer con una Bentel ABS-IP sin cifrar:

| Mensaje de la central | Estado |
|---|---|
| Saludo y supervisión | ✅ Se contestan bien |
| Eventos Contact ID | ✅ Se entienden, se guardan y avisan |
| Confirmación de los eventos | 🔎 A medias: la central sabe que el paquete ha llegado, pero repite el evento y puede dar fallo de receptora |
| Mensajes cifrados | ❌ No se entienden |

Con una central real, **ninguna de las 50 respuestas que prueba la receptora ha confirmado el evento**. Mientras tanto la central repite cada evento y hace esperar a los demás: pueden llegar con **varios minutos de retraso**. Sirve para ver los eventos, no para vigilar una casa.

1. En la central, apunta la receptora a la IP de Home Assistant, puerto **3061 UDP**, protocolo Contact ID sobre Fibro, **sin encriptación** y con la supervisión activada.
2. En la central, marca **Receptora** en los eventos que quieras recibir.
3. Solo para las pruebas, desactiva en la central las opciones de **cancelar eventos del receptor** al desarmar: borran los eventos que están esperando confirmación.
4. Da de alta aquí al abonado con **el mismo número** que tiene en la central y sin clave de cifrado.

### Contestar a la central

En la pestaña **Comunicaciones**, pulsa **Empezar a escuchar** y marca **Contestar a la central**. Con cada evento, la receptora prueba varias respuestas hasta dar con la buena. Entonces aparece `evento confirmado con «…»` en el registro y en las capturas.

Si la encuentras, abre un aviso en GitHub con esa línea: servirá para todos.

El archivo de **Descargar capturas** no lleva direcciones IP, pero puede llevar el número de abonado y un identificador de la central. No lo publiques sin mirarlo.

> [!CAUTION]
> Mientras la central no reciba la confirmación correcta puede dar fallo de receptora y **negarse a armar**. No uses Fibro como única vía de aviso ni con una central que esté protegiendo algo.

## 🔒 Datos guardados

Todo queda en Home Assistant y entra en sus copias de seguridad, incluidas las claves de cifrado, las direcciones y los teléfonos de los contactos. Guarda esas copias en un lugar seguro.

### Pasar los datos a otra receptora

Sirve para cambiar de equipo, o para pasar de la aplicación del antiguo repositorio HA-CRA-Alarmas a la de ha-bentel-absoluta. Las dos tienen que estar en la versión 0.5.0 o posterior. Hazlo desde el navegador de un ordenador: la app del móvil puede no descargar el archivo.

1. En la receptora antigua, abre **Ajustes → Exportar**, pon una contraseña y descarga el archivo.
2. **Para la antigua.** Las dos usan los mismos puertos y no pueden estar en marcha a la vez.
3. Inicia la nueva, abre **Ajustes → Importar**, elige el archivo y escribe la contraseña.
4. Lee el resumen y acepta.
5. Haz un simulacro y comprueba que llegan las señales. Después puedes desinstalar la antigua y borrar el archivo.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Exportar e importar en la pestaña Ajustes" width="760">

- Si un abonado ya existe con el mismo número, **se cambia por el del archivo**. Los demás no se tocan.
- Los ajustes se sustituyen por los del archivo, salvo la escucha Fibro, que queda apagada.
- Las fotos no se pasan.
- Si exportas **sin contraseña**, el archivo no lleva las claves de cifrado y tendrás que escribirlas de nuevo. Hasta entonces, esos abonados aceptan señales sin cifrar.

> [!CAUTION]
> El archivo lleva direcciones y teléfonos. Bórralo cuando termines.

## 💬 Ayuda

Si algo falla, abre un aviso en [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) con lo que salga en la pestaña **Registro**. Quita antes claves, teléfonos, direcciones y números de abonado.

<a href="https://www.home-assistant.io"><img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/home-assistant-logomark-color-on-light.svg" alt="Home Assistant" width="48"></a>

Hecho para [Home Assistant](https://www.home-assistant.io). Proyecto no oficial: el nombre y el logotipo de Home Assistant son marcas de la Open Home Foundation.


## Integración con BOSS ABS Install (central Absoluta)

La central Bentel Absoluta solo admite **una sesión ITv2** a la vez. Para controlarla sin
chocar, la CRA **no abre su propia conexión**: usa el *bridge* del add-on **BOSS ABS Install**,
que es quien mantiene esa única sesión y la comparte.

**Cómo activarlo:**

1. En el add-on **BOSS ABS Install**, pon un valor en **`bridge_token`** (una contraseña larga a tu gusto) y reinícialo.
2. En este add-on (CRA), activa **`absoluta_bridge`** y pon el **mismo** valor en **`absoluta_token`**.
3. Deja **`absoluta_url`** vacío: la CRA localiza sola el add-on por la API del Supervisor.
   (Solo si tu instalación lo necesita, ponlo a mano, p. ej. `http://IP_DEL_ADDON:8099`.)
4. Opcional: **`absoluta_auto_borrar`** = al desarmar, borra fallos y tampers memorizados
   para que el siguiente armado no quede bloqueado por avisos antiguos.

Hecho esto aparece la pestaña **Absoluta**: estado de la central, avisos del panel con
botones para **borrarlos**, y por partición **Armar total / parcial / Forzar / Desarmar**.
