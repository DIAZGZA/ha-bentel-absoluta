# Changelog

## 0.5.0
- **Nuevo: botón «Copia de seguridad»** (pestaña Configuración): descarga la instantánea de configuración de instalador guardada, lista para volver a importarla. Nuevo endpoint `/api/backup`. Contiene datos sensibles (códigos, teléfonos): guárdala en lugar seguro. La restauración es el botón **Importar .json** de siempre.
- El add-on puede recogerse bajo el panel lateral único **«Bentel»** de la integración (su icono suelto de la barra se oculta solo al actualizar la integración; reversible).

## 0.4.1
- Corregido el enlace **`url`** del add-on: apuntaba al repositorio antiguo (`Ha_addon_BOSS_ABS_INSTALL`, ya archivado) y ahora apunta al unificado `ha-bentel-absoluta`. Resto del traslado del add-on.

## 0.4.0
- **Anular zonas (bypass) por API**: nuevo endpoint `/api/bypass` para excluir o readmitir zonas (ITv2 `074A`). Acepta `{"zone": N, "bypass": true|false}` para una zona, o `{"all_open": true, "partition": P}` para **anular de golpe todas las zonas abiertas** de una partición. Pensado para desbloquear un **armado rechazado por zonas abiertas** (`0x0900 → 0x01`) desde la CRA. Nota: cada bypass reconecta la sesión ITv2, así que con varias zonas puede tardar.

## 0.3.0
- **Bridge de conexion compartida**: el add-on es el unico dueno de la sesion ITv2 y ahora expone su API (`/api/state`, `/api/arm`, `/api/disarm`, `/api/clear`) a otros add-ons (p.ej. **CRA Receptora**) protegida con `bridge_token`. Asi se comparte UNA sola conexion con la central, sin abrir una segunda sesion.
- Nueva opcion **bridge_token** (vacia = bridge desactivado; las llamadas por ingress del panel siguen funcionando sin token).
- **icono y logo** del add-on (base *Absoluta Install* + «for Home Assistant» + DIAZGZA).

## 0.2.6
- Nueva seccion **Avisos del panel** (pestana Estado): lista los fallos/tampers activos del panel (los que impiden armar), por nombre.
- Boton **Borrar todos los avisos** (CLEAR_ALL, como la papelera de la app) ademas de borrar fallos / tampers / memoria de alarmas por separado.

## 0.2.5
- **Robustez**: si la central esta apagada, ocupada o no responde, el add-on ya **no se cae**: el panel web (Configuracion, Registros) sigue disponible y la conexion ITv2 se **reintenta sola** en segundo plano (10s..60s).

## 0.2.4
- **Forzar armado**: botones *Forzar AWAY* / *Forzar STAY* en cada particion, para armar aunque haya zonas abiertas (las anula), como la confirmacion de la app.
- Al armar/desarmar, si el panel rechaza, se muestra el **motivo** en pantalla (y, en el caso tipico 0x0900, una pista: zonas abiertas / particion no lista).

## 0.2.3
- La pestana **Configuracion** ahora muestra los **titulos de seccion en espanol**
  (Zonas, Particiones, Sistema, Comunicaciones, Usuarios, Temporizadores...) y
  traduce los nombres de campo mas habituales (el nombre tecnico original del
  panel se muestra en gris entre parentesis). El buscador funciona en espanol e
  ingles. (Los valores ya estaban en el idioma del panel.)

## 0.2.2
- **Mantenimiento** (pestana Estado): botones para **borrar la memoria de
  eventos/alarmas** del panel, y tambien **fallos** y **tampers** (ITv2
  UserActivity CLEAR_*). Con confirmacion. Endpoint `POST /api/clear`.
- Nueva pestana **Registros**: visor de los logs del add-on para depuracion
  (auto-refresco, filtro y boton de limpiar). Endpoints `GET /api/logs` y `POST
  /api/logs/clear`. Se registran los motivos de rechazo al armar/desarmar.

## 0.2.1
- Boton **Importar .json** en la pestana Configuracion: sube la instantanea
  `boss_config.json` desde el navegador y la guarda en `/data` (persistente), sin
  necesidad de copiarla a `/share` ni acceso por SSH. Endpoint `POST
  /api/config/upload` (limite de subida 16 MiB).

## 0.2.0
- Nueva pestana **Configuracion (instalador)**: muestra la configuracion
  completa del panel (zonas, particiones, salidas PGM, teclados, usuarios,
  sistema, comunicaciones, temporizadores, eventos/acciones...), agrupada por
  categoria, con buscador.
- La configuracion se toma de una **instantanea** generada en el PC con BOSS
  mediante `tools/boss_export.py` (lee la base de datos de BOSS en solo lectura)
  y copiada a `/share/boss_config.json` (o `/config/boss_config.json`).
- **Privacidad**: los valores sensibles (codigos/PIN, claves, telefonos, emails,
  IPs...) se **enmascaran** por defecto en el panel; se pueden revelar con la
  casilla "Mostrar valores sensibles". La instantanea nunca se sube al repo
  (esta en `.gitignore`).
- Nuevo endpoint `GET /api/config` (con `?reveal=1`).

> Nota: esta vista es una **instantanea** exportada de BOSS, no lectura en vivo
> del panel. La lectura/escritura de secciones en vivo por ITv2 sigue pendiente
> (ver fase 2).

## 0.1.0
- Primera version funcional (rebanada minima). Reutiliza el cliente **ITv2** de
  `ha-bentel-absoluta` para hablar con la central Bentel Absoluta por **ABS-IP
  (puerto 3064)**:
  - Conexion y sesion ITv2 con codigo de acceso.
  - Lectura en vivo de **zonas** y **particiones** (estado, etiquetas).
  - **Armar / desarmar** particiones desde el panel ingress.
- Panel web (ingress) + API REST (`/api/state`, `/api/arm`, `/api/disarm`,
  `/api/refresh`).

### Pendiente (fase 2)
- Configuracion de instalador (lectura/escritura de secciones del BOSS/DLS).
  Transporte identificado: **TCP 3062**, trama `longitud(2) + AES-ECB(16)`;
  handshake inicial en claro con token del panel. Falta derivar la clave AES.
