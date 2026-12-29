# Historial de cambios

## 0.11.3 · 29/12/2026

- **Panel «Bentel»: la pantalla principal nunca se queda en blanco.** Ahora los
  botones de copia de seguridad y un **sello de versión** («Bentel panel
  v0.11.3») se pintan de inmediato, y la tarjeta de la alarma se monta aparte: si
  tardara o fallara, verás el motivo en pantalla en vez de una página vacía. Esto
  también sirve para confirmar de un vistazo que el navegador ya carga la versión
  nueva (si no ves el sello, aún tienes el panel viejo en caché).
- **Pestañas CRA y ABS detrás de proxy inverso.** La sesión de *ingress* de los
  add-ons se crea ahora por **WebSocket** y se fija la cookie a mano, en lugar de
  usar la ruta REST `/api/hassio/ingress/session`, que algunos proxys no exponen
  (daba error 401 y dejaba la pestaña en blanco al acceder desde fuera de casa).

## 0.11.2 · 29/12/2026

- **Panel «Bentel»: la pestaña principal ya no sale vacía.** Dentro de un panel
  personalizado, la tarjeta no siempre recibía los registros de entidades y
  dispositivos, así que decía «No hay ninguna central configurada». Ahora el
  panel **carga esos registros y se los pasa a la tarjeta** si vinieran vacíos.
- **Los add-ons CRA/ABS se mantienen recogidos bajo «Bentel».** Al actualizar un
  add-on, el Supervisor vuelve a sacar su icono a la barra; ahora se **vuelve a
  ocultar en cada arranque** (antes se hacía una sola vez). Se puede volver a
  mostrar a mano con el interruptor «Mostrar en la barra lateral» del add-on.

## 0.11.1 · 29/12/2026

- **Quitado el aviso de «Uso obsoleto del token de la API de Supervisor».** El
  autodescubrimiento del add-on BOSS (modo bridge) y el recogido de los iconos de
  la barra ya no llaman a la API del Supervisor con `SUPERVISOR_TOKEN` (que dejará
  de funcionar en Home Assistant 2027.6): ahora usan el **cliente oficial del
  Supervisor** del propio Core (`get_supervisor_client`). Sin cambios para ti.

## 0.11.0 · 29/12/2026

- **Arreglado el panel «Bentel» que salía con las pestañas vacías:** la tarjeta de
  la pantalla principal ahora se carga aunque todavía no estuviera disponible, y
  si fallara no deja en blanco el resto del panel.
- **Pestañas CRA y ABS más robustas:** el panel localiza y embebe los add-ons por
  el proxy del Supervisor sobre WebSocket (`supervisor/api`), que funciona también
  detrás de proxy inverso, en vez de depender de la ruta REST `/api/hassio`.
- **Recogido de iconos en la barra:** solo se da por hecho cuando **todos** los
  add-ons objetivo se han ocultado; si falla alguno, se reintenta al siguiente
  arranque.
- Añadido un **README** dentro de `custom_components/bentel_absoluta/`.

## 0.10.1 · 29/12/2026

- **Cambiar de modo de conexión sin reinstalar:** la **reconfiguración** ahora deja elegir entre **nube, red de casa y bridge**, conservando entidades, plano y opciones. Así puedes pasar una central ya configurada al **modo bridge** sin perder nada.
- **Corregido** el recogido automático de los iconos de CRA/ABS bajo el panel «Bentel»: no llegaba a ocultarlos (la lista de add-ons del Supervisor no trae el campo `ingress`). Ahora funciona y solo se da por hecho cuando realmente oculta alguno.

## 0.10.0 · 29/12/2026

- **Nuevo: eliges la conexión al instalar.** Tres formas, cambiables luego sin perder nada:
  - **Nube** (serie + PIN), como hasta ahora.
  - **Red de casa** (IP de la central, ITv2 3064).
  - **A través del add-on BOSS ABS Install** (*bridge*): la integración **no abre su propia sesión** con la central; lee el estado y manda las órdenes a través del add-on, que es quien mantiene la única sesión ITv2. Así **el add-on, esta integración y la CRA Receptora funcionan a la vez**. No hace falta PIN y **el add-on se localiza solo** (solo pones su token).
