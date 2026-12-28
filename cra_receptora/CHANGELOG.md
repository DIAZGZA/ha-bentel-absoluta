# Cambios

## 0.9.0

- **Zonas abiertas en la pestaña Absoluta**: nueva sección que lista las zonas **abiertas** (las que impiden armar) y las **anuladas**, con botones para **Anular** una zona, **Anular zonas abiertas** (todas de golpe) y **Readmitir**. Resuelve el armado rechazado `0x0900 → 0x01` sin salir de la CRA (alternativa a «Forzar total»). Usa el nuevo `/api/bypass` del add-on BOSS ABS Install (requiere BOSS ≥ 0.4.0). Como cada bypass reconecta la central, estas llamadas usan un *timeout* amplio.

## 0.8.1

- **Bridge robusto sin configurar nada**: la CRA encuentra el add-on BOSS por su **hostname DNS** (derivado del suyo), sin usar la API del Supervisor (que devolvia 403 con `hassio_api` sin rol). Ya no hace falta rellenar `absoluta_url` si ambos estan en el mismo repositorio.

## 0.8.0

- **Nuevo: integración con el add-on BOSS ABS Install (sesión ITv2 compartida).** La central Absoluta solo admite una conexión ITv2 a la vez, así que la CRA **no abre otra**: usa el *bridge* del add-on BOSS ABS Install, que es quien mantiene esa única sesión.
- Pestaña **Absoluta** (aparece solo si activas el bridge): estado de la central, **avisos del panel** con botones para **borrar todos / fallos / tampers**, y por partición **Armar total / parcial / Forzar / Desarmar**; además un enlace para abrir el panel de BOSS.
- **Auto-borrar avisos** (opcional): al desarmar, pide al panel borrar fallos y tampers para que el siguiente armado no quede bloqueado por avisos antiguos.
- Opciones nuevas: `absoluta_bridge`, `absoluta_token` (debe coincidir con `bridge_token` del add-on BOSS), `absoluta_url` (opcional; si se deja vacío, localiza el add-on solo) y `absoluta_auto_borrar`.

## 0.7.0

- **Nuevo: hablar con la casa sin salir de la receptora.** Con SIP Core, la llamada se abre en una ventana con teclado. Antes se abría otro panel.
- Si el abonado es una Bentel Absoluta, la ventana pide el PIN y tiene los botones **Escuchar** y **Hablar y escuchar**. El PIN no se guarda.
- Sirve con extensiones PJSIP y chan_sip de Asterisk, Issabel o FreePBX.
- **En pruebas:** probado con una llamada simulada, todavía no con una central real.

## 0.6.0

- **Nuevo: llamar por Alexa al saltar la alarma.** En la ficha de cada abonado, en **Cámaras y voz**, eliges el Echo de esa casa y la frase, por ejemplo «llama a Ana». Necesita Alexa Media Player.
- **Probar Alexa**, en la ficha, hace la llamada sin una alarma. Los simulacros no llaman.
- Queda apuntado en la bitácora de la incidencia.
- La llamada de voz está probada con un Echo real y Alexa Media Player. La receptora no puede saber si el contacto ha contestado: úsalo como un extra, no en lugar de los avisos.

## 0.5.0

- **Nuevo: exportar e importar los datos**, en **Ajustes**. Pasa a otra receptora los abonados, con sus contactos, cámaras y claves, los ajustes y, si quieres, el histórico. Las fotos no se incluyen.
- El archivo va cifrado con la contraseña que elijas. Sin contraseña, no lleva las claves de cifrado.
- Antes de importar te dice qué va a cambiar, y puedes repetirlo sin duplicar nada.

## 0.4.3

