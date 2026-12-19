/*
 * Bentel Absoluta card.
 *
 * Finds the integration's entities by itself. Every label is inserted as
 * text, never as HTML.
 */
const DOMAIN = "bentel_absoluta";

const TEXT = {
  es: {
    title: "Título", panel: "Central", unknown: "Sin datos", offline: "Sin conexión con la central",
    disarmed: "Desarmada", armed_away: "Armada", armed_home: "Armada parcial", armed_night: "Armada sin retardo",
    triggered: "¡Alarma!", partly: "Armada en parte", disarm: "Desarmar", arm: "Armar", total: "Total", partial: "Parcial",
    instant: "Sin retardo", partitions: "Particiones", modes: "Modos", sensors: "Sensores", events: "Últimos avisos",
    all: "Todos", open: "Abiertos", bypassed: "Excluidos", zOpen: "Abierto", zActive: "Activo", zClosed: "Cerrado", zQuiet: "En reposo",
    zAlarm: "En alarma", zBypassed: "Excluido", none: "Ninguno ahora mismo", read: "Leído", reading: "Leyendo la central…",
    refresh: "Leer la central ahora", sending: "Enviando la orden…", cancel: "Cancelar", code: "Código", accept: "Aceptar",
    askDisarm: (n) => `¿Desarmar ${n}?`, askArm: (n) => `¿Armar ${n}?`, openWarn: (l) => `Hay sensores abiertos: ${l}.`,
    askBypass: (n) => `¿Excluir «${n}»? No hará saltar la alarma.`, askUnbypass: (n) => `¿Volver a vigilar «${n}»?`,
    askOn: (n) => `¿Activar el modo «${n}»?`, askOff: (n) => `¿Desactivar el modo «${n}»? Puede desarmar particiones.`,
    bypass: "Excluir", unbypass: "Volver a vigilar", failures: (n) => (n === 1 ? "1 avería en la central" : `${n} averías en la central`),
    installer: "Acceso remoto del instalador activado", empty: "No hay ninguna central configurada.", whole: "toda la casa",
    armed: "Armada", alarm: "Alarma", other: "Aviso", plan: "Plano", keypad: "Teclado", addPlan: "Añadir el plano de la casa", editPlan: "Editar plano", addFloor: "Añadir imágenes", save: "Guardar",
    placeHint: "Toca un sensor de la lista y después el sitio del plano donde está. Los ya colocados se arrastran; si los tocas, vuelven a la lista.",
    placing: (n) => `Toca en el plano dónde está «${n}».`, allPlaced: "Todos los sensores están colocados.", floorName: "Nombre de la planta", removeFloor: "Quitar planta",
    askRemove: (n) => `¿Quitar la planta «${n}» del plano?`, tooBig: "Las imágenes ocupan demasiado. Prueba con otras más pequeñas.", badImage: "No se ha podido abrir esa imagen.", saveFailed: "No se ha podido guardar el plano.",
    siren: "Sirena", quiet: "En reposo", addOther: "Añadir otro sensor de Home Assistant…", cameras: "Cámaras",
    clearEvents: "Borrar avisos", clearMemory: "Borrar memoria de alarma", noEvents: "Sin avisos nuevos",
    askEvents: "¿Borrar los avisos de la lista?", askEventsMore: "Solo se quitan de Home Assistant. La central conserva su propio historial.",
    askMemory: "¿Borrar la memoria de alarma de la central?", askMemoryMore: "Se dejará de señalar en la central y en su teclado qué zonas saltaron. No arma ni desarma nada.",
    talk: "Hablar con la casa", calling: "Llamando a la casa…", talking: (d) => `En llamada con la casa · ${d}`, hang: "Colgar", typePin: "Escribir el PIN", listen: "Escuchar", both: "Hablar y escuchar",
    pinHint: "Escribe primero el PIN de un usuario de la central. El del usuario número 1 no sirve por teléfono.", pinMore: "Se envía a la central como teclas del teléfono. No se guarda.",
    noSip: "Para llamar desde esta página hace falta la integración SIP Core.", notReady: "SIP Core no está conectado a la centralita.", busyCall: "Ya hay otra llamada en curso.", callFailed: "La llamada no ha salido. Comprueba el micrófono, la extensión y que la central conteste.",
    live: "En directo", goLive: "Ver en directo", liveHint: "Los sensores se actualizan al momento durante 10 minutos. Mientras tanto, la app del móvil no puede conectarse a la central.",
    openCount: (n) => (n === 1 ? "1 sensor abierto" : `${n} sensores abiertos`), allClosed: "Todo cerrado",
  },
  en: {
    title: "Title", panel: "Panel", unknown: "No data", offline: "The panel is not reachable",
    disarmed: "Disarmed", armed_away: "Armed", armed_home: "Partly armed", armed_night: "Armed, no delay",
    triggered: "Alarm!", partly: "Some partitions armed", disarm: "Disarm", arm: "Arm", total: "Away", partial: "Stay",
    instant: "No delay", partitions: "Partitions", modes: "Modes", sensors: "Sensors", events: "Latest events",
    all: "All", open: "Open", bypassed: "Bypassed", zOpen: "Open", zActive: "Active", zClosed: "Closed", zQuiet: "Quiet",
    zAlarm: "In alarm", zBypassed: "Bypassed", none: "None right now", read: "Read", reading: "Reading the panel…",
    refresh: "Read the panel now", sending: "Sending the command…", cancel: "Cancel", code: "Code", accept: "OK",
    askDisarm: (n) => `Disarm ${n}?`, askArm: (n) => `Arm ${n}?`, openWarn: (l) => `Some sensors are open: ${l}.`,
    askBypass: (n) => `Bypass “${n}”? It will not trigger the alarm.`, askUnbypass: (n) => `Monitor “${n}” again?`,
    askOn: (n) => `Turn on “${n}”?`, askOff: (n) => `Turn off “${n}”? It may disarm partitions.`,
    bypass: "Bypass", unbypass: "Monitor again", failures: (n) => (n === 1 ? "1 panel warning" : `${n} panel warnings`),
    installer: "Installer remote access is on", empty: "No panel has been set up.", whole: "the whole house",
    armed: "Armed", alarm: "Alarm", other: "Event", plan: "Floor plan", keypad: "Keypad", addPlan: "Add your floor plan", editPlan: "Edit plan", addFloor: "Add images", save: "Save",
    placeHint: "Tap a sensor in the list, then its place on the plan. Drag the placed ones; tap one to send it back to the list.",
    placing: (n) => `Tap where “${n}” is on the plan.`, allPlaced: "Every sensor has its place.", floorName: "Floor name", removeFloor: "Remove floor",
    askRemove: (n) => `Remove “${n}” from the plan?`, tooBig: "The images are too large. Try smaller ones.", badImage: "That image could not be opened.", saveFailed: "The plan could not be saved.",
    siren: "Siren", quiet: "Quiet", addOther: "Add another Home Assistant sensor…", cameras: "Cameras",
    clearEvents: "Clear notifications", clearMemory: "Clear alarm memory", noEvents: "No new notifications",
    askEvents: "Clear the notifications from the list?", askEventsMore: "They are only removed from Home Assistant. The panel keeps its own log.",
    askMemory: "Clear the alarm memory of the panel?", askMemoryMore: "The panel and its keypad will stop showing which zones went off. Nothing is armed or disarmed.",
    talk: "Talk to the house", calling: "Calling the house…", talking: (d) => `On a call with the house · ${d}`, hang: "Hang up", typePin: "Enter the PIN", listen: "Listen", both: "Talk and listen",
    pinHint: "First enter the PIN of a panel user. The one of user number 1 does not work over the phone.", pinMore: "It is sent to the panel as phone keys. It is not stored.",
    noSip: "Calling from this page needs the SIP Core integration.", notReady: "SIP Core is not connected to the PBX.", busyCall: "There is another call in progress.", callFailed: "The call did not go through. Check the microphone, the extension and that the panel answers.",
    live: "Live", goLive: "Live view", liveHint: "Sensors update instantly for 10 minutes. Meanwhile the mobile app cannot connect to the panel.",
    openCount: (n) => (n === 1 ? "1 open sensor" : `${n} open sensors`), allClosed: "All closed",
  },
};