- **Nuevo panel lateral único «Bentel»** con tres pestañas: **Bentel Absoluta** (principal, la alarma y el plano), **CRA** y **ABS** (los add-ons embebidos). Una sola entrada en la barra en vez de tres.
- **Migración automática:** los servidores que ya tenían las repos pasan solos a la nueva distribución al actualizar, **sin perder datos**; los iconos sueltos de CRA y ABS se recogen bajo el panel «Bentel» (reversible desde cada add-on).
- **Nuevo: copia de seguridad.** Botón en el panel para **descargar y restaurar** el plano y los ajustes (mapeo de cámaras, destinos, voz/Alexa). Contiene contraseñas: guárdala en lugar seguro.
- En modo *bridge* la cámara de la zona sigue grabándose al saltar; el registro fino de eventos lo lleva la CRA por Fibro.

## 0.9.0 · 19/12/2026

- **Nuevo: hablar con la casa.** Un botón en la tarjeta llama a la central para escuchar y hablar por la estación de audio AS100. Está en **Opciones → Hablar con la casa**.
- Llama desde la propia página con SIP Core, con otra aplicación SIP o con el teléfono. Sirve con extensiones PJSIP y chan_sip de Asterisk, Issabel o FreePBX.
- El PIN de la central se escribe en cada llamada y no se guarda.
- **En pruebas:** probado con una llamada simulada, todavía no con una central real.
- CRA Receptora 0.7.0: la misma llamada, sin salir de la receptora.

## 0.8.0 · 19/12/2026

- **Nuevo: llamar por Alexa.** Cuando salta la alarma, un Echo de la casa llama a un contacto para que pueda escuchar y hablar, con vídeo si el Echo tiene pantalla. Está en **Opciones → Llamar por Alexa**.
- **Nuevo botón «Probar la llamada de Alexa»**, para comprobarlo sin hacer saltar la alarma.
- Sirve con Alexa Media Player y con la integración oficial Alexa Devices. Llama una vez por alarma, aunque salten varias zonas.
- La llamada de voz está probada con un Echo real y Alexa Media Player. Home Assistant no puede saber si el contacto ha contestado: úsalo como un extra, no en lugar de los avisos.

## 0.7.0 · 19/12/2026

- **Nuevo: «Borrar avisos».** Vacía la lista de últimos avisos de la tarjeta. También es un botón (`button`) para tus automatizaciones. Solo los quita de Home Assistant: la central conserva su historial.
- **Nuevo: «Borrar memoria de alarma»**, con la conexión local. Pide a la central que olvide las zonas que saltaron. No funciona mientras hay una alarma en curso: antes hay que desarmar. Por la nube no está disponible.
- **Nueva guía** paso a paso: [el plano de tu vivienda y las cámaras](https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/docs/PLANO-Y-CAMARAS.md).
- **Corregido:** al vaciar el código para desarmar en Opciones, se conservaba el anterior y no se podía quitar. Fallaba desde la 0.6.0.

## 0.6.0 · 18/12/2026

- **Nuevo: grabar al saltar la alarma.** Cuando una zona entra en alarma, Home Assistant **graba la cámara** que le hayas asignado y guarda el vídeo.
- **Asignación explícita zona → cámara**, en **Opciones → Grabar al saltar la alarma**: eliges la cámara de cada zona, los segundos a grabar (y los de antes del disparo si la cámara los guarda) y la carpeta local.
- **Dónde enviar el vídeo** (en **Opciones → Dónde enviar las grabaciones**), tantos destinos como quieras a la vez: **carpeta local**, **SMB** (carpeta de red), **SFTP/SSH**, **FTP** y **correo**. Cada destino solo se usa si rellenas su dirección.
- Los envíos se hacen sin bloquear Home Assistant y cada destino avisa por separado si falla. Las contraseñas se guardan en la configuración de Home Assistant, nunca en el código.

## 0.5.0 · 18/12/2026

