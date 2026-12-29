<p align="center">
  <img src="brand/logo.png" alt="Bentel Absoluta para Home Assistant" width="320">
</p>

# Bentel Absoluta — integración para Home Assistant

Integración personalizada (HACS) para centrales **Bentel Absoluta / Absoluta Plus**.
Esta carpeta es el componente en sí; la documentación completa, capturas y las
traducciones (EN/FR/IT/DE/PT) están en la **raíz del repositorio**:

➡️ **[README del repositorio](../../README.md)** · [CHANGELOG](../../CHANGELOG.md)

## Qué hace

- Panel de alarma por particiones y zonas, con armado total / parcial / sin
  retardo y anulación (bypass) de zonas.
- Sensores de estado, averías, acceso remoto del instalador y memoria de alarma.
- Grabación de la cámara de la zona que salta y envío por local/SMB/SFTP/FTP/correo.
- Un único panel lateral **«Bentel»** con tres pestañas: **Bentel Absoluta**
  (principal), **CRA** y **ABS** (los add-ons se recogen ahí solos).
- Botón de **copia de seguridad / restauración** del plano y los ajustes.

## Tres formas de conectar (elegibles al instalar y reconfigurables)

| Modo | Cómo | Cuándo |
|------|------|--------|
| **Nube** | Serie + PIN, por los servidores de Bentel | Sin IP fija ni ABS-IP accesible |
| **Red de casa** | IP del módulo ABS-IP (puerto 3064) | Acceso local directo |
| **Bridge** | A través del add-on **BOSS ABS Install** | Para que el add-on, la integración y la CRA convivan sin pelearse por la única sesión ITv2 |

> La central admite **una sola sesión ITv2** a la vez. Si usas el add-on BOSS (o
> la CRA que lo consume) a la vez que la integración, usa el **modo bridge**: así
> el add-on es el único que habla con la central y la integración lee a través de él.

Puedes cambiar de modo en cualquier momento desde
**Ajustes → Dispositivos y servicios → Bentel Absoluta → Reconfigurar**, sin
perder entidades, plano ni opciones.

## Instalación

Se instala desde HACS (ver el README de la raíz). No se configura por
`configuration.yaml`: todo es por interfaz gráfica (config flow).

## Aviso de seguridad

Las copias de seguridad y la configuración del instalador pueden contener
**contraseñas de cámaras, códigos, teléfonos y correos**. Guárdalas en lugar
seguro y no las subas a repositorios públicos.