// Icon guessed from the zone's own label: [pattern, idle, open, is it an opening?]
const KINDS = [
  [/humo|incend|fuego|smoke|fire/i, "mdi:smoke-detector-variant", "mdi:smoke-detector-variant-alert", false],
  [/inunda|agua|flood|water|leak/i, "mdi:water-off-outline", "mdi:water-alert", false],
  [/gas\b/i, "mdi:gas-cylinder", "mdi:gas-cylinder", false],
  [/movim|volum|presencia|\bpir\b|\bir\b|motion/i, "mdi:motion-sensor", "mdi:motion-sensor", false],
  [/garaje|garage|cochera/i, "mdi:garage-variant", "mdi:garage-open-variant", true],
  [/ventana|window|balc/i, "mdi:window-closed-variant", "mdi:window-open-variant", true],
  [/puerta|door|entrada|portal/i, "mdi:door-closed", "mdi:door-open", true],
];
const OTHER = [null, "mdi:shield-check-outline", "mdi:shield-alert-outline", true];
// Anything else from Home Assistant that can be put on the plan:
// domain -> [states that light it up, idle icon, active icon, look when active].
const OTHERS = {
  binary_sensor: [["on"], "mdi:radiobox-blank", "mdi:radiobox-marked", "open"],
  camera: [[], "mdi:cctv", "mdi:cctv", "open"],
  cover: [["open", "opening", "closing"], "mdi:window-shutter", "mdi:window-shutter-open", "open"],
  light: [["on"], "mdi:lightbulb-outline", "mdi:lightbulb-on", "lit"],
  lock: [["unlocked", "open", "opening", "unlocking", "jammed"], "mdi:lock", "mdi:lock-open-variant", "open"],
  siren: [["on"], "mdi:bullhorn-outline", "mdi:bullhorn", "alarm"],
};
const CLASSES = {
  door: ["mdi:door-closed", "mdi:door-open"], garage_door: ["mdi:garage-variant", "mdi:garage-open-variant"], window: ["mdi:window-closed-variant", "mdi:window-open-variant"],
  opening: ["mdi:door-closed", "mdi:door-open"], motion: ["mdi:motion-sensor", "mdi:motion-sensor"], occupancy: ["mdi:home-outline", "mdi:home-account"], presence: ["mdi:home-outline", "mdi:home-account"],
  smoke: ["mdi:smoke-detector-variant", "mdi:smoke-detector-variant-alert"], gas: ["mdi:gas-cylinder", "mdi:gas-cylinder"], carbon_monoxide: ["mdi:molecule-co", "mdi:molecule-co"],
  moisture: ["mdi:water-off-outline", "mdi:water-alert"], vibration: ["mdi:vibrate-off", "mdi:vibrate"], tamper: ["mdi:shield-check-outline", "mdi:shield-alert-outline"],
};
const DANGER = ["smoke", "gas", "carbon_monoxide", "moisture", "safety", "tamper"];
const LOOK = {
  disarmed: ["off", "mdi:shield-off-outline"], armed_away: ["on", "mdi:shield-lock"], armed_home: ["on", "mdi:shield-home"],
  armed_night: ["on", "mdi:shield-lock"], partly: ["on", "mdi:shield-half-full"], triggered: ["bad", "mdi:bell-ring"],
};

const SIP_EVENTS = ["sipcore-update", "sipcore-call-ended"];