- **Nuevo:** cuando salta la alarma, la tarjeta enseña **en vivo las cámaras del plano**, arriba del todo. Primero la cámara más cercana a la zona que ha saltado y luego las demás. Al tocar una se abre a pantalla completa.

## 0.4.2 · 18/12/2026

- **Corregido:** en la conexión local, «Última lectura» cambiaba cada 5 segundos y llenaba el historial de Home Assistant. Ahora se actualiza una vez por minuto.
- En la conexión local ya no se avisa de cada petición de armar o desarmar, solo de su resultado. Más avisos en español.

## 0.4.1 · 18/12/2026

- **Corregido:** en la conexión local, un modo que arma solo algunas particiones podía quedarse «encendido» después de desarmar, o no distinguir qué particiones había armado.
- **Corregido:** en la conexión local, al reiniciar Home Assistant se olvidaba con qué modo se había armado la central.

## 0.4.0 · 18/12/2026

- **Nuevo: conexión local.** Home Assistant puede hablar directamente con la central por la red de casa, sin internet ni la nube de Bentel. Las puertas se leen cada 5 segundos. Se activa en **Reconfigurar**, con la dirección IP del módulo ABS-IP. Si la dejas vacía, todo sigue como hasta ahora.
- Al cambiar de una conexión a otra se conservan el plano, los sensores y las automatizaciones.
- **Nuevo:** en local, si la central no deja armar, el aviso dice qué zonas están abiertas.
- El protocolo local es obra de [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (licencia MIT).

## 0.3.1 · 18/12/2026

- **Corregido:** «código válido» (alguien ha entrado en la central) se tomaba por un **desarmado**. La alarma podía verse desarmada unos segundos estando armada, y las automatizaciones que actúan al desarmar podían dispararse. Ahora es un aviso propio: «Código introducido».
- **Corregido:** en las centrales que avisan de cada entrada, la integración volvía a leer la central una y otra vez, cada 40 segundos. Ocupaba la única conexión y la app del móvil no podía entrar.

## 0.3.0 · 16/12/2026

- **Nuevo:** sirena en el plano, en rojo cuando la alarma ha saltado. Puedes colocar varias.
- **Nuevo:** sensores de otras marcas en el plano: puertas, movimiento, humo, inundación, cámaras, luces, persianas y cerraduras. Solo se ven: no hacen saltar la alarma.
- **Nuevo:** las zonas y particiones que añada el instalador aparecen solas, sin recargar la integración.

## 0.2.0 · 16/12/2026

Primera versión de este repositorio, a partir de la 0.1.1 de [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta).

**Seguridad**

- **Corregido:** con la alarma armada, podía mostrar «desarmada» y sin zonas si el equipo llevaba menos de 10 minutos encendido o si la app del móvil estaba usando la central. Ahora espera a leerla de verdad.
- **Corregido:** al activar un modo podía desactivarse si alguien lo había cambiado antes desde la app.
- **Nuevo:** código opcional para desarmar y, si quieres, también para armar.
- **Corregido:** el archivo de diagnóstico ya no incluye el número de serie, el nombre ni el código.

**Funcionamiento**

- **Corregido:** el estado cambia en cuanto la central confirma la orden, sin esperar a la siguiente consulta.
- **Corregido:** perder la confirmación de una orden ya enviada no da error: se vuelve a leer la central.
- **Nuevo:** mensajes de error claros cuando la central está ocupada o rechaza el PIN.

**Panel y funciones nuevas**

- **Nuevo:** tarjeta con la alarma, las particiones, los modos, los sensores y los últimos avisos.
- **Nuevo:** plano de la casa con los sensores y el teclado, que se encienden al detectar.
- **Nuevo:** «Ver en directo», para que los sensores cambien al momento durante 10 minutos.
- **Nuevo:** botón para leer la central, y sensores de zonas abiertas y de última lectura.
- **Nuevo:** entidad de avisos (armada, desarmada, alarma) y dos automatizaciones listas para importar.
- **Nuevo:** traducción al español, icono y logo propios.

Necesita Home Assistant 2026.10 o posterior.