- Bentel Absoluta: **un código válido ya no se apunta como desarmado**. Sale como «Acceso de usuario» y no cambia el estado de la alarma.
- Los accesos seguidos de la misma persona se apuntan una sola vez, porque Home Assistant entra en la central cada pocos minutos para leerla.
- Conviene actualizar también la integración [ha-bentel-absoluta](https://github.com/DIAZGZA/ha-bentel-absoluta) a la 0.3.1.

## 0.4.2

- Arreglo: un evento Fibro que la central vuelve a mandar pasados 30 segundos ya no sale dos veces en el Monitor.
- Documentación: resultado de las pruebas con una central real. Los eventos llegan y se leen bien, pero ninguna de las 50 respuestas confirma el evento, y por eso llegan con minutos de retraso.

## 0.4.1

- Fibro: descubierto que la confirmación de un evento tiene **dos partes**. La primera, «el paquete ha llegado», es `10 31` y ya funciona. Falta la segunda, «el evento está anotado».
- Fibro: con cada evento se envía siempre la primera parte y se buscan detrás las formas posibles de la segunda.
- Arreglo: la 0.4.0 daba por confirmado un evento cuando solo se había aceptado el paquete, y la central seguía repitiéndolo.
- Una respuesta solo se da por buena cuando la central deja de repetir **dos eventos** seguidos.

## 0.4.0

- Fibro: **la receptora ya entiende los eventos** Contact ID que llegan sin cifrar. Armados, desarmados, alarmas y averías salen en el Monitor con su partición, zona y usuario, y las alarmas abren incidencia y avisan como las demás.
- Fibro: cualquier mensaje de la central cuenta como comunicación del abonado, así que deja de salir «Sin comunicación» mientras hay supervisión.
- Fibro: contesta bien al saludo y a la supervisión de una Bentel ABS-IP, comprobado con una central real.
- Fibro: **falta la confirmación de los eventos**. La central repite cada uno cuatro veces y puede dar fallo de receptora. La receptora busca sola la respuesta correcta y, cuando la encuentra, lo dice en el registro y la sigue usando.
- Un evento solo se contesta después de guardarlo. Si el abonado no está dado de alta, o tiene clave y llega sin cifrar, no se contesta.
- Desaparece la lista **Qué respuesta**: ya no hace falta elegir.
- Arreglo: el registro ya no se llena de «Mensaje descartado: not DC-09» con cada mensaje Fibro.
- Escucha Fibro: cuando no hay capturas lo dice, en vez de esconder sin más el botón de descargar.

## 0.3.3

- Fibro: **encontrada la respuesta al saludo**. Una Bentel ABS-IP deja de repetirlo y pasa al mensaje siguiente.
- Probar respuestas sigue ahora la conversación: contesta a cada mensaje según la regla descubierta y, si la central repite uno posterior al saludo, prueba otras formas de la misma respuesta. Se puede seguir eligiendo una sola.
- Avisa una sola vez por cada tipo de mensaje nuevo.

## 0.3.2

- Arreglo: las respuestas Fibro de prueba salían con la suma de control mal, salvo la copia exacta del paquete y las que no llevaban cabecera. Ya se conoce cómo se calcula y todas salen bien.
- 50 respuestas de prueba nuevas, que sustituyen a las 11 anteriores.
- Se guardan las últimas 4000 capturas, en vez de 1000.

## 0.3.1

- Probar respuestas Fibro: se puede elegir **una sola respuesta** para probarla sola, en vez de todas en rotación.
- Detecta también cuando la central **se calla** más de 2 minutos o **vuelve a empezar** su contador después de una respuesta, no solo cuando cambia lo que envía.

## 0.3.0

- Escucha Fibro: nueva casilla **Probar respuestas** (experimento). Contesta a cada paquete de la central con una respuesta distinta, la apunta en las capturas y avisa si la central cambia lo que envía. Sirve para averiguar qué respuesta espera una central Bentel o DSC.
- El archivo de capturas marca lo que sale de la receptora, entre corchetes.

## 0.2.0

- Panel web nuevo, con el esquema de una central receptora: cola por prioridad, pantalla de gestión, plan de acción, contactos, bitácora e histórico de incidencias.
- Cámaras de Home Assistant: imagen en directo, fotos al saltar una alarma, foto en el aviso del móvil y avería si una se desconecta.
- Botón para hablar con la casa por SIP o por teléfono.
- Contact ID por línea telefónica, a través de Asterisk.

## 0.1.0

- Primera versión.
- Recibe SIA DC-09 (SIA y Contact ID) por TCP y UDP, con o sin AES de 128, 192 o 256 bits.
- Recibe las alarmas que ya están en Home Assistant, con detalle de zona y usuario para Bentel Absoluta.
- Panel web con incidencias, sucesos, abonados, supervisión y simulacros.
- Escucha de Fibro para estudiar el protocolo. Todavía no lo interpreta.
