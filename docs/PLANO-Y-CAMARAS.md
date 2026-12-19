# 🗺️ Guía: el plano de tu vivienda y las cámaras

Cómo poner el plano de tu casa en la tarjeta de **Bentel Absoluta**, con sus sensores, y ver las cámaras en el panel.

[Volver al inicio](../README.md) · [Manual completo](BENTEL.md)

<p align="center"><img src="guia/plano-3-listo.png" alt="Plano con sensores, teclado y cámaras colocados" width="760"></p>

<sub>La vivienda, los nombres y las imágenes de esta guía son inventados.</sub>

**Antes de empezar** necesitas la integración [instalada](../README.md#️-bentel-absoluta), la tarjeta **Bentel Absoluta** en un panel y un usuario **administrador**. Los demás usuarios ven el plano, pero no pueden cambiarlo.

## 1. Prepara la imagen del plano

Sirve cualquier imagen: un dibujo a mano fotografiado, el plano de la escritura o uno hecho con un programa.

- **Una imagen por planta**, en PNG, JPG, WebP o SVG. Caben hasta 8.
- **Recórtala** para que el plano ocupe todo el espacio, y guárdala derecha.
- **El nombre del archivo será el de la planta.** Si empieza por un número, el número no se muestra: `1 Planta baja.png` queda como «Planta baja».
- Mejor con fondo claro y líneas sencillas: los sensores se ven mejor.

No hace falta reducirla: la tarjeta lo hace sola. Si avisa de que ocupa demasiado, usa una imagen más pequeña.

> [!CAUTION]
> Un plano con la posición de los sensores es información delicada. No lo publiques ni lo adjuntes en una incidencia. En tu Home Assistant solo lo ven los usuarios con la sesión iniciada. **No lo guardes en la carpeta `www`**, porque se puede abrir sin contraseña.

## 2. Añade el plano

1. En la tarjeta, pulsa **Añadir el plano de la casa**.
2. Pulsa **Añadir imágenes** y elige una o varias.
3. Si quieres, cambia el nombre de la planta en el cuadro que hay sobre cada imagen.

## 3. Coloca los sensores

<p align="center"><img src="guia/plano-2-colocar.png" alt="Editor del plano con un sensor elegido en la lista" width="760"></p>

1. Toca un sensor de la lista. Se queda marcado en azul.
2. Toca su sitio en el plano.
3. Repite con los demás, con el **teclado** y con la **sirena**. Puedes poner varias sirenas.
4. Pulsa **Guardar**. Si sales sin guardar, se pierden los cambios.

| Para… | Haz esto |
|---|---|
| Mover un sensor | Pulsa **Editar plano** y arrástralo |
| Quitarlo del plano | En **Editar plano**, tócalo: vuelve a la lista |
| Añadir sensores de otras marcas | Escribe su nombre en **Añadir otro sensor de Home Assistant** y elígelo |
| Quitar una planta | Pulsa la papelera que hay junto a su nombre |

Los sensores de otras marcas **solo se ven en el plano: no hacen saltar la alarma**.

## 4. Añade las cámaras

La cámara tiene que estar antes en Home Assistant, con su propia integración. Compruébalo en **Ajustes → Dispositivos y servicios → Entidades**, buscando `camera.`

### En el plano (recomendado)

1. Pulsa **Editar plano**.
2. En **Añadir otro sensor de Home Assistant**, escribe el nombre de la cámara y elígela.
3. Toca su sitio en el plano y pulsa **Guardar**.

Con eso consigues dos cosas:

- **En cualquier momento**, tocas la cámara en el plano y se abre su imagen.
- **Cuando salta la alarma**, las cámaras aparecen solas, en vivo, arriba de la tarjeta. Primero la más cercana a la zona que ha saltado: por eso conviene colocarlas en su sitio real.

<p align="center"><img src="guia/camaras-2-alarma.png" alt="Tarjeta con la alarma saltada y dos cámaras en vivo" width="760"></p>

### Sin ponerlas en el plano

Si no tienes plano, o no quieres que salgan en él, escríbelas en la tarjeta. Pulsa **Editar → Mostrar editor de código**:

```yaml
type: custom:bentel-absoluta-card
cameras:
  - camera.entrada
  - camera.jardin
```

También aparecen solo cuando salta la alarma.

### Siempre a la vista

La tarjeta de la alarma solo enseña las cámaras cuando salta. Para verlas siempre, pon al lado tarjetas normales de Home Assistant. Este ejemplo las coloca debajo, de dos en dos:

```yaml
type: vertical-stack
cards:
  - type: custom:bentel-absoluta-card
  - type: grid
    columns: 2
    square: false
    cards:
      - type: picture-entity
        entity: camera.entrada
        camera_view: live
        show_state: false
      - type: picture-entity
        entity: camera.jardin
        camera_view: live
        show_state: false
```

Cambia `camera.entrada` y `camera.jardin` por las tuyas. `camera_view: live` enseña vídeo; si el panel va lento, usa `camera_view: auto`, que muestra una foto cada pocos segundos.

## 5. Graba la cámara al saltar la alarma

Es independiente del plano: aquí eliges tú qué cámara graba cada zona.

1. Abre **Ajustes → Dispositivos y servicios → Bentel Absoluta → ⚙️ → Grabar al saltar la alarma**.
2. Activa la grabación y elige la cámara de cada zona. Encima del formulario tienes a qué zona corresponde cada casilla.
3. Para recibir el vídeo en otro sitio, rellena **Dónde enviar las grabaciones**.

Los detalles están en el [manual](BENTEL.md#️-opciones).

## 🆘 Si algo no sale

| Qué pasa | Qué mirar |
|---|---|
| No aparece **Añadir el plano** | Entra con un usuario administrador |
| «Las imágenes ocupan demasiado» | Usa imágenes más pequeñas o menos plantas |
| La cámara no sale en el buscador | Mira que su entidad empiece por `camera.` y que no esté oculta |
| La cámara sale en negro | Ábrela desde Home Assistant. Si ahí tampoco se ve, el problema es de la cámara o de su integración |
| No ves las cámaras en la tarjeta | Es normal: solo salen al saltar la alarma. Para verlas siempre, usa el ejemplo de arriba |
| Un sensor no se enciende al detectar | Por la nube las zonas se leen cada varios minutos: activa **Ver en directo** o usa la [conexión local](BENTEL.md#-conexión-local-sin-internet) |
| La tarjeta sigue igual después de actualizar | Recarga la página con Ctrl + F5, o borra la caché de la app del móvil |