const STYLE = `
:host { --b-on: #0a7d55; --b-off: #52606d; --b-bad: #c62828; --b-open: #b35c00;
  --b-bg: var(--ha-card-background, var(--card-background-color, #fff)); --b-ink: var(--primary-text-color, #191919);
  --b-ink2: var(--secondary-text-color, #5c5c5c); --b-line: var(--divider-color, #e0e0e0);
  --b-soft: color-mix(in srgb, var(--b-ink) 5%, transparent); --b-act: #0b66c3; display: block; }
:host([dark]) { --b-on: #4cc79a; --b-off: #a3afbb; --b-bad: #ff8a80; --b-open: #ffb35c; --b-act: #6db3f5; }
* { box-sizing: border-box; }
ha-card { overflow: hidden; color: var(--b-ink); container-type: inline-size; }
button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
button:focus-visible { outline: 2px solid var(--b-act); outline-offset: 2px; }
button[disabled] { opacity: .45; cursor: default; }

.hero { color: #fff; padding: 20px; display: flex; flex-wrap: wrap; align-items: center; gap: 16px; transition: background .4s;
  background: linear-gradient(120deg, #28323c, #52606d); }
.hero.on { background: linear-gradient(120deg, #04513a, #0a7d55); }
.hero.bad { background: linear-gradient(120deg, #7f1010, #c62828); }
.hero .badge { width: 64px; height: 64px; border-radius: 20px; background: #ffffff26; display: grid; place-items: center; flex: none; }
.hero .badge ha-icon { --mdc-icon-size: 36px; }
.hero.bad .badge { animation: b-pulse 1.2s ease-in-out infinite; }
@keyframes b-pulse { 50% { background: #ffffff59; } }
@media (prefers-reduced-motion: reduce) { .hero.bad .badge { animation: none; } }
.hero .t { flex: 1 1 150px; min-width: 0; }
.hero .n { font-size: .85rem; overflow-wrap: anywhere; }
.hero h2 { margin: 2px 0; font-size: 1.7rem; font-weight: 600; line-height: 1.15; }
.hero .s { font-size: .85rem; }
.hero .a { display: flex; gap: 8px; align-items: center; }
.hero .main { background: #fff; color: #1c252e; font-weight: 600; border-radius: 999px; padding: 11px 22px; }
.hero .round { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; background: #ffffff26; }
.hero button:focus-visible { outline-color: #fff; }
.spin ha-icon { animation: b-spin 1s linear infinite; }
@keyframes b-spin { to { transform: rotate(360deg); } }

.body { padding: 18px 20px 20px; display: grid; gap: 22px; }
.body > * { min-width: 0; }
h3 { margin: 0 0 10px; font-size: .95rem; font-weight: 600; }
.note { display: flex; gap: 8px; align-items: center; padding: 10px 12px; border-radius: 12px; background: var(--b-soft); font-size: .86rem; margin-bottom: 8px; }
.note:last-child { margin-bottom: 0; }
.note ha-icon { color: var(--b-open); --mdc-icon-size: 20px; flex: none; }
.parts { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr)); }
.part { border: 1px solid var(--b-line); border-radius: 16px; padding: 14px; }
.part .h { display: flex; gap: 10px; align-items: center; width: 100%; padding: 0; text-align: left; }
.part .h span { flex: 1; min-width: 0; }
.part b { display: block; font-weight: 600; overflow-wrap: anywhere; }
.part small, .zone small { color: var(--b-ink2); font-size: .8rem; }
.on > ha-icon, .on .h > ha-icon { color: var(--b-on); }
.off .h > ha-icon { color: var(--b-off); }
.bad > ha-icon, .bad .h > ha-icon { color: var(--b-bad); }
.seg { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; margin-top: 12px; }
.seg button { padding: 10px 6px; border-radius: 10px; background: var(--b-soft); font-size: .84rem; line-height: 1.2; }
.seg button[aria-pressed="true"] { font-weight: 600; box-shadow: inset 0 0 0 2px var(--c); background: color-mix(in srgb, var(--c) 14%, transparent); opacity: 1; }
.row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.chip { padding: 8px 14px; border-radius: 999px; background: var(--b-soft); font-size: .86rem; display: flex; gap: 6px; align-items: center; }
.chip ha-icon { --mdc-icon-size: 18px; }
.chip[aria-pressed="true"] { background: color-mix(in srgb, var(--b-act) 16%, transparent); font-weight: 600; box-shadow: inset 0 0 0 1px var(--b-act); }
.top { display: flex; flex-wrap: wrap; gap: 8px 16px; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.top h3 { margin: 0; }
.zones { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(min(100%, 205px), 1fr)); }
.zone { display: flex; align-items: center; border-radius: 14px; background: var(--b-soft); }
.zone .m { flex: 1; min-width: 0; display: flex; gap: 12px; align-items: center; text-align: left; padding: 12px 0 12px 14px; }
.zone .m span { min-width: 0; }
.zone b { display: block; font-weight: 500; font-size: .92rem; line-height: 1.25; overflow-wrap: anywhere; }
.zone .m > ha-icon { color: var(--b-ink2); flex: none; }
.zone em { font-style: normal; font-weight: 600; color: var(--b-ink); }
.zone.open { background: color-mix(in srgb, var(--b-open) 14%, transparent); }
.zone.open .m > ha-icon { color: var(--b-open); }
.zone.alarm { background: color-mix(in srgb, var(--b-bad) 16%, transparent); box-shadow: inset 0 0 0 2px var(--b-bad); }
.zone.alarm .m > ha-icon { color: var(--b-bad); }
.zone .x { width: 44px; height: 44px; display: grid; place-items: center; color: var(--b-ink2); flex: none; border-radius: 12px; }
.zone .x ha-icon { --mdc-icon-size: 20px; }
.zone .x[aria-pressed="true"] { color: var(--b-act); }
.quiet { color: var(--b-ink2); font-size: .88rem; }
ol { list-style: none; margin: 0; padding: 0; }
li { display: flex; gap: 12px; align-items: center; padding: 9px 0; border-top: 1px solid var(--b-line); font-size: .88rem; }
li:first-child { border-top: 0; }
li ha-icon { --mdc-icon-size: 20px; color: var(--b-ink2); flex: none; }
li.alarm ha-icon { color: var(--b-bad); }
li.armed ha-icon { color: var(--b-on); }
li span { flex: 1; min-width: 0; overflow-wrap: anywhere; }
li time { color: var(--b-ink2); font-size: .8rem; text-align: right; }
.empty { padding: 36px 20px; text-align: center; color: var(--b-ink2); }

.floors { display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); align-items: start; }
.floor { margin: 0; }
.floor figcaption { display: flex; gap: 8px; align-items: center; font-size: .86rem; color: var(--b-ink2); margin-bottom: 6px; }
.floor input { flex: 1; min-width: 0; font: inherit; color: var(--b-ink); background: var(--b-soft); border: 1px solid var(--b-line); border-radius: 8px; padding: 8px 10px; }
.map { position: relative; border-radius: 14px; background: #fff; border: 1px solid var(--b-line); }
.map img { display: block; width: 100%; border-radius: 13px; user-select: none; -webkit-user-drag: none; }
.map.target { cursor: crosshair; box-shadow: 0 0 0 2px var(--b-act); }
.pin { position: absolute; width: 30px; height: 30px; padding: 0; transform: translate(-50%, -50%); border-radius: 50%; display: grid; place-items: center;
  color: #46535f; background: #fffffff0; border: 2px solid #8b98a5; box-shadow: 0 1px 4px #0004; }
.pin::before { content: ""; position: absolute; inset: -9px; border-radius: 50%; }
.pin ha-icon { --mdc-icon-size: 17px; }
.pin:hover, .pin:focus-visible { z-index: 3; }
.pin.open { color: #231500; background: #ffb020; border-color: #b35c00; animation: b-glow 1.4s ease-out infinite; --g: #ffb020; z-index: 2; }
.pin.alarm { color: #fff; background: #d32020; border-color: #7f1010; animation: b-glow .9s ease-out infinite; --g: #d32020; z-index: 2; }
.pin.bypassed, .pin.unknown { border-style: dashed; color: #77838f; }
.pin.lit { color: #3a2c00; background: #ffe27a; border-color: #b89000; }
.pin.siren { border-radius: 9px; }
.other { flex: 1 1 260px; min-width: 0; font: inherit; font-size: .86rem; color: var(--b-ink); background: var(--b-soft); border: 1px solid var(--b-line); border-radius: 999px; padding: 8px 14px; }
.pin.key { border-radius: 9px; color: #fff; background: #52606d; border-color: #28323c; }
.pin.key.on { background: #0a7d55; border-color: #04513a; }
.pin.key.bad { background: #d32020; border-color: #7f1010; }
@keyframes b-glow { 0% { box-shadow: 0 0 0 0 var(--g); } 100% { box-shadow: 0 0 0 16px transparent; } }
@media (prefers-reduced-motion: reduce) { .pin.open, .pin.alarm { animation: none; box-shadow: 0 0 0 5px color-mix(in srgb, var(--g) 45%, transparent); } }
.pin > span { position: absolute; top: 100%; left: 50%; transform: translateX(-50%); margin-top: 4px; padding: 2px 7px; border-radius: 6px; background: #1c252e; color: #fff;
  font-size: .72rem; line-height: 1.3; white-space: nowrap; pointer-events: none; opacity: 0; }
.pin:hover > span, .pin:focus-visible > span, .pin.open > span, .pin.alarm > span { opacity: 1; }
.map.edit .pin { cursor: grab; touch-action: none; animation: none; }
.hint { margin: 0 0 12px; color: var(--b-ink2); font-size: .86rem; line-height: 1.45; }
.tray { margin-bottom: 14px; }
.livebar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
.livebar p { flex: 1 1 220px; margin: 0; color: var(--b-ink2); font-size: .8rem; line-height: 1.4; }
.livebar .chip[aria-pressed="true"] ha-icon { color: var(--b-bad); }
.talk { text-decoration: none; color: inherit; width: fit-content; }
.talk ha-icon { color: var(--b-on); }
.call { border: 1px solid var(--b-on); border-radius: 16px; padding: 14px; }
.call p { margin: 0 0 12px; font-size: .88rem; line-height: 1.4; }
.call b { display: flex; gap: 8px; align-items: center; margin-bottom: 6px; font-weight: 600; }
.call b ha-icon { color: var(--b-on); --mdc-icon-size: 20px; }
.chip.hang { background: var(--b-bad); color: #fff; }
:host([dark]) .chip.hang { color: #1c1c1c; }
.cams { margin: 0 0 4px; }
.cams .top { margin-bottom: 8px; }
.cams .top h3 { display: flex; align-items: center; gap: 6px; color: var(--b-bad); }
.cams .top ha-icon { --mdc-icon-size: 20px; }
.camgrid { display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr)); }
.cam { position: relative; padding: 0; border-radius: 12px; overflow: hidden; background: #000; aspect-ratio: 16 / 9; box-shadow: inset 0 0 0 2px var(--b-bad); }
.cam img { width: 100%; height: 100%; object-fit: cover; display: block; }
.cam > span { position: absolute; left: 0; right: 0; bottom: 0; padding: 5px 9px; text-align: left; font-size: .8rem; color: #fff; background: linear-gradient(transparent, #000a); }

dialog { border: 0; border-radius: 20px; padding: 22px; width: min(360px, calc(100vw - 32px)); color: var(--b-ink); background: var(--card-background-color, #fff); box-shadow: 0 12px 48px #0006; }
dialog::backdrop { background: #0008; }
dialog h3 { font-size: 1.1rem; }
dialog p { margin: 0 0 12px; font-size: .9rem; line-height: 1.4; }
dialog input { width: 100%; font: inherit; font-size: 1.3rem; letter-spacing: .3em; text-align: center; padding: 12px; border-radius: 12px; border: 1px solid var(--b-line); background: var(--b-soft); color: inherit; }
dialog .row { justify-content: flex-end; margin-top: 18px; }
dialog .row button { padding: 10px 18px; border-radius: 999px; font-weight: 600; }
dialog .ok { background: #0b66c3; color: #fff; }
`;

