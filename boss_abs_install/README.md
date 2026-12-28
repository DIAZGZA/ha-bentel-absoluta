<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/boss_abs_install/logo.png" alt="BOSS ABS Install for Home Assistant" width="720">

# 🔧 BOSS ABS Install

Acceso de **instalador** a una central **Bentel Absoluta** por IP (ABS-IP, protocolo **ITv2**, puerto **3064**), desde Home Assistant: ver zonas y particiones, armar/desarmar, borrar avisos y consultar la configuración de instalador.

> [!IMPORTANT]
> Es una herramienta de **instalador** para tu propia central. La central Absoluta admite **una sola sesión ITv2 a la vez**: mientras este add-on está conectado, el BOSS de PC o la app no podrán entrar (y al revés). Proyecto personal **no oficial**, sin relación con Bentel.

## ✨ Qué hace

| | |
|---|---|
| 🔌 **Conexión por IP** | ABS-IP / ITv2 (puerto 3064), sin cifrar (clave de integración a ceros) |
| 🧩 **Zonas y particiones** | Estado en vivo: abiertas, en alarma, anuladas; listo / armado |
| 🔐 **Armar / desarmar** | Total, parcial, **forzar** y desarmar, por partición |
| 🚫 **Anular zonas (bypass)** | Excluir/readmitir zonas, o anular todas las abiertas, para desbloquear un armado rechazado |
| 🧹 **Avisos del panel** | Lista de fallos/tampers y botones para borrarlos (todo / fallos / tampers / memoria) |
| 📋 **Config de instalador** | Vista de la instantánea exportada de BOSS (valores sensibles enmascarados) |
| 💾 **Copia de seguridad** | Botón para descargar la configuración guardada y volver a importarla |
| 🌉 **Bridge** | Comparte su única sesión ITv2 con otros add-ons (p. ej. **CRA Receptora**) y con la integración |

## 🚀 Empezar

1. Pulsa **Instalar** y después **Iniciar**.
2. En **Configuración**, pon la **IP de la central** y el **código** de acceso.
3. Activa **Mostrar en la barra lateral** y abre **BOSS ABS Install**.

Los detalles están en la pestaña **Documentación**.

## 🌉 Bridge: una sola sesión compartida

Como la central solo admite una conexión ITv2, este add-on es el **único dueño** de esa sesión y expone una API local protegida con `bridge_token` (`/api/state`, `/api/arm`, `/api/disarm`, `/api/bypass`, `/api/clear`). Así la **[CRA Receptora](https://github.com/DIAZGZA/ha-bentel-absoluta)** y la **integración Bentel Absoluta** (modo *bridge*) pueden ver el estado y operar la central **sin abrir una segunda sesión** — los tres a la vez. La integración lo **autodescubre** con solo el token, y lo muestra como la pestaña **ABS** del panel lateral único **«Bentel»**.

## ⚠️ Qué debes saber

- **Una sola sesión ITv2.** Cierra el BOSS de PC y la app mientras uses el add-on.
- **Armar/desarmar está detrás de `arming_enabled`.** Déjalo desactivado si solo quieres leer.
- **Tus datos se quedan en tu Home Assistant.** La instantánea de configuración puede contener datos sensibles: no se sube a GitHub.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/home-assistant-logomark-color-on-light.svg" alt="Home Assistant" width="40">

Hecho para [Home Assistant](https://www.home-assistant.io) · [Código y avisos en GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta) · Licencia GPL-3.0. Proyecto no oficial: el nombre y el logotipo de Home Assistant son marcas de la Open Home Foundation.
