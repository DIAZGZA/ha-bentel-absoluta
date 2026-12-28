# BOSS ABS Install

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/boss_abs_install/logo.png" alt="BOSS ABS Install for Home Assistant" width="720">

Acceso a una central **Bentel Absoluta** por IP (ABS-IP, protocolo **ITv2**,
puerto **3064**): lectura de **zonas** y **particiones**, **armado/desarmado**, y
una vista de la **configuracion de instalador** (instantanea exportada de BOSS),
desde un panel web.

El panel tiene dos pestanas:

- **Estado**: zonas y particiones en vivo (ITv2), con botones de armar/desarmar.
- **Configuracion**: la configuracion completa del panel (zonas, particiones,
  salidas, usuarios, sistema, comunicaciones...), agrupada por categoria y con
  buscador. Se nutre de una **instantanea** exportada de BOSS (ver abajo).

## Requisitos en la central

- El modulo **ABS-IP** debe tener habilitada la **integracion ITv2** (System
  Integration) y ser accesible por IP desde Home Assistant.
- Un **codigo de acceso** valido para iniciar sesion.

### Donde se habilita la integracion ITv2 (System Integration)

En **BOSS**, abriendo el panel, en el menu de la izquierda ve a **IP** y baja
hasta el apartado **Interactive Options**:

| Ajuste | Valor | Para que |
|---|---|---|
| **System Integration Incoming Port** | `3064` | Puerto ITv2 que usa este add-on (`panel_port`). |
| **System Integration Encryption Key** | `0000...0` (32 ceros) | Con la clave por defecto (ceros) el canal ITv2 va **sin cifrar**, que es lo que este add-on necesita. |
| Local BOSS Incoming Port | `3062` | Puerto del BOSS/DLS (otro canal, **no** lo usa el add-on). |

> Tambien existe el menu equivalente en la programacion del **modulo IP** desde
> teclado de instalador. Si cambias el *System Integration Incoming Port*, pon el
> mismo valor en la opcion `panel_port` del add-on.

## Configuracion

| Opcion | Descripcion |
|---|---|
| `panel_host` | IP de la central (modulo ABS-IP). |
| `panel_port` | Puerto ITv2 (por defecto `3064`). |
| `access_code` | Codigo de acceso para la sesion. |
| `poll_seconds` | Cada cuanto se sondea el estado (1–60 s). |
| `arming_enabled` | Permitir armar/desarmar desde el panel. |
| `log_level` | Nivel de log. |

## Vista de configuracion de instalador (instantanea de BOSS)

La pestana **Configuracion** muestra el programado del panel. Como todavia no se
lee en vivo, se genera una **instantanea** desde la base de datos de tu BOSS:

1. En el PC donde tengas **BOSS** instalado, con el panel ya leido/guardado,
   ejecuta:

   ```
   python tools/boss_export.py "C:\Program Files\Bentel\BOSS\Database\SQLite\dlspronet.db" "NombreCuenta" boss_config.json
   ```

   (sustituye `NombreCuenta` por el nombre de la cuenta del panel en BOSS). La
   base de datos se abre en **solo lectura**.

2. Copia el `boss_config.json` resultante a la carpeta **`/share`** de Home
   Assistant (tambien vale `/config`). El add-on la detecta automaticamente.

3. Abre la pestana **Configuracion**. Para actualizarla, vuelve a exportar y
   sustituye el fichero.

### Privacidad

El `boss_config.json` contiene la configuracion **real** del panel, con datos
**sensibles** (codigos/PIN, claves de cifrado, telefonos, emails, IPs...). El
add-on los **enmascara** por defecto; puedes revelarlos con la casilla *Mostrar
valores sensibles*. **No subas** esa instantanea a ningun repositorio ni la
compartas; en este proyecto esta excluida por `.gitignore`.

## Copia de seguridad

En la pestana **Configuracion**, el boton **💾 Copia de seguridad** descarga la
instantanea de configuracion guardada (el `boss_config.json` actual), lista para
volver a importarla con **Importar .json**. Contiene datos **sensibles**
(codigos, telefonos): guardala en lugar seguro.

## Panel unico «Bentel»

Si usas tambien la integracion **Bentel Absoluta** (0.10.0 o posterior), este
add-on aparece como la pestana **ABS** dentro del panel lateral unico **«Bentel»**,
junto con la CRA y la propia integracion. La integracion puede ademas leer la
central **a traves de este add-on** (modo *bridge*): asi el add-on, la integracion
y la CRA funcionan a la vez sin pelearse por la unica sesion ITv2. Solo tienes que
poner un **`bridge_token`** aqui y elegir el modo *bridge* al anadir la integracion.

## Creditos

El cliente ITv2 reutiliza el trabajo del proyecto
[`ha-bentel-absoluta`](https://github.com/DIAZGZA/ha-bentel-absoluta) (DIAZGZA).

> Pensado para gestionar tus **propias** centrales. El repositorio no contiene
> ni distribuye software ni binarios del fabricante.


## Bridge: compartir la conexión con otros add-ons

La central Absoluta solo admite **una sesión ITv2** a la vez. Este add-on es el dueño de
esa sesión y puede **compartirla** con otros add-ons (por ejemplo **CRA Receptora**) a
través de su API, en vez de que cada uno abra su propia conexión (que chocaría).

- Pon un valor en la opción **`bridge_token`** (una contraseña larga) y reinicia.
- El otro add-on debe enviar ese mismo token en la cabecera `X-Bridge-Token` para usar la
  API (`/api/state`, `/api/arm`, `/api/disarm`, `/api/clear`).
- Con `bridge_token` vacío, el bridge queda **desactivado** (el panel por ingress sigue
  funcionando sin token).

El panel de la CRA Receptora localiza este add-on solo (por la API del Supervisor); solo
tienes que poner el **mismo token** en los dos.