function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, val] of Object.entries(props)) {
    if (val === undefined || val === null || val === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), val);
    else if (key === "style") el.style.cssText = val;
    else if (key === "class") el.className = val;
    else el.setAttribute(key, val === true ? "" : val);
  }
  el.append(...children.flat(3).filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}
const icon = (name) => h("ha-icon", { icon: name });
const missing = (state) => !state || state.state === "unavailable" || state.state === "unknown";

/** Any picture as a data URL, scaled down so that it can be stored. */
async function readImage(file) {
  const load = (blob) => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
  const svg = file.type === "image/svg+xml";
  if (svg && file.size < 400000) return load(file);
  const image = new Image();
  image.src = await load(file);
  await image.decode();
  const ratio = Math.min(1, 1600 / Math.max(image.naturalWidth || 1600, image.naturalHeight || 1600));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round((image.naturalWidth || 1600) * ratio);
  canvas.height = Math.round((image.naturalHeight || 1600) * ratio);
  const context = canvas.getContext("2d");
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85);
}
const clamp = (v) => Math.min(1, Math.max(0, v));

class BentelAbsolutaCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._filter = "all";
    this._busy = null;
    this._plans = {};
    this._images = new Map();
    this._camImgs = new Map();
    this._voices = {};
    this._talk = null;
    this._onSip = () => this._sipChanged();
    this._edit = null;
    this._main = h("div");
    this._dialog = h("dialog");
    this.shadowRoot.append(h("style", {}, STYLE), h("ha-card", {}, this._main), this._dialog);
  }

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    return { schema: [{ name: "title", selector: { text: {} } }], computeLabel: () => TEXT.es.title };
  }

  setConfig(config) {
    this._config = config || {};
    this._seen = null;
    if (this._hass) this.hass = this._hass;
  }

  getCardSize() {
    return 10;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  connectedCallback() {
    // Keeps "5 minutes ago" true while nothing else changes.
    this._clock = setInterval(() => this._hass && this._render(), 30000);
    for (const name of SIP_EVENTS) window.addEventListener(name, this._onSip);
  }

  disconnectedCallback() {
    clearInterval(this._clock);
    for (const name of SIP_EVENTS) window.removeEventListener(name, this._onSip);
  }

  set hass(hass) {
    this._hass = hass;
    const own = Object.values(hass.entities || {}).filter((e) => e.platform === DOMAIN);
    const seen = [hass.themes?.darkMode, hass.language, ...own.flatMap((e) => [hass.states[e.entity_id], hass.devices?.[e.device_id]]), ...this._others().map((id) => hass.states[id])];
    if (this._seen?.length === seen.length && seen.every((v, i) => v === this._seen[i])) return;
    this._seen = seen;
    this._own = own;
    this.toggleAttribute("dark", Boolean(hass.themes?.darkMode));
    this._render();
  }

  // ------------------------------------------------------------------ data

  /** Entities of other integrations placed on a plan. */
  _others() {
    const floors = [...Object.values(this._plans), this._edit?.floors].flatMap((f) => f || []);
    return floors.flatMap((f) => f.items.map((i) => i.id)).filter((id) => id.includes("."));
  }

  _collect() {
    const devices = new Map();
    for (const entity of this._own) {
      const state = this._hass.states[entity.entity_id];
      if (!state || !entity.translation_key) continue;
      if (!devices.has(entity.device_id)) devices.set(entity.device_id, { groups: [] });
      const item = { id: entity.entity_id, state };
      if (entity.translation_key === "group") devices.get(entity.device_id).groups.push(item);
      else devices.get(entity.device_id)[entity.translation_key] = item;
    }
    const panels = [];
    for (const [id, e] of devices) if (e.panel) panels.push({ id, e, name: this._name(id), parts: [], zones: [] });
    for (const [id, e] of devices) {
      const panel = panels.find((p) => p.id === this._hass.devices?.[id]?.via_device_id);
      if (!panel) continue;
      if (e.partition) panel.parts.push({ e, name: this._name(id) });
      if (e.zone_opening) panel.zones.push({ ...this._zone(e, this._name(id)), device: id });
    }
    const order = { alarm: 0, open: 1, unknown: 2, bypassed: 3, closed: 4 };
    for (const p of panels) {
      p.parts.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
      p.zones.sort((a, b) => order[a.status] - order[b.status] || a.name.localeCompare(b.name, undefined, { numeric: true }));
    }
    return panels.sort((a, b) => a.name.localeCompare(b.name));
  }

  _name(id) {
    const device = this._hass.devices?.[id] || {};
    return (device.name_by_user || device.name || "").trim() || this._t.panel;
  }

  _zone(e, name) {
    let status = e.zone_opening.state.state === "on" ? "open" : "closed";
    if (missing(e.zone_opening.state)) status = "unknown";
    else if (e.zone_alarm?.state.state === "on") status = "alarm";
    else if (e.bypass?.state.state === "on") status = "bypassed";
    return { e, name, status, kind: KINDS.find(([p]) => p.test(name)) || OTHER };
  }

  _ago(value) {
    const seconds = (new Date(value) - Date.now()) / 1000;
    if (!Number.isFinite(seconds)) return "";
    const format = new Intl.RelativeTimeFormat(this._lang, { numeric: "auto" });
    for (const [unit, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) {
      if (Math.abs(seconds) >= size) return format.format(Math.trunc(seconds / size), unit);
    }
    return format.format(0, "second");
  }

  _when(value) {
    // The panel's own format is not documented: if it is not a date, show it as is.
    const date = typeof value === "number" || /^\d{4}-\d\d-\d\d/.test(value || "") ? new Date(value) : null;
    if (!date || Number.isNaN(date.getTime())) return value ?? "";
    return date.toLocaleString(this._lang, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  }

  // --------------------------------------------------------------- actions

  _more(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
  }

  async _call(kind, domain, service, data) {
    this._busy = kind;
    this._render();
    try {
      // On failure Home Assistant itself shows the reason.
      await this._hass.callService(domain, service, data);
    } catch (err) {
      console.debug("bentel-absoluta-card", err);
    }
    this._busy = null;
    this._render();
  }

  _ask(question, detail, run, codeFormat = null) {
    const d = this._dialog;
    const t = this._t;
    const input = codeFormat && h("input", {
      type: "password", "aria-label": t.code, placeholder: t.code, autocomplete: "off",
      inputmode: codeFormat === "number" ? "numeric" : "text",
      onkeydown: (ev) => ev.key === "Enter" && accept(),
    });
    const accept = () => {
      if (input && !input.value) return input.focus();
      const code = input ? input.value : undefined;
      d.close();
      return run(code);
    };
    d.onclose = () => d.replaceChildren();
    d.setAttribute("aria-label", question);
    d.replaceChildren(...[
      h("h3", {}, question), detail && h("p", {}, detail), input,
      h("div", { class: "row" }, h("button", { onclick: () => d.close() }, t.cancel), h("button", { class: "ok", onclick: accept }, t.accept)),
    ].filter(Boolean));
    d.showModal();
    (input || d.querySelector(".ok")).focus();
  }

  _alarm(panel, item, name, service) {
    const t = this._t;
    const { code_format: format, code_arm_required: toArm } = item.state.attributes;
    const disarm = service === "alarm_disarm";
    const open = panel.zones.filter((z) => z.status === "open" || z.status === "alarm").map((z) => z.name);
    this._ask(
      disarm ? t.askDisarm(name) : t.askArm(name),
      !disarm && open.length ? t.openWarn(open.join(", ")) : null,
      (code) => this._call("send", "alarm_control_panel", service, { entity_id: item.id, ...(code && { code }) }),
      format && (disarm || toArm) ? format : null);
  }

  _switch(item, question, on) {
    this._ask(question, null, () => this._call("send", "switch", on ? "turn_on" : "turn_off", { entity_id: item.id }));
  }

  // ---------------------------------------------------------------- drawing

  _render() {
    // A marker being dragged must not be replaced under the finger.
    if (this._drag) return;
    this._lang = this._hass.locale?.language || this._hass.language || "es";
    this._t = this._lang.startsWith("en") ? TEXT.en : TEXT.es;
    const focus = this.shadowRoot.activeElement?.dataset?.floor;
    const caret = focus !== undefined && this.shadowRoot.activeElement.selectionStart;
    const panels = this._collect();
    this._main.replaceChildren(...(panels.length ? panels.map((p) => this._panel(p)) : [h("div", { class: "empty" }, this._t.empty)]));
    if (focus !== undefined) {
      const input = this._main.querySelector(`input[data-floor="${focus}"]`);
      input?.focus();
      input?.setSelectionRange(caret, caret);
    }
  }

  // ----------------------------------------------------------- cameras

  /** Cameras to show while the alarm is going off: first the one by each
   *  zone in alarm (nearest on the plan), then the rest of the plan's cameras. */
  _alarmCameras(panel) {
    const floors = this._plans[this._entry(panel)] || [];
    const cams = [];
    floors.forEach((f, fi) => f.items.forEach((it) => {
      if (it.id.startsWith("camera.") && this._hass.states[it.id]) cams.push({ id: it.id, x: it.x, y: it.y, fi });
    }));
    const extra = (this._config?.cameras || [])
      .filter((id) => this._hass.states[id] && !cams.some((c) => c.id === id))
      .map((id) => ({ id }));
    const all = [...cams, ...extra];
    if (!all.length) return [];
    const order = [];
    const seen = new Set();
    const add = (id) => { if (id && !seen.has(id)) { seen.add(id); order.push(id); } };
    for (const z of panel.zones.filter((zz) => zz.status === "alarm")) {
      let pos = null;
      floors.forEach((f, fi) => f.items.forEach((it) => { if (it.id === z.device) pos = { x: it.x, y: it.y, fi }; }));
      if (!pos) continue;
      const near = cams.filter((c) => c.fi === pos.fi)
        .sort((a, b) => Math.hypot(a.x - pos.x, a.y - pos.y) - Math.hypot(b.x - pos.x, b.y - pos.y))[0];
      if (near) add(near.id);
    }
    for (const c of all) add(c.id);
    return order;
  }

  _cameraTile(id) {
    const state = this._hass.states[id];
    const name = this._label(id);
    const token = state?.attributes.access_token;
    const picture = state?.attributes.entity_picture || "";
    const src = token ? `/api/camera_proxy_stream/${id}?token=${token}` : picture;
    let img = this._camImgs.get(id);
    if (!img || img.dataset.src !== src) {
      img = h("img", { alt: name, src, decoding: "async" });
      img.dataset.src = src;
      img.addEventListener("error", () => { if (picture && !img.src.endsWith(picture)) img.src = picture; });
      this._camImgs.set(id, img);
    }
    return h("button", { class: "cam", "aria-label": name, onclick: () => this._more(id) }, img, h("span", {}, name));
  }

  _cameras(panel) {
    const live = this._state(panel) === "triggered" || panel.zones.some((z) => z.status === "alarm");
    if (!live) return null;
    const ids = this._alarmCameras(panel);
    if (!ids.length) return null;
    return h("div", { class: "cams" },
      h("div", { class: "top" }, h("h3", {}, icon("mdi:cctv"), this._t.cameras)),
      h("div", { class: "camgrid" }, ids.map((id) => this._cameraTile(id))));
  }

  _panel(panel) {
    const { e } = panel;
    const warnings = Number(e.warning_count?.state.state) || 0;
    const notes = [
      warnings > 0 && ["mdi:wrench-outline", this._t.failures(warnings)],
      e.installer_remote_access?.state.state === "on" && ["mdi:account-wrench", this._t.installer],
    ].filter(Boolean);
    return h("section", {}, this._hero(panel), h("div", { class: "body" },
      this._voice(panel),
      this._cameras(panel),
      notes.length > 0 && h("div", {}, notes.map(([i, text]) => h("div", { class: "note" }, icon(i), text))),
      this._liveBar(panel),
      this._plan(panel),
      panel.parts.length > 0 && h("div", {}, h("h3", {}, this._t.partitions), h("div", { class: "parts" }, panel.parts.map((p) => this._part(panel, p)))),
      e.groups.length > 0 && this._groups(e.groups),
      this._zones(panel),
      e.panel_event && this._events(e)));
  }

  /** The whole house at a glance, or null when the panel is not reachable. */
  _state({ e, parts }) {
    if (missing(e.panel.state)) return null;
    const state = e.panel.state.state;
    const states = parts.map((p) => p.e.partition.state.state);
    if (states.includes("triggered")) return "triggered";
    return state === "disarmed" && states.some((s) => s.startsWith("armed")) ? "partly" : state;
  }

  _hero(panel) {
    const t = this._t;
    const { e, zones } = panel;
    const state = this._state(panel);
    const offline = state === null;
    const [look, name] = LOOK[state] || ["off", "mdi:shield-alert-outline"];
    const open = zones.filter((z) => z.status === "open" || z.status === "alarm").length;
    const read = e.last_read?.state.state;
    const summary = [
      !offline && zones.length > 0 && (open ? t.openCount(open) : t.allClosed),
      this._busy === "read" ? t.reading : this._busy ? t.sending : e.live?.state.state === "on" ? t.live : !missing(e.last_read?.state) && `${t.read} ${this._ago(read)}`,
    ].filter(Boolean).join(" · ");
    const armed = state !== "disarmed";
    return h("div", { class: `hero ${look}` },
      h("div", { class: "badge" }, icon(name)),
      h("div", { class: "t" }, h("div", { class: "n" }, this._config?.title || panel.name),
        h("h2", {}, offline ? t.offline : t[state] || t.unknown), h("div", { class: "s", role: "status" }, summary)),
      h("div", { class: "a" },
        !offline && h("button", { class: "main", disabled: Boolean(this._busy),
          onclick: () => this._alarm(panel, e.panel, t.whole, armed ? "alarm_disarm" : "alarm_arm_away") }, armed ? t.disarm : t.arm),
        e.read_now && h("button", { class: `round${this._busy ? " spin" : ""}`, disabled: Boolean(this._busy), title: t.refresh, "aria-label": t.refresh,
          onclick: () => this._call("read", "button", "press", { entity_id: e.read_now.id }) }, icon("mdi:refresh"))));
  }

  _liveBar(panel) {
    const t = this._t;
    const item = panel.e.live;
    if (!item || item.state.attributes.always) return null;
    const on = item.state.state === "on";
    return h("div", { class: "livebar" },
      h("button", { class: "chip", "aria-pressed": String(on), disabled: missing(item.state),
        onclick: () => this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: item.id }).catch(() => {}) },
        icon(on ? "mdi:record-circle" : "mdi:access-point"), on ? t.live : t.goLive),
      h("p", {}, t.liveHint));
  }

  // ------------------------------------------------------------------ voice

  _voice(panel) {
    const t = this._t;
    const entry = this._entry(panel);
    if (!(entry in this._voices)) {
      this._voices[entry] = null;
      this._hass.callWS({ type: `${DOMAIN}/voice/get`, entry_id: entry })
        .then((voice) => { this._voices[entry] = voice; this._render(); })
        .catch(() => setTimeout(() => { delete this._voices[entry]; }, 10000));
    }
    const { mode, number } = this._voices[entry] || {};
    if (!mode) return null;
    if (mode !== "ha") return h("a", { class: "chip talk", href: `${mode}:${number}` }, icon("mdi:phone"), t.talk);
    const talk = this._talk;
    if (talk?.entry !== entry || talk.error) {
      return h("div", {}, talk?.entry === entry && h("div", { class: "note", role: "alert" }, icon("mdi:phone-alert"), talk.error),
        h("button", { class: "chip talk", disabled: Boolean(talk && !talk.error), onclick: () => this._dial(entry, number) }, icon("mdi:phone"), t.talk));
    }
    const sip = window.sipCore;
    const hang = h("button", { class: "chip hang", onclick: () => this._hang() }, icon("mdi:phone-hangup"), t.hang);
    if (!talk.answered) return h("div", { class: "call" }, h("b", { role: "status" }, icon("mdi:phone-outgoing"), t.calling), h("div", { class: "row" }, hang));
    return h("div", { class: "call" },
      h("b", {}, icon("mdi:phone-in-talk"), h("span", { class: "time" }, t.talking(sip.callDuration))),
      !talk.pin && h("p", {}, t.pinHint),
      h("div", { class: "row" },
        h("button", { class: "chip", onclick: () => this._ask(t.typePin, t.pinMore, (pin) => { if (/^\d+$/.test(pin) && this._keys(`#${pin}#`)) { talk.pin = true; talk.way = null; this._render(); } }, "number") }, icon("mdi:dialpad"), t.typePin),
        // On the panel "1" listens and then switches between listening and
        // talking; "2", once there, does both at the same time.
        h("button", { class: "chip", "aria-pressed": String(talk.way === "listen"), disabled: !talk.pin || talk.way === "listen", onclick: () => this._way("listen", "1") }, icon("mdi:ear-hearing"), t.listen),
        h("button", { class: "chip", "aria-pressed": String(talk.way === "both"), disabled: !talk.pin || talk.way === "both", onclick: () => this._way("both", talk.way ? "2" : "12") }, icon("mdi:microphone"), t.both),
        hang));
  }

  async _dial(entry, number) {
    const t = this._t;
    const sip = window.sipCore;
    const fail = (error) => { this._talk = { entry, error }; this._render(); };
    if (!sip?.startCall) return fail(t.noSip);
    if (sip.RTCSession) return fail(t.busyCall);
    if (!sip.ua?.isRegistered?.()) return fail(t.notReady);
    this._talk = { entry, answered: false };
    this._render();
    try {
      await sip.startCall(number);
    } catch (err) {
      console.debug("bentel-absoluta-card", err);
      fail(t.callFailed);
    }
  }

  _hang() {
    window.sipCore?.endCall();
    this._talk = null;
    this._render();
  }

  /** Phone keys. SIP Core's own default is SIP INFO, which many PBX ignore. */
  _keys(keys) {
    try {
      window.sipCore.RTCSession.sendDTMF(keys, { transportType: "RFC2833", duration: 160, interToneGap: 120 });
      return true;
    } catch (err) {
      console.debug("bentel-absoluta-card", err);
      return false;
    }
  }

  _way(way, keys) {
    if (this._keys(keys)) this._talk.way = way;
    this._render();
  }

  _sipChanged() {
    const talk = this._talk;
    if (!talk || talk.error) return;
    const session = window.sipCore?.RTCSession;
    if (session) {
      const answered = Boolean(session.isEstablished());
      const time = this._main.querySelector(".call .time");
      // This comes every second: a button must not be replaced under the finger.
      if (talk.started && talk.answered === answered) {
        if (time) time.textContent = this._t.talking(window.sipCore.callDuration);
        return;
      }
      talk.started = true;
      talk.answered = answered;
    } else if (talk.started) {
      this._talk = talk.answered ? null : { entry: talk.entry, error: this._t.callFailed };
    }
    this._render();
  }

  // ------------------------------------------------------------------- plan

  _entry(panel) {
    const device = this._hass.devices[panel.id];
    return device.primary_config_entry || device.config_entries[0];
  }

  _loadPlan(panel) {
    const entry = this._entry(panel);
    if (!(entry in this._plans)) {
      this._plans[entry] = null;
      this._hass.callWS({ type: `${DOMAIN}/plan/get`, entry_id: entry })
        .then((plan) => { this._plans[entry] = plan.floors; this._render(); })
        .catch(() => setTimeout(() => { delete this._plans[entry]; }, 10000));
    }
    return this._plans[entry];
  }

  _plan(panel) {
    const t = this._t;
    const floors = this._loadPlan(panel);
    if (!floors) return null;
    const editing = this._edit?.entry === this._entry(panel);
    const admin = this._hass.user?.is_admin;
    const start = () => {
      this._edit = { entry: this._entry(panel), floors: structuredClone(floors), pick: null };
      this._render();
    };
    if (!editing && !floors.length) {
      return admin && h("div", {}, h("button", { class: "chip", onclick: start }, icon("mdi:floor-plan"), t.addPlan));
    }
    if (!editing) {
      return h("div", {},
        h("div", { class: "top" }, h("h3", {}, t.plan), admin && h("button", { class: "chip", onclick: start }, icon("mdi:pencil-outline"), t.editPlan)),
        h("div", { class: "floors" }, floors.map((f) => this._floor(panel, f))));
    }
    const edit = this._edit;
    const placed = new Set(edit.floors.flatMap((f) => f.items.map((i) => i.id)));
    const items = [{ id: "keypad", name: t.keypad, icon: "mdi:dialpad" }, { id: "siren", name: t.siren, icon: "mdi:bullhorn-outline" }, ...panel.zones.map((z) => ({ id: z.device, name: z.name, icon: z.kind[1] }))];
    // There may be several sirens, so that one always stays in the list.
    const left = items.filter((i) => !placed.has(i.id) || i.id === "siren");
    const picked = items.find((i) => i.id === edit.pick) || (edit.pick && { name: this._label(edit.pick) });
    const file = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp,image/svg+xml", multiple: true, hidden: true, onchange: (ev) => this._addFloors([...ev.target.files]) });
    return h("div", {},
      h("div", { class: "top" }, h("h3", {}, t.plan), h("div", { class: "row" },
        file, h("button", { class: "chip", onclick: () => file.click() }, icon("mdi:image-plus-outline"), t.addFloor),
        h("button", { class: "chip", onclick: () => { this._edit = null; this._render(); } }, t.cancel),
        h("button", { class: "chip", "aria-pressed": "true", onclick: () => this._savePlan() }, icon("mdi:check"), t.save))),
      edit.error && h("div", { class: "note", role: "alert" }, icon("mdi:alert-outline"), edit.error),
      edit.floors.length > 0 && [
        h("p", { class: "hint", role: "status" }, picked ? t.placing(picked.name) : left.length > 1 ? t.placeHint : t.allPlaced),
        h("div", { class: "row tray" }, left.map((i) => h("button", { class: "chip", "aria-pressed": String(i.id === edit.pick),
          onclick: () => { edit.pick = edit.pick === i.id ? null : i.id; this._render(); } }, icon(i.icon), i.name)), this._otherPicker(placed)),
        h("div", { class: "floors" }, edit.floors.map((f, index) => this._floor(panel, f, index))),
      ]);
  }

  _label(entityId) {
    return this._hass.states[entityId]?.attributes.friendly_name || entityId;
  }

  /** A search box with every sensor, camera, light… of other integrations. */
  _otherPicker(placed) {
    const own = new Set(this._own.map((e) => e.entity_id));
    const ids = Object.keys(this._hass.states).filter((id) => id.split(".")[0] in OTHERS && !own.has(id) && !placed.has(id) && !this._hass.entities?.[id]?.hidden);
    if (!ids.length) return null;
    const names = new Map(ids.map((id) => [`${this._label(id)} · ${id}`, id]));
    const list = h("datalist", { id: "others" }, [...names.keys()].sort((a, b) => a.localeCompare(b)).map((value) => h("option", { value })));
    const input = h("input", { class: "other", list: "others", placeholder: this._t.addOther, "aria-label": this._t.addOther, "data-floor": "other", autocomplete: "off", value: this._edit.search });
    input.addEventListener("input", () => {
      const id = names.get(input.value);
      this._edit.search = id ? "" : input.value;
      if (!id) return;
      this._edit.pick = id;
      input.blur();
      this._render();
    });
    return [input, list];
  }

  _floor(panel, floor, index = null) {
    const t = this._t;
    const edit = index === null ? null : this._edit;
    const label = edit ? `edit${index}` : floor.image;
    if (this._images.get(label)?.src !== floor.image) this._images.set(label, h("img", { src: floor.image, alt: "", draggable: "false" }));
    const map = h("div", { class: `map${edit ? " edit" : ""}${edit?.pick ? " target" : ""}` }, this._images.get(label), floor.items.map((i) => this._pin(panel, floor, i, edit)));
    if (edit) {
      map.addEventListener("click", (ev) => {
        if (!edit.pick || ev.target.closest(".pin")) return;
        const box = map.getBoundingClientRect();
        floor.items.push({ id: edit.pick, x: clamp((ev.clientX - box.left) / box.width), y: clamp((ev.clientY - box.top) / box.height) });
        edit.pick = null;
        this._render();
      });
    }
    return h("figure", { class: "floor" },
      h("figcaption", {}, edit
        ? [h("input", { value: floor.name, "data-floor": String(index), "aria-label": t.floorName, maxlength: "60", oninput: (ev) => { floor.name = ev.target.value; } }),
          h("button", { class: "chip", title: t.removeFloor, "aria-label": `${t.removeFloor}: ${floor.name}`,
            onclick: () => this._ask(t.askRemove(floor.name), null, () => { edit.floors.splice(index, 1); this._render(); }) }, icon("mdi:trash-can-outline"))]
        : floor.name),
      map);
  }

  /** Name, look, text, icon and what opens on tap (the keypad arms instead). */
  _pinLook(panel, id) {
    const t = this._t;
    if (id === "keypad") {
      const state = panel.e.panel.state.state;
      return { name: t.keypad, icon: "mdi:dialpad", value: t[state] || t.unknown, look: `key ${missing(panel.e.panel.state) ? "" : (LOOK[state] || [""])[0]}` };
    }
    if (id === "siren") {
      const state = this._state(panel);
      const on = state === "triggered";
      return { name: t.siren, icon: on ? "mdi:bullhorn" : "mdi:bullhorn-outline", value: on ? t.triggered : state ? t.quiet : t.unknown, look: `siren ${on ? "alarm" : state ? "closed" : "unknown"}`, more: panel.e.panel.id };
    }
    if (id.includes(".")) {
      const state = this._hass.states[id];
      const [states, idle, active, look] = OTHERS[id.split(".")[0]] || OTHERS.binary_sensor;
      const kind = state?.attributes.device_class;
      const on = states.includes(state?.state);
      const icons = (id.startsWith("binary_sensor.") && CLASSES[kind]) || [idle, active];
      return { name: this._label(id), icon: state?.attributes.icon || icons[on ? 1 : 0], more: id,
        value: missing(state) ? t.unknown : this._hass.formatEntityState?.(state) || state.state,
        look: missing(state) ? "unknown" : !on ? "closed" : DANGER.includes(kind) ? "alarm" : look };
    }
    const zone = panel.zones.find((z) => z.device === id);
    if (!zone) return null;
    const active = zone.status === "open" || zone.status === "alarm";
    return { name: zone.name, look: zone.status, value: this._zoneLabel(zone), more: zone.e.zone_opening.id,
      icon: zone.status === "bypassed" ? "mdi:shield-off-outline" : zone.kind[active ? 2 : 1] };
  }

  _pin(panel, floor, item, edit) {
    const t = this._t;
    const state = panel.e.panel.state.state;
    const found = this._pinLook(panel, item.id);
    if (!found) return null;
    const { name, look, value, icon: image, more } = found;
    const pin = h("button", { class: `pin ${look}`, style: `left:${item.x * 100}%;top:${item.y * 100}%`, "aria-label": `${name}: ${value}` },
      icon(image), h("span", {}, name));
    if (!edit) {
      pin.addEventListener("click", () => {
        if (more) this._more(more);
        else if (!missing(panel.e.panel.state) && !this._busy) this._alarm(panel, panel.e.panel, t.whole, state === "disarmed" ? "alarm_arm_away" : "alarm_disarm");
      });
      return pin;
    }
    const remove = () => { floor.items.splice(floor.items.indexOf(item), 1); this._render(); };
    const place = () => { pin.style.left = `${item.x * 100}%`; pin.style.top = `${item.y * 100}%`; };
    pin.addEventListener("pointerdown", (ev) => {
      pin.setPointerCapture(ev.pointerId);
      this._drag = { x: ev.clientX, y: ev.clientY, moved: false };
    });
    pin.addEventListener("pointermove", (ev) => {
      if (!this._drag) return;
      if (!this._drag.moved && Math.hypot(ev.clientX - this._drag.x, ev.clientY - this._drag.y) < 5) return;
      this._drag.moved = true;
      const box = pin.parentElement.getBoundingClientRect();
      item.x = clamp((ev.clientX - box.left) / box.width);
      item.y = clamp((ev.clientY - box.top) / box.height);
      place();
    });
    pin.addEventListener("pointerup", () => {
      const moved = this._drag?.moved;
      this._drag = null;
      if (moved) this._render();
      else remove();
    });
    pin.addEventListener("pointercancel", () => { this._drag = null; this._render(); });
    pin.addEventListener("keydown", (ev) => {
      const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
      if (step) {
        ev.preventDefault();
        item.x = clamp(item.x + step[0] / 100);
        item.y = clamp(item.y + step[1] / 100);
        place();
      } else if (["Delete", "Backspace", "Enter"].includes(ev.key)) {
        ev.preventDefault();
        remove();
      }
    });
    return pin;
  }

  async _addFloors(files) {
    const edit = this._edit;
    edit.error = null;
    for (const file of files.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))) {
      try {
        const name = file.name.replace(/\.[^.]+$/, "").replace(/^\d+\s*[-_.]?\s*/, "").slice(0, 60);
        edit.floors.push({ name, image: await readImage(file), items: [] });
      } catch {
        edit.error = this._t.badImage;
      }
    }
    this._render();
  }

  async _savePlan() {
    const edit = this._edit;
    edit.error = null;
    if (JSON.stringify(edit.floors).length > 3500000 || edit.floors.some((f) => f.image.length > 1500000)) edit.error = this._t.tooBig;
    else {
      try {
        await this._hass.callWS({ type: `${DOMAIN}/plan/save`, entry_id: edit.entry, floors: edit.floors });
        this._plans[edit.entry] = edit.floors;
        this._edit = null;
      } catch {
        edit.error = this._t.saveFailed;
      }
    }
    this._render();
  }

  _part(panel, part) {
    const t = this._t;
    const item = part.e.partition;
    const state = item.state.state;
    const [look, name] = LOOK[state] || ["off", "mdi:shield-alert-outline"];
    const options = [["disarmed", "alarm_disarm", t.disarm], ["armed_away", "alarm_arm_away", t.total], ["armed_home", "alarm_arm_home", t.partial], ["armed_night", "alarm_arm_night", t.instant]];
    return h("div", { class: `part ${look}` },
      h("button", { class: "h", onclick: () => this._more(item.id) }, icon(name),
        h("span", {}, h("b", {}, part.name), h("small", {}, missing(item.state) ? t.unknown : t[state] || state))),
      h("div", { class: "seg" }, options.map(([value, service, label]) =>
        h("button", { style: `--c: var(${value === "disarmed" ? "--b-off" : "--b-on"})`, "aria-pressed": String(value === state),
          disabled: Boolean(this._busy) || missing(item.state) || value === state,
          onclick: () => this._alarm(panel, item, part.name, service) }, label))));
  }

  _groups(groups) {
    const t = this._t;
    return h("div", {}, h("h3", {}, t.modes), h("div", { class: "row" }, groups.map((item) => {
      const on = item.state.state === "on";
      const entity = this._hass.entities[item.id];
      const name = entity.name || item.state.attributes.friendly_name || item.id;
      return h("button", { class: "chip", "aria-pressed": String(on), disabled: Boolean(this._busy) || missing(item.state),
        onclick: () => this._switch(item, on ? t.askOff(name) : t.askOn(name), !on) }, icon(on ? "mdi:check" : "mdi:shield-home-outline"), name);
    })));
  }

  _zones(panel) {
    const t = this._t;
    const { zones } = panel;
    const tests = { all: () => true, open: (z) => z.status === "open" || z.status === "alarm", bypassed: (z) => z.status === "bypassed" };
    const shown = zones.filter(tests[this._filter]);
    return h("div", {},
      h("div", { class: "top" }, h("h3", {}, t.sensors), h("div", { class: "row" }, Object.keys(tests).map((key) =>
        h("button", { class: "chip", "aria-pressed": String(this._filter === key), onclick: () => { this._filter = key; this._render(); } },
          `${t[key]} ${zones.filter(tests[key]).length}`)))),
      shown.length ? h("div", { class: "zones" }, shown.map((z) => this._zoneTile(z))) : h("div", { class: "quiet" }, t.none));
  }

  _zoneLabel({ status, kind }) {
    const t = this._t;
    return { alarm: t.zAlarm, open: kind[3] ? t.zOpen : t.zActive, closed: kind[3] ? t.zClosed : t.zQuiet, bypassed: t.zBypassed, unknown: t.unknown }[status];
  }

  _zoneTile(zone) {
    const t = this._t;
    const { e, name, status } = zone;
    const [, idle, active] = zone.kind;
    const label = this._zoneLabel(zone);
    const since = status === "bypassed" ? e.bypass.state : e.zone_opening.state;
    const out = e.bypass?.state.state === "on";
    return h("div", { class: `zone ${status}` },
      h("button", { class: "m", onclick: () => this._more(e.zone_opening.id) },
        icon(status === "bypassed" ? "mdi:shield-off-outline" : status === "open" || status === "alarm" ? active : idle),
        h("span", {}, h("b", {}, name), h("small", {}, h("em", {}, label), status !== "unknown" && ` · ${this._ago(since.last_changed)}`))),
      e.bypass && h("button", { class: "x", title: out ? t.unbypass : t.bypass, "aria-label": `${out ? t.unbypass : t.bypass}: ${name}`, "aria-pressed": String(out),
        disabled: Boolean(this._busy) || missing(e.bypass.state),
        onclick: () => this._switch(e.bypass, out ? t.askUnbypass(name) : t.askBypass(name), !out) }, icon(out ? "mdi:eye-off-outline" : "mdi:eye-outline")));
  }

  _events(e) {
    const t = this._t;
    const recent = e.panel_event.state.attributes.recent || [];
    const press = (item, question, detail) => () => this._ask(question, detail, () => this._call("send", "button", "press", { entity_id: item.id }));
    // "unknown" is a button that nobody has pressed yet.
    const usable = (item) => item && item.state.state !== "unavailable";
    const buttons = [
      recent.length > 0 && usable(e.clear_events) && h("button", { class: "chip", disabled: Boolean(this._busy), onclick: press(e.clear_events, t.askEvents, t.askEventsMore) }, icon("mdi:playlist-remove"), t.clearEvents),
      usable(e.clear_alarm_memory) && h("button", { class: "chip", disabled: Boolean(this._busy), onclick: press(e.clear_alarm_memory, t.askMemory, t.askMemoryMore) }, icon("mdi:bell-cancel-outline"), t.clearMemory),
    ].filter(Boolean);
    if (!recent.length && !buttons.length) return null;
    const icons = { armed: "mdi:shield-lock", disarmed: "mdi:shield-off-outline", alarm: "mdi:bell-ring", access: "mdi:account-key", other: "mdi:information-outline" };
    return h("div", {}, h("div", { class: "top" }, h("h3", {}, t.events), h("div", { class: "row" }, buttons)),
      recent.length === 0 ? h("div", { class: "quiet" }, t.noEvents) : h("ol", {}, recent.slice(0, 6).map((ev) =>
      h("li", { class: ev.kind }, icon(icons[ev.kind] || icons.other),
        h("span", {}, [ev.text || t[ev.kind], ev.partition, ev.who].filter((v, i, all) => v && all.indexOf(v) === i).join(" · ")),
        h("time", {}, this._when(ev.time))))));
  }
}

if (!customElements.get("bentel-absoluta-card")) {
  customElements.define("bentel-absoluta-card", BentelAbsolutaCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "bentel-absoluta-card",
    name: "Bentel Absoluta",
    description: "Alarma, particiones, sensores y avisos de tu central.",
    preview: true,
    documentationURL: "https://github.com/DIAZGZA/ha-bentel-absoluta",
  });
}
