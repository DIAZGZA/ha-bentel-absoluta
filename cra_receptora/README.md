<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 CRA Receptora

Tu propia central receptora de alarmas, dentro de Home Assistant. Recibe las señales, te avisa y te guía paso a paso hasta cerrar la incidencia.

> [!IMPORTANT]
> Es un proyecto personal, **no una central receptora homologada**. Úsalo como complemento: no sustituye a un servicio de seguridad contratado ni avisa a la policía.

## ✨ Qué hace

| | |
|---|---|
| 🚨 **Cola de alarmas** | Ordenadas por prioridad, con el tiempo que llevan esperando |
| ✅ **Plan de acción** | Los pasos que tú decidas, los contactos por orden y una bitácora con la hora de todo |
| 📷 **Cámaras** | Imagen en directo y fotos guardadas al saltar una alarma |
| 🎙️ **Voz** | Un botón para hablar con la casa, por SIP o por teléfono |
| 📡 **Supervisión** | Avisa cuando una central o una cámara dejan de comunicar |
| 📱 **Móvil** | Notificación con la imagen del momento y eventos para automatizaciones |
| 📋 **Histórico** | Todas las señales, también para Excel |
| 🧪 **Simulacros** | Para probarlo sin hacer saltar la alarma |

Nunca arma ni desarma una central.

## 🚀 Empezar

1. Pulsa **Instalar** y después **Iniciar**.
2. Activa **Mostrar en la barra lateral**.
3. Abre **CRA**, añade tu primer abonado y pulsa **Simulacro**.

Los detalles están en la pestaña **Documentación**.

## 🖥️ Cómo es

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Cola de incidencias por prioridad, abonados y últimas señales" width="760">

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Plan de acción, contactos, bitácora, fotos y señales de una alarma" width="760">

<sub>Todos los nombres, teléfonos e imágenes son inventados.</sub>

## 📡 Qué recibe

| Origen | |
|---|---|
| **Alarmas que ya están en Home Assistant** | ✅ |
| **SIA DC-09** con eventos SIA (SIA-DCS) | ✅ TCP y UDP |
| **SIA DC-09** con eventos Contact ID (ADM-CID) | ✅ TCP y UDP |
| **Cifrado AES** de 128, 192 y 256 bits | ✅ |
| **Contact ID por línea telefónica** | ✅ Con Asterisk y un adaptador SIP |
| **Fibro** (Bentel y DSC) | 🧪 En pruebas: entiende los eventos sin cifrar, pero todavía no sabe confirmarlos a la central |

> [!TIP]
> ¿Tienes una **Bentel Absoluta**? Conéctala con la integración [ha-bentel-absoluta](https://github.com/DIAZGZA/ha-bentel-absoluta) y la receptora recibirá también la zona y el usuario.

## ⚠️ Qué debes saber

- **Sin luz o sin Internet, no recibe.** Pon Home Assistant y el router en un SAI.
- **Aún no se ha probado con centrales reales.** Está comprobado con una central simulada y un Asterisk real.
- **Tus datos se quedan en tu Home Assistant.**

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/home-assistant-logomark-color-on-light.svg" alt="Home Assistant" width="40">

Hecho para [Home Assistant](https://www.home-assistant.io) · [Código y avisos en GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta) · Licencia MIT. Proyecto no oficial: el nombre y el logotipo de Home Assistant son marcas de la Open Home Foundation.
