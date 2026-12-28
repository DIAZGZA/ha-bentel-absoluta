"use strict";
/* Everything that arrives from a panel is written with textContent, never as HTML. */
const $ = (id) => document.getElementById(id);
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...children.flat().filter((c) => c != null && c !== false));
  return el;
}

const VISTAS = { monitor: "Monitor", abonados: "Abonados", historico: "Histórico", comunicaciones: "Comunicaciones", absoluta: "Absoluta", ajustes: "Ajustes" };
const CATEGORIAS = { alarma: "Alarma", averia: "Avería", armado: "Armado", desarmado: "Desarmado", anulacion: "Anulación", prueba: "Prueba", info: "Información" };
const RESULTADOS = { falsa: "Falsa alarma", real: "Alarma real", averia: "Avería resuelta", prueba: "Prueba", recuperada: "Recuperada sola", baja: "Abonado dado de baja" };
const TIPOS = { alarma: { texto: "Alarma", prioridad: 1 }, conexion: { texto: "Sin comunicación", prioridad: 2 }, averia: { texto: "Avería", prioridad: 3 } };
let estado = null, vista = "monitor", abierta = null, desfase = 0;
let filtro = { texto: "", categoria: "", abonado: "" };
let sonido = localStorage.getItem("cra-sonido") !== "no";

const ahora = () => Date.now() / 1000 + desfase;
const hora = (ts) => new Date(ts * 1000).toLocaleString("es-ES", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
const reloj = (ts) => new Date(ts * 1000).toLocaleTimeString("es-ES");
function hace(ts) {
  if (!ts) return "nunca";
  const s = Math.max(0, ahora() - ts);
  if (s < 60) return "hace un momento";
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`;
  return `hace ${Math.floor(s / 86400)} días`;
}
function duracion(s) {
  s = Math.max(0, Math.floor(s));
  const dos = (n) => String(n).padStart(2, "0");
  return s < 3600 ? `${dos(Math.floor(s / 60))}:${dos(s % 60)}` : s < 86400 ? `${Math.floor(s / 3600)} h ${dos(Math.floor(s / 60) % 60)} min` : `${Math.floor(s / 86400)} d`;
}
/* A clock that counts since a moment; a single timer moves them all. */
const contador = (ts) => h("span", { class: "contador", "data-desde": ts }, duracion(ahora() - ts));
setInterval(() => document.querySelectorAll(".contador").forEach((c) => (c.textContent = duracion(ahora() - c.dataset.desde))), 1000);

const etiqueta = (clase, texto) => h("span", { class: "etiqueta " + clase }, texto);
const boton = (texto, onclick, clase = "", extra = {}) => h("button", { type: "button", class: clase, onclick, ...extra }, texto);
const bloque = (titulo, ...hijos) => h("section", { class: "bloque" }, h("h2", {}, titulo), ...hijos);
const vacio = (...t) => h("div", { class: "vacio" }, ...t);

async function api(ruta, metodo = "GET", datos) {
  let r;
  try {
    r = await fetch("api/" + ruta, { method: metodo, headers: { "X-CRA": "1", "Content-Type": "application/json" }, body: datos ? JSON.stringify(datos) : undefined });
  } catch { throw new Error("La receptora no responde"); }
  const texto = await r.text();
  let cuerpo = {};
  try { cuerpo = texto ? JSON.parse(texto) : {}; } catch { /* a proxy error page */ }
  if (!r.ok) throw new Error(cuerpo.error || `La receptora ha contestado con un error (${r.status})`);
  return cuerpo;
}
let relojAviso;
function avisar(texto) {
  $("aviso").textContent = texto; $("aviso").hidden = false;
  clearTimeout(relojAviso); relojAviso = setTimeout(() => ($("aviso").hidden = true), 5000);
}
/* Runs an action from a button: blocks it meanwhile and reports any problem. */
const accion = (fn) => async (ev) => {
  const b = ev.currentTarget; ev.preventDefault?.(); b.disabled = true;
  try { await fn(ev); } catch (e) { avisar(e.message); } finally { b.disabled = false; }
};
const enviar = (fn) => async (ev) => { ev.preventDefault(); try { await fn(ev.target); } catch (e) { avisar(e.message); } };

/* ── sound ── */
let audio;
function pitar() {
  if (!sonido) return;
  try {
    audio ??= new AudioContext(); audio.resume();
    [0, .3, .6].forEach((t, i) => {
      const o = audio.createOscillator(), g = audio.createGain(), x = audio.currentTime + t;
      o.frequency.value = i % 2 ? 660 : 880; g.gain.setValueAtTime(.25, x); g.gain.exponentialRampToValueAtTime(.001, x + .25);
      o.connect(g).connect(audio.destination); o.start(x); o.stop(x + .26);
    });
  } catch { /* the browser needs a click first */ }
}
setInterval(() => { if (estado?.incidencias.some((i) => i.tipo === "alarma" && i.estado === "abierta")) pitar(); }, 4000);
function pintarSonido() { $("sonido").textContent = sonido ? "Sonido activado" : "Sonido apagado"; $("sonido").setAttribute("aria-pressed", sonido); }
$("sonido").onclick = () => { sonido = !sonido; localStorage.setItem("cra-sonido", sonido ? "si" : "no"); pintarSonido(); pitar(); };

/* ── monitor: the queue ── */
/* Not attended first, then by priority, and the oldest before the rest. */
const orden = (a, b) => (a.estado === "atendida") - (b.estado === "atendida") || TIPOS[a.tipo].prioridad - TIPOS[b.tipo].prioridad || a.abierta - b.abierta;
const marcador = (valor, texto, clase = "") => h("div", { class: "marcador " + clase }, h("strong", {}, valor), h("span", {}, texto));
async function verMonitor() {
  const inc = [...estado.incidencias].sort(orden), ab = estado.abonados;
  const cuantas = (t) => inc.filter((i) => i.tipo === t && i.estado === "abierta").length;
  const perdidos = ab.filter((a) => a.perdido).length, alarmas = cuantas("alarma"), otras = cuantas("conexion") + cuantas("averia");
  const ultimos = (await api("eventos")).slice(0, 15);
  return [
    h("div", { class: "marcadores" },
      marcador(alarmas, "Alarmas sin atender", alarmas ? "mal" : ""),
      marcador(inc.filter((i) => i.estado === "atendida").length, "En gestión"),
      marcador(otras, "Averías y cortes", otras ? "ojo" : ""),
      marcador(`${ab.length - perdidos}/${ab.length}`, "Abonados en línea", perdidos ? "ojo" : ab.length ? "bien" : ""),
      marcador(ab.filter((a) => a.armado === "armado").length, "Centrales armadas")),
    bloque("Cola de incidencias", inc.length
      ? h("div", { class: "tabla" }, h("table", { class: "cola" },
        h("thead", {}, h("tr", {}, ["Prioridad", "Espera", "Abonado", "Incidencia", "Estado", ""].map((t) => h("th", {}, t)))),
        h("tbody", {}, inc.map((i) => h("tr", { class: `p${TIPOS[i.tipo].prioridad} ${i.estado}` },
          h("td", {}, h("span", { class: "prioridad" }, TIPOS[i.tipo].prioridad), " ", TIPOS[i.tipo].texto, i.prueba ? " (simulacro)" : ""),
          h("td", { class: "hora" }, contador(i.abierta)),
          h("td", {}, h("strong", {}, i.nombre), ` ${i.numero}`),
          h("td", {}, i.texto, i.avisos > 1 ? h("span", { class: "tenue" }, ` ${i.avisos} señales`) : null),
          h("td", {}, i.estado === "atendida" ? etiqueta("ojo", `La lleva ${i.atendida_por}`) : etiqueta(i.tipo === "alarma" ? "alarma" : "averia", "Sin atender")),
          h("td", {}, i.estado === "abierta"
            ? boton("Atender", accion(async () => { await api(`incidencias/${i.id}/atender`, "POST", {}); await gestionar(i.id); }))
            : boton("Abrir", () => gestionar(i.id), "suave")))))))
      : ab.length ? vacio("No hay nada pendiente.") : vacio(h("p", {}, "Da de alta la primera central para empezar a recibir señales."), boton("Añadir abonado", () => editar()))),
    ab.length ? bloque("Abonados", h("div", { class: "rejilla" }, ab.map(fichaCorta))) : null,
    bloque("Últimas señales", tabla(ultimos)),
  ];
}
function estadoArmado(a) {
  const t = { armado: "Armada", desarmado: "Desarmada", parcial: "Parcial" }[a.armado];
  return t ? etiqueta(a.armado === "desarmado" ? "info" : "armado", t) : etiqueta("info", "Sin datos");
}
function fichaCorta(a) {
  return h("article", { class: "ficha" + (a.perdido ? " ojo" : "") },
    h("div", { class: "cabeza" }, h("h3", {}, a.nombre), estadoArmado(a)),
    h("p", { class: "tenue" }, a.perdido ? "Sin comunicación, última señal " : "Última señal ", hace(a.ultima_senal)),
    a.en_prueba ? h("p", {}, etiqueta("ojo", "En mantenimiento")) : null,
    Object.keys(a.camaras).length || a.voz_modo ? h("div", { class: "acciones" }, botonCamaras(a), botonVoz(a)) : null);
}

/* ── cameras and voice ── */
const botonCamaras = (a) => Object.keys(a.camaras).length ? boton("Ver cámaras", () => verCamaras(a), "suave") : null;
function botonVoz(a, apuntar) {
  if (!a.voz_modo) return null;
  const n = a.voz.replaceAll(" ", "");
  const url = { ha: `${estado.ajustes.panel_voz}?call=${encodeURIComponent(n)}`, sip: "sip:" + n, tel: "tel:" + n }[a.voz_modo];
  if (a.voz_modo === "ha" && telefono()) return boton("Hablar con la casa", () => { apuntar?.(); hablar(a, n); }, "suave");
  /* Inside Home Assistant this page is a frame: without SIP Core at hand, the call needs its own window. */
  return h("a", { class: "boton suave", href: url, target: a.voz_modo === "ha" ? "_blank" : "_top", rel: "noopener", onclick: apuntar }, "Hablar con la casa");
}
/* SIP Core lives in the Home Assistant page around this one. */
function telefono() {
  try { return window.parent !== window && window.parent.sipCore?.startCall ? window.parent.sipCore : null; } catch { return null; }
}
function hablar(a, numero) {
  const sip = telefono(), fuera = window.parent;
  if (!sip?.ua?.isRegistered?.()) return avisar("SIP Core no está conectado a la centralita.");
  if (sip.RTCSession) return avisar("Ya hay otra llamada en curso.");
  let empezada = false, contestada = false, modo = "", conPin = false;
  const texto = h("p", { role: "status" }, "Llamando…");
  const teclas = (t) => {
    /* SIP Core's own default is SIP INFO, which many PBX ignore. */
    try { sip.RTCSession.sendDTMF(t, { transportType: "RFC2833", duration: 160, interToneGap: 120 }); return true; } catch { return false; }
  };
  const pin = h("input", { type: "password", inputmode: "numeric", autocomplete: "off", maxlength: 8, required: true, pattern: "[0-9]+" });
  const escuchar = boton("Escuchar", () => { if (teclas("1")) { modo = "escuchar"; pintar(); } }, "suave");
  const charlar = boton("Hablar y escuchar", () => { if (teclas(modo ? "2" : "12")) { modo = "hablar"; pintar(); } }, "suave");
  const pintar = () => {
    escuchar.disabled = !conPin || modo === "escuchar"; charlar.disabled = !conPin || modo === "hablar";
    escuchar.setAttribute("aria-pressed", modo === "escuchar"); charlar.setAttribute("aria-pressed", modo === "hablar");
  };
  const central = a.bentel ? h("div", {},
    h("form", { class: "marcar", onsubmit: (ev) => {
      ev.preventDefault();
      if (teclas(`#${pin.value}#`)) { conPin = true; modo = ""; pin.value = ""; pintar(); }
    } }, h("label", {}, "PIN de un usuario de la central", pin, h("small", {}, "Se envía como teclas del teléfono y no se guarda. El del usuario número 1 no sirve por teléfono.")), h("button", {}, "Enviar PIN")),
    h("div", { class: "acciones" }, escuchar, charlar)) : null;
  const teclado = h("details", { open: !a.bentel }, h("summary", {}, "Teclado"), h("div", { class: "teclado" }, [..."123456789*0#"].map((t) => boton(t, () => teclas(t), "suave"))));
  const mandos = h("div", { hidden: true }, central, teclado);
  const ventana = $("ventana");
  const cambio = () => {
    const s = sip.RTCSession;
    if (s) {
      empezada = true; contestada = !!s.isEstablished(); mandos.hidden = !contestada;
      texto.textContent = contestada ? `En llamada, ${sip.callDuration}` : "Llamando…";
    } else if (empezada) {
      mandos.hidden = true; empezada = false;
      texto.textContent = contestada ? "Llamada terminada." : "La llamada no ha salido. Comprueba el micrófono, la extensión y que la central conteste.";
    }
  };
  const sucesos = ["sipcore-update", "sipcore-call-ended"];
  sucesos.forEach((s) => fuera.addEventListener(s, cambio));
  pintar();
  abrir(h("div", {}, h("h2", {}, `Hablar con ${a.nombre}`), texto, mandos, h("div", { class: "acciones" }, boton("Colgar y cerrar", () => ventana.close()))));
  ventana.addEventListener("close", () => { sucesos.forEach((s) => fuera.removeEventListener(s, cambio)); if (sip.RTCSession) sip.endCall(); }, { once: true });
  sip.startCall(numero).catch(() => { texto.textContent = "La llamada no ha salido. Comprueba el micrófono."; });
}
function verCamaras(a) {
  const fotos = Object.keys(a.camaras).map((id) => {
    const nombre = estado.ha.camaras[id]?.nombre || id;
    const img = h("img", { alt: "", class: "directo" }), pie = h("figcaption", {}, nombre);
    const otra = (ms) => setTimeout(() => { if (img.isConnected) img.src = `api/abonados/${a.id}/camara/${id}?t=${Date.now()}`; }, ms);
    img.onload = () => { pie.className = ""; pie.textContent = `${nombre}, ${reloj(ahora())}`; otra(1000); };
    img.onerror = () => { pie.className = "mal"; pie.textContent = `${nombre}: no responde`; otra(5000); };
    otra(0);
    return h("figure", {}, img, pie);
  });
  abrir(h("div", {}, h("h2", {}, `Cámaras de ${a.nombre}`), h("div", { class: "fotos grandes" }, fotos),
    h("p", { class: "ayuda" }, "La imagen se renueva cada segundo. No se graba."),
    h("div", { class: "acciones" }, botonVoz(a), boton("Cerrar", () => $("ventana").close(), "suave"))), true);
}
const ampliar = (f) => abrir(h("div", {}, h("img", { class: "directo", src: `api/fotos/${f.id}`, alt: f.nombre }),
  h("p", {}, `${f.nombre}, ${hora(f.ts)}`), boton("Cerrar", () => $("ventana").close(), "suave")), true);
const galeria = (fotos) => h("div", { class: "fotos" }, fotos.map((f) => h("figure", {},
  h("button", { type: "button", class: "foto", "aria-label": `Ampliar la foto de ${f.nombre}`, onclick: () => ampliar(f) },
    h("img", { src: `api/fotos/${f.id}`, alt: "", loading: "lazy" })),
  h("figcaption", {}, `${f.nombre}, ${reloj(f.ts)}`))));

/* ── one incident: the operator's desk ── */
function gestionar(id) { abierta = id; return ir("incidencia"); }
async function verIncidencia() {
  const { incidencia: i, abonado: a, eventos, bitacora, fotos, anteriores } = await api("incidencias/" + abierta);
  const cerrada = i.estado === "cerrada", tipo = TIPOS[i.tipo];
  const apuntar = (que, texto) => api(`incidencias/${i.id}/bitacora`, "POST", { tipo: que, texto });
  const pasos = (a?.notas || "").split("\n").map((p) => p.trim()).filter(Boolean);
  const hechos = new Map(bitacora.filter((b) => b.tipo === "paso").map((b) => [b.texto, b]));
  const llamada = (c, r) => accion(async () => { await apuntar("llamada", `${c.nombre}: ${r}`); await cargar(); });
  return [
    h("div", { class: `mando p${tipo.prioridad} ${i.estado}` },
      h("div", {}, h("p", { class: "sobre" }, (i.prueba ? "Simulacro, " : "") + `${tipo.texto}, prioridad ${tipo.prioridad}`),
        h("h2", {}, `${i.nombre} (${i.numero})`), h("p", {}, i.texto),
        a?.direccion ? h("p", { class: "tenue" }, a.direccion) : null),
      h("div", { class: "tiempo" }, cerrada ? h("span", { class: "contador-fijo" }, duracion(i.cerrada - i.abierta)) : contador(i.abierta),
        h("span", { class: "tenue" }, cerrada ? `Cerrada por ${i.cerrada_por || "la receptora"}` : i.estado === "atendida" ? `La lleva ${i.atendida_por}` : "Sin atender")),
      h("div", { class: "acciones" },
        i.estado === "abierta" ? boton("Atender", accion(() => api(`incidencias/${i.id}/atender`, "POST", {}).then(cargar))) : null,
        a ? botonCamaras(a) : null, a ? botonVoz(a, () => { if (!cerrada) apuntar("llamada", "Abre la voz con la casa").catch(() => {}); }) : null,
        cerrada ? null : boton("Cerrar incidencia", () => cerrar(i), i.estado === "abierta" ? "suave" : ""),
        boton("Volver", () => ir(cerrada ? "historico" : "monitor"), "suave"))),
    cerrada ? h("p", { class: "nota" }, `Resultado: ${RESULTADOS[i.resultado] || i.resultado}. ${i.notas}`) : null,
    h("div", { class: "mesa" },
      h("div", {},
        bloque("Plan de acción", pasos.length ? h("ol", { class: "pasos" }, pasos.map((p) => {
          const hecho = hechos.get(p);
          return h("li", { class: hecho ? "hecho" : "" }, h("label", { class: "marca" },
            h("input", { type: "checkbox", checked: !!hecho, disabled: !!hecho || cerrada, onchange: async (ev) => {
              try { await apuntar("paso", p); await cargar(); } catch (e) { ev.target.checked = false; avisar(e.message); } } }),
            h("span", {}, p, hecho ? h("span", { class: "tenue" }, ` ${hecho.quien}, ${reloj(hecho.ts)}`) : null)));
        })) : vacio("Este abonado no tiene plan. Se escribe en su ficha, un paso por línea.")),
        bloque("Contactos, por orden", a?.contactos.length ? h("ol", { class: "contactos" }, a.contactos.map((c) => h("li", {},
          h("div", {}, h("strong", {}, c.nombre), c.nota ? h("span", { class: "tenue" }, ` ${c.nota}`) : null, c.telefono ? h("div", { class: "tenue" }, c.telefono) : null),
          h("div", { class: "acciones" },
            c.telefono ? h("a", { class: "boton", href: "tel:" + c.telefono.replaceAll(" ", ""), target: "_top" }, "Llamar") : null,
            cerrada ? null : boton("Contesta", llamada(c, "contesta"), "suave"), cerrada ? null : boton("No contesta", llamada(c, "no contesta"), "suave")))))
          : vacio("Este abonado no tiene contactos.")),
        bloque("Bitácora",
          bitacora.length ? h("ol", { class: "bitacora" }, bitacora.map((b) => h("li", {}, h("span", { class: "tenue" }, `${reloj(b.ts)}, ${b.quien}`),
            h("div", {}, ({ paso: "Hecho: ", llamada: "Llamada: " }[b.tipo] || "") + b.texto)))) : h("p", { class: "tenue" }, "Todavía no hay nada apuntado."),
          cerrada ? null : h("form", { class: "linea", onsubmit: enviar(async (f) => { await apuntar("nota", f.texto.value); f.texto.blur(); await cargar(); }) },
            h("input", { name: "texto", maxlength: 1000, required: true, "aria-label": "Apuntar en la bitácora", placeholder: "Apuntar lo que pasa" }), h("button", {}, "Apuntar")))),
      h("div", {},
        a && Object.keys(a.camaras).length ? bloque("Fotos de la alarma", fotos.length ? galeria(fotos) : vacio(i.tipo === "alarma" ? "No hay fotos de esta alarma." : "Solo se hacen fotos cuando hay una alarma.")) : null,
        bloque("Señales", tabla(eventos, true)),
        bloque("Alarmas anteriores", anteriores.length ? h("ul", { class: "lista" }, anteriores.map((x) => h("li", {},
          h("button", { type: "button", class: "enlace", onclick: () => gestionar(x.id) }, hora(x.abierta)), ` ${x.texto}. ${RESULTADOS[x.resultado] || "Sin cerrar"}`))) : vacio("Es la primera de este abonado.")))),
  ];
}
function cerrar(i) {
  const f = h("form", { onsubmit: enviar(async () => {
      await api(`incidencias/${i.id}/cerrar`, "POST", { resultado: f.resultado.value, notas: f.notas.value });
      $("ventana").close(); await ir("monitor");
    }) },
    h("h2", {}, `Cerrar la incidencia de ${i.nombre}`),
    h("label", {}, "Cómo ha terminado", h("select", { name: "resultado" }, ["falsa", "real", "averia", "prueba"].map((k) =>
      h("option", { value: k, selected: k === (i.prueba ? "prueba" : i.tipo === "alarma" ? "falsa" : "averia") }, RESULTADOS[k])))),
    h("label", {}, "Informe", h("textarea", { name: "notas", maxlength: 2000, placeholder: "Causa y qué se ha hecho" })),
    h("p", { class: "ayuda" }, "Cerrar la incidencia no desarma la central ni para la sirena."),
    h("div", { class: "acciones" }, h("button", {}, "Cerrar incidencia"), boton("Cancelar", () => $("ventana").close(), "suave")));
  abrir(f);
}

/* ── history ── */
function tabla(filas, corta) {
  if (!filas.length) return vacio("No hay señales.");
  return h("div", { class: "tabla" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Hora", corta ? null : "Abonado", "Suceso", "Zona o usuario", "Protocolo"].filter(Boolean).map((t) => h("th", {}, t)))),
    h("tbody", {}, filas.map((e) => h("tr", { title: e.crudo || null },
      h("td", { class: "hora" }, corta ? reloj(e.ts) : hora(e.ts)),
      corta ? null : h("td", {}, `${e.nombre} (${e.numero})`),
      h("td", {}, etiqueta(e.categoria, (e.prueba ? "Prueba · " : "") + CATEGORIAS[e.categoria]), " ", e.texto + (e.fin ? " (fin)" : "")),
      h("td", {}, [e.zona, e.usuario, e.area && `Área ${e.area}`].filter(Boolean).join(", ")),
      h("td", { class: "tenue" }, `${e.protocolo} ${e.codigo}`))))));
}
async function verHistorico() {
  const caja = h("div"), mas = boton("Ver más antiguas", null, "suave", { hidden: true }), csv = h("a", { class: "boton suave" }, "Descargar para Excel");
  let filas = [];
  const consulta = (antes) => new URLSearchParams(Object.entries({ ...filtro, antes: antes || "" }).filter(([, v]) => v)).toString();
  const buscar = async (antes) => {
    const nuevas = await api("eventos?" + consulta(antes));
    filas = antes ? filas.concat(nuevas) : nuevas;
    caja.replaceChildren(tabla(filas)); mas.hidden = nuevas.length < 100; csv.href = "api/eventos.csv?" + consulta();
  };
  let espera;
  const cambia = (k) => (ev) => { filtro[k] = ev.target.value; clearTimeout(espera); espera = setTimeout(() => buscar().catch((e) => avisar(e.message)), 300); };
  mas.onclick = accion(() => buscar(filas.at(-1).id));
  await buscar();
  const cerradas = await api("cerradas");
  return [
    bloque("Incidencias cerradas", cerradas.length ? h("div", { class: "tabla" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Hora", "Abonado", "Incidencia", "Resultado", "Duración", ""].map((t) => h("th", {}, t)))),
      h("tbody", {}, cerradas.slice(0, 30).map((i) => h("tr", {}, h("td", { class: "hora" }, hora(i.abierta)), h("td", {}, i.nombre),
        h("td", {}, i.texto), h("td", {}, etiqueta(i.resultado === "real" ? "alarma" : "info", RESULTADOS[i.resultado] || i.resultado)),
        h("td", { class: "hora" }, duracion(i.cerrada - i.abierta)), h("td", {}, boton("Ver", () => gestionar(i.id), "suave")))))))
      : vacio("Todavía no se ha cerrado ninguna.")),
    bloque("Señales recibidas", h("div", { class: "barra" },
      h("label", {}, "Buscar", h("input", { type: "search", value: filtro.texto, oninput: cambia("texto") })),
      h("label", {}, "Tipo", h("select", { onchange: cambia("categoria") }, h("option", { value: "" }, "Todos"), Object.entries(CATEGORIAS).map(([k, t]) => h("option", { value: k, selected: filtro.categoria === k }, t)))),
      h("label", {}, "Abonado", h("select", { onchange: cambia("abonado") }, h("option", { value: "" }, "Todos"), estado.abonados.map((a) => h("option", { value: a.id, selected: filtro.abonado === String(a.id) }, a.nombre)))),
      csv), caja, h("div", { class: "acciones" }, mas)),
  ];
}

/* ── accounts ── */
const viaDe = (a) => (a.origen === "ha" ? "Home Assistant" : a.cifrado ? `Red, ${a.cifrado}` : "Red, sin cifrar") + (a.telefono ? " y línea telefónica" : "");
function verAbonados() {
  return [
    h("div", { class: "acciones arriba" }, boton("Añadir abonado", () => editar())),
    estado.abonados.length ? h("div", { class: "rejilla" }, estado.abonados.map((a) => h("article", { class: "ficha" },
      h("div", { class: "cabeza" }, h("h3", {}, a.nombre), etiqueta("info", a.numero)),
      a.direccion ? h("p", {}, a.direccion) : null,
      h("dl", {}, [["Señal", viaDe(a)], ["Estado", a.en_prueba ? "En mantenimiento" : a.perdido ? "Sin comunicación" : "En servicio"],
        ["Plan de acción", `${lineas(a.notas).length} pasos`], ["Contactos", a.contactos.length], ["Cámaras", Object.keys(a.camaras).length]]
        .flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
      h("div", { class: "acciones" }, boton("Editar", () => editar(a), "suave"), botonCamaras(a), botonVoz(a),
        boton("Simulacro", accion(() => api(`abonados/${a.id}/simulacro`, "POST", { tipo: "alarma" }).then(() => ir("monitor"))), "suave"),
        a.alexa ? boton("Probar Alexa", accion(() => api(`abonados/${a.id}/alexa`, "POST", {}).then(() => avisar(`Enviado a Alexa: «${a.alexa_frase}»`))), "suave") : null))))
      : vacio("Todavía no hay ninguno."),
  ];
}
const aTexto = (m) => Object.entries(m || {}).map(([k, v]) => `${k} = ${v}`).join("\n");
const lineas = (t) => t.split("\n").map((l) => l.trim()).filter(Boolean);
function aMapa(texto, que) {
  const m = {};
  for (const linea of lineas(texto)) {
    const i = linea.indexOf("=");
    if (i < 1) throw new Error(`En ${que}, escribe cada línea así: 1 = Entrada`);
    m[linea.slice(0, i).trim()] = linea.slice(i + 1).trim();
  }
  return m;
}
function aContacto(linea) {
  const [nombre, telefono, ...nota] = linea.split(";").map((x) => x.trim());
  return { nombre, telefono, nota: nota.join("; ") };
}
function editar(a = {}) {
  const alarmas = { ...Object.fromEntries((a.entidades || []).map((e) => [e, { nombre: e }])), ...estado.ha.alarmas };
  const camaras = { ...Object.fromEntries(Object.keys(a.camaras || {}).map((e) => [e, { nombre: e }])), ...estado.ha.camaras };
  const elegidas = new Set(a.entidades || []), ojos = new Map(Object.entries(a.camaras || {}));
  const seccion = (titulo, abierto, ...hijos) => h("details", { open: abierto }, h("summary", {}, titulo), h("div", {}, ...hijos));
  const soloIp = h("div", { class: "dos" },
    h("label", {}, "Clave de cifrado AES", h("input", { name: "clave", autocomplete: "off", spellcheck: "false", placeholder: a.cifrado ? "Guardada. Escribe otra para cambiarla" : "Vacía: sin cifrar" }),
      h("small", {}, "Igual que en la central. Para AES-128 son 32 cifras hexadecimales o 16 caracteres. También vale AES-192 y AES-256.")),
    a.cifrado ? h("label", { class: "marca" }, h("input", { type: "checkbox", name: "quitar_clave" }), "Quitar la clave y aceptar señales sin cifrar") : null);
  const soloHa = h("fieldset", {}, h("legend", {}, "Alarmas de Home Assistant"),
    Object.keys(alarmas).length ? Object.entries(alarmas).map(([id, p]) => h("label", { class: "marca" },
      h("input", { type: "checkbox", checked: elegidas.has(id), onchange: (ev) => ev.target.checked ? elegidas.add(id) : elegidas.delete(id) }),
      h("span", {}, p.nombre, " ", h("span", { class: "tenue" }, id))))
      : h("p", { class: "ayuda" }, estado.ha.conectado ? "Home Assistant no tiene ninguna alarma." : "Sin conexión con Home Assistant."),
    h("label", { class: "marca" }, h("input", { type: "checkbox", name: "bentel", checked: !!a.bentel }), "Es la Bentel Absoluta: usar sus avisos, que dicen la zona y el usuario"));
  const listaCamaras = Object.keys(camaras).length ? Object.entries(camaras).map(([id, c]) => {
    const zonas = h("input", { value: (ojos.get(id) || []).join(", "), placeholder: "Zonas que ve: 1, Cocina", "aria-label": `Zonas que ve ${c.nombre}`, hidden: !ojos.has(id), oninput: (ev) => ojos.set(id, ev.target.value.split(",")) });
    return h("div", { class: "camara" }, h("label", { class: "marca" }, h("input", { type: "checkbox", checked: ojos.has(id), onchange: (ev) => {
      zonas.hidden = !ev.target.checked;
      if (ev.target.checked) ojos.set(id, zonas.value.split(",")); else ojos.delete(id);
    } }), c.nombre), zonas);
  }) : h("p", { class: "ayuda" }, "Home Assistant no tiene cámaras. Añádelas primero allí.");
  const altavoces = { ...(a.alexa ? { [a.alexa]: { nombre: a.alexa } } : {}), ...estado.ha.altavoces };
  const fraseAlexa = h("label", {}, "Qué se le dice a Alexa", h("input", { name: "alexa_frase", value: a.alexa_frase || "", maxlength: 100, placeholder: "llama a Ana" }),
    h("small", {}, "Como lo dirías en voz alta, sin «Alexa». El nombre, igual que en los contactos de la app Alexa."));
  const numeroVoz = h("label", {}, "Número o dirección", h("input", { name: "voz", value: a.voz || "", maxlength: 130 }));
  const mostrar = () => { soloIp.hidden = f.origen.value === "ha"; soloHa.hidden = !soloIp.hidden; numeroVoz.hidden = !f.voz_modo.value; fraseAlexa.hidden = !f.alexa.value; };
  const f = h("form", { novalidate: true, onsubmit: enviar(async () => {
      const datos = { numero: f.numero.value, nombre: f.nombre.value, direccion: f.direccion.value, origen: f.origen.value, supervision: f.supervision.value, notas: f.notas.value,
        clave: f.clave.value, quitar_clave: !!f.quitar_clave?.checked, entidades: [...elegidas], bentel: f.bentel.checked, en_prueba: f.en_prueba.checked,
        telefono: f.telefono.checked, voz_modo: f.voz_modo.value, voz: f.voz.value, alexa: f.alexa.value, alexa_frase: f.alexa_frase.value, camaras: Object.fromEntries(ojos), contactos: lineas(f.contactos.value).map(aContacto),
        zonas: aMapa(f.zonas.value, "Zonas"), usuarios: aMapa(f.usuarios.value, "Usuarios"), areas: aMapa(f.areas.value, "Áreas") };
      await api(a.id ? `abonados/${a.id}` : "abonados", a.id ? "PUT" : "POST", datos);
      $("ventana").close(); await cargar();
    }) },
    h("h2", {}, a.id ? `Editar ${a.nombre}` : "Añadir abonado"),
    seccion("Datos", true, h("div", { class: "dos" },
      h("label", {}, "Nombre", h("input", { name: "nombre", value: a.nombre || "", maxlength: 60, placeholder: "Casa de campo" })),
      h("label", {}, "Número de abonado", h("input", { name: "numero", value: a.numero || "", maxlength: 16, placeholder: "1234" }), h("small", {}, "El mismo que se programa en la central."))),
      h("label", {}, "Dirección", h("input", { name: "direccion", value: a.direccion || "", maxlength: 150 })),
      h("label", { class: "marca" }, h("input", { type: "checkbox", name: "en_prueba", checked: !!a.en_prueba }), "En mantenimiento: apuntar las señales sin abrir incidencias")),
    seccion("Cómo llega la señal", !a.id, h("div", { class: "dos" },
      h("label", {}, "Vía principal", h("select", { name: "origen", onchange: () => mostrar() }, h("option", { value: "ip", selected: a.origen !== "ha" }, "Por red (SIA o Contact ID)"), h("option", { value: "ha", selected: a.origen === "ha" }, "Por Home Assistant"))),
      h("label", {}, "Supervisión, en minutos", h("input", { name: "supervision", type: "number", min: 0, max: 10080, value: a.supervision ?? 10 }), h("small", {}, "Avisa si pasa ese tiempo sin señales. 0 = no vigilar."))),
      soloIp, soloHa,
      h("label", { class: "marca" }, h("input", { type: "checkbox", name: "telefono", checked: !!a.telefono }), "Aceptar también Contact ID por la línea telefónica, con Asterisk")),
    seccion("Plan de acción y contactos", false,
      h("label", {}, "Pasos, uno por línea", h("textarea", { name: "notas", maxlength: 2000, value: a.notas || "", placeholder: "Mirar las cámaras\nLlamar a los contactos por orden\nSi no contesta nadie, llamar al 112" })),
      h("label", {}, "Contactos por orden de llamada", h("textarea", { name: "contactos", value: (a.contactos || []).map((c) => [c.nombre, c.telefono, c.nota].join("; ").replace(/[; ]+$/, "")).join("\n"), placeholder: "Ana; 600 000 000; tiene llaves" }),
        h("small", {}, "Uno por línea: nombre; teléfono; nota."))),
    seccion("Nombres de zonas, usuarios y áreas", false, h("div", { class: "dos" }, [["zonas", "Zonas", "1 = Entrada"], ["usuarios", "Usuarios", "1 = Ana"], ["areas", "Áreas", "1 = Interior"]].map(([k, t, ej]) =>
      h("label", {}, t, h("textarea", { name: k, value: aTexto(a[k]), placeholder: ej }))))),
    seccion("Cámaras y voz", false,
      h("fieldset", {}, h("legend", {}, "Cámaras de Home Assistant"), listaCamaras, h("p", { class: "ayuda" }, "Al saltar una alarma se guardan cinco fotos de cada una. La que ve la zona sale primero.")),
      h("div", { class: "dos" }, h("label", {}, "Hablar con la casa", h("select", { name: "voz_modo", onchange: () => mostrar() },
        [["", "No"], ["ha", "SIP, desde Home Assistant"], ["sip", "SIP, con otra aplicación"], ["tel", "Llamada de teléfono"]].map(([v, t]) => h("option", { value: v, selected: (a.voz_modo || "") === v }, t)))), numeroVoz),
      h("div", { class: "dos" }, h("label", {}, "Llamar por Alexa al saltar la alarma", h("select", { name: "alexa", onchange: () => mostrar() },
        h("option", { value: "" }, "No"), Object.entries(altavoces).sort((x, y) => x[1].nombre.localeCompare(y[1].nombre)).map(([id, e]) => h("option", { value: id, selected: a.alexa === id }, e.nombre))),
        h("small", {}, "Elige un Echo de esa casa, de Alexa Media Player. No llama en los simulacros.")), fraseAlexa)),
    h("div", { class: "acciones" }, h("button", {}, "Guardar"), boton("Cancelar", () => $("ventana").close(), "suave"),
      a.id ? boton("Borrar", accion(async () => {
        if (!confirm(`¿Borrar el abonado ${a.nombre}? Sus señales se conservan.`)) return;
        await api(`abonados/${a.id}`, "DELETE"); $("ventana").close(); await cargar();
      }), "malo") : null));
  mostrar(); abrir(f);
}
function abrir(contenido, ancha) {
  $("ventana").replaceChildren(contenido); $("ventana").className = ancha ? "ancha" : "";
  if (!$("ventana").open) $("ventana").showModal();
}

/* ── communications ── */
const planMarcacion = () => `[cra]
exten => 900,1,AGI(agi://127.0.0.1:4573/${estado.ajustes.clave_telefono})
 same => n,GotoIf($["\${CRA_ALARMA}"="1"]?hablar)
 same => n,Hangup()
 same => n(hablar),Dial(PJSIP/100,45)
 same => n,Hangup()`;
function copiar(texto) {
  if (navigator.clipboard) return navigator.clipboard.writeText(texto);
  getSelection().selectAllChildren($("plan")); document.execCommand("copy"); /* plain http has no clipboard */
}
const disponible = (c) => !["unavailable", "unknown"].includes(c.estado);
async function verComunicaciones() {
  const filas = await api("capturas"), activa = estado.ajustes.captura, tel = estado.telefono, cams = Object.values(estado.ha.camaras);
  return [
    bloque("Centrales", estado.abonados.length ? h("div", { class: "tabla" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Abonado", "Vía", "Última señal", "Supervisión", "Estado"].map((t) => h("th", {}, t)))),
      h("tbody", {}, estado.abonados.map((a) => h("tr", {}, h("td", {}, `${a.nombre} (${a.numero})`), h("td", {}, viaDe(a)), h("td", {}, hace(a.ultima_senal)),
        h("td", {}, a.supervision ? `Cada ${a.supervision} min` : "No se vigila"),
        h("td", {}, a.en_prueba ? etiqueta("ojo", "Mantenimiento") : a.perdido ? etiqueta("alarma", "Sin comunicación") : a.ultima_senal ? etiqueta("armado", "En línea") : etiqueta("info", "Sin señales"))))))) : vacio("Todavía no hay ninguna.")),
    bloque("Señales rechazadas", estado.desconocidos.length ? h("div", { class: "rejilla" }, estado.desconocidos.map((d) => {
      const a = estado.abonados.find((x) => x.numero === d.numero);
      return h("article", { class: "ficha ojo" },
        h("div", { class: "cabeza" }, h("h3", {}, `Abonado ${d.numero}`), etiqueta("ojo", d.veces === 1 ? "1 vez" : `${d.veces} veces`)),
        h("p", {}, d.motivo), h("p", { class: "tenue" }, `${d.protocolo}, desde ${d.ip}, ${hace(d.ts)}`),
        h("div", { class: "acciones" }, boton(a ? "Revisar abonado" : "Dar de alta", () => editar(a || { numero: d.numero, telefono: d.ip === "línea telefónica" })),
          boton("Olvidar", accion(() => api("desconocidos?numero=" + encodeURIComponent(d.numero), "DELETE").then(cargar)), "suave")));
    })) : vacio("Ninguna.")),
    h("div", { class: "mesa" },
      bloque("Enlaces", h("dl", { class: "ficha" }, [["Home Assistant", estado.ha.conectado ? "Conectado" : "Sin conexión"],
        ["Cámaras", `${cams.filter(disponible).length} de ${cams.length} disponibles`],
        ["Línea telefónica", tel.ts ? `${tel.texto}, ${hace(tel.ts)}` : "Sin llamadas desde el arranque"],
        ["SIA DC-09", "Puerto 9500, TCP y UDP"]].flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]))),
      bloque("Línea telefónica con Asterisk", h("div", { class: "ficha" },
        h("p", {}, "La central llama al número 900 de Asterisk. Copia esto al final de ", h("code", {}, "extensions.conf"), " y activa el puerto 4573 en la pestaña Configuración de esta aplicación."),
        h("pre", { id: "plan" }, planMarcacion()), h("div", { class: "acciones" }, boton("Copiar", accion(async () => { await copiar(planMarcacion()); avisar("Copiado"); }), "suave"))))),
    bloque("Escucha Fibro",
      h("p", { class: "nota ojo" }, "En pruebas. La receptora ya entiende los eventos Contact ID que llegan por Fibro sin cifrar al puerto 3061, pero todavía no sabe confirmarlos. No lo uses como única vía de aviso."),
      h("label", { class: "marca" }, h("input", { type: "checkbox", checked: !!estado.ajustes.fibro_respuestas, onchange: accion((e) => api("ajustes", "PUT", { ...estado.ajustes, fibro_respuestas: e.target.checked }).then(cargar)) }),
        " Contestar a la central (experimento): mantiene la conexión y busca la confirmación de los eventos. Úsalo solo con una central que no proteja nada."),
      h("div", { class: "acciones" }, boton(activa ? "Dejar de escuchar" : "Empezar a escuchar", accion(() => api("ajustes", "PUT", { ...estado.ajustes, captura: !activa }).then(cargar)), "suave"),
        filas.length ? h("a", { class: "boton suave", href: "api/capturas.txt" }, "Descargar capturas") : null,
        filas.length ? boton("Borrar", accion(() => confirm("¿Borrar todas las capturas?") ? api("capturas", "DELETE").then(cargar) : null), "malo") : null),
      filas.length ? null : h("p", { class: "tenue" }, activa ? "Escuchando: todavía no ha llegado ningún paquete. Cuando llegue alguno podrás descargarlo aquí." : "La escucha está apagada y no hay capturas guardadas."),
      filas.slice(0, 30).map((c) => h("article", { class: "ficha" }, h("p", { class: "tenue" }, `${hora(c.ts)}, ${c.ip}, ${c.sentido === "llega" ? "llega" : c.sentido}, ${c.bytes} bytes`), h("pre", {}, c.hex), h("pre", { class: "tenue" }, c.letras)))),
  ];
}

/* ── settings ── */
function verAjustes() {
  const a = estado.ajustes;
  const f = h("form", { class: "ficha estrecho", onsubmit: enviar(async () => {
      await api("ajustes", "PUT", { captura: a.captura, tolerancia: f.tolerancia.value, conservar_dias: f.dias.value, panel_voz: f.panel_voz.value, moviles: f.moviles.value.split("\n") });
      await cargar(); avisar("Ajustes guardados");
    }) },
    h("label", {}, "Móviles que reciben los avisos, uno por línea", h("textarea", { name: "moviles", value: a.moviles.join("\n"), placeholder: "mobile_app_iphone_de_ana" }),
      h("small", {}, "Se encuentran en Herramientas para desarrolladores, Acciones, buscando «mobile_app». Déjalo vacío si ya te avisa otra automatización.")),
    h("label", {}, "Panel de Home Assistant con el teléfono SIP", h("input", { name: "panel_voz", value: a.panel_voz }), h("small", {}, "Solo se abre si SIP Core no está cargado en esta página.")),
    h("div", { class: "dos" },
      h("label", {}, "Desfase de hora admitido, en segundos", h("input", { name: "tolerancia", type: "number", min: 20, max: 3600, value: a.tolerancia }), h("small", {}, "Solo para señales cifradas. Evita que alguien repita una antigua.")),
      h("label", {}, "Días que se guardan señales y fotos", h("input", { name: "dias", type: "number", min: 7, max: 3650, value: a.conservar_dias }))),
    h("div", { class: "acciones" }, h("button", {}, "Guardar"),
      a.moviles.map((m) => boton(`Probar ${m}`, accion(() => api("probar_movil", "POST", { movil: m }).then(() => avisar("Aviso de prueba enviado"))), "suave"))));
  return [f, verTraspaso()];
}
/* Moving the data to another receiver. */
function verTraspaso() {
  const mandar = async (ruta, cuerpo, cabeceras = {}) => {
    let r;
    try { r = await fetch("api/" + ruta, { method: "POST", headers: { "X-CRA": "1", ...cabeceras }, body: cuerpo }); }
    catch { throw new Error("La receptora no responde"); }
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `La receptora ha contestado con un error (${r.status})`);
    return r;
  };
  const secreto = (name) => h("input", { name, type: "password", autocomplete: "new-password" });
  const exportar = h("form", { class: "ficha", onsubmit: enviar(async () => {
      const clave = exportar.clave.value;
      if (clave !== exportar.otra.value) throw new Error("Las dos contraseñas no son iguales");
      if (!clave && !confirm("Sin contraseña, cualquiera que tenga el archivo verá direcciones, teléfonos y contactos. Tampoco llevará las claves de cifrado. ¿Seguir?")) return;
      const b = exportar.querySelector("button"); b.disabled = true;
      try {
        const r = await mandar("exportar", JSON.stringify({ contrasena: clave, historico: exportar.historico.checked }), { "Content-Type": "application/json" });
        const url = URL.createObjectURL(await r.blob()), nombre = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") || "");
        const a = h("a", { href: url, download: nombre ? nombre[1] : "cra.cra" });
        document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000);
        exportar.clave.value = exportar.otra.value = ""; avisar("Archivo descargado");
      } finally { b.disabled = false; }
    }) },
    h("h3", {}, "Exportar"),
    h("p", {}, "Guarda en un archivo los abonados, sus contactos, cámaras y claves, y los ajustes."),
    h("label", {}, "Contraseña del archivo", secreto("clave"), h("small", {}, "Al menos 8 caracteres. Sin ella no se puede abrir: apúntala.")),
    h("label", {}, "Repite la contraseña", secreto("otra")),
    h("label", { class: "marca" }, h("input", { type: "checkbox", name: "historico", checked: true }), " Incluir el histórico de señales e incidencias (sin fotos)"),
    h("div", { class: "acciones" }, h("button", {}, "Exportar")));
  const importar = h("form", { class: "ficha", onsubmit: enviar(async () => {
      const archivo = importar.archivo.files[0];
      if (!archivo) throw new Error("Elige el archivo");
      const pedir = (aplicar) => {
        const d = new FormData(); d.append("archivo", archivo); d.append("contrasena", importar.clave.value); d.append("aplicar", aplicar);
        return mandar("importar", d).then((r) => r.json());
      };
      const b = importar.querySelector("button"); b.disabled = true;
      try {
        const que = await pedir("0");
        const texto = `Abonados nuevos: ${que.nuevos}\nAbonados que se cambian por los del archivo: ${que.cambiados}\nSeñales: ${que.eventos}\nIncidencias: ${que.incidencias}\n\nLos ajustes se cambian por los del archivo. No se borra nada más.`
          + (que.sin_clave.length ? `\n\nEl archivo no lleva la clave de cifrado de: ${que.sin_clave.join(", ")}. Tendrás que escribirla.` : "");
        if (!confirm(`${texto}\n\n¿Importar?`)) return;
        await pedir("1");
      } finally { b.disabled = false; }
      await ir("abonados"); avisar("Datos importados");
    }) },
    h("h3", {}, "Importar"),
    h("p", {}, "Trae los datos de un archivo exportado. Antes de cambiar nada te dice qué va a hacer."),
    h("label", {}, "Archivo", h("input", { type: "file", name: "archivo", accept: ".cra" })),
    h("label", {}, "Contraseña del archivo", secreto("clave"), h("small", {}, "Déjala vacía si lo exportaste sin contraseña.")),
    h("div", { class: "acciones" }, h("button", {}, "Importar")));
  return bloque("Pasar los datos a otra receptora", h("div", { class: "dos" }, exportar, importar));
}

/* ── Absoluta: control del panel a traves del bridge del add-on BOSS ABS Install ── */
async function verAbsoluta() {
  let s;
  try { s = await api("absoluta"); }
  catch (e) { return [bloque("Central Absoluta", vacio("No pude leer el panel: " + e.message))]; }
  const parts = Object.values(s.partitions || {});
  const avisos = s.troubles || [];
  const estadoPart = (p) => p.alarm ? etiqueta("alarma", "ALARMA")
    : p.armed ? etiqueta("armado", p.away ? "Armado total" : p.stay ? "Armado parcial" : "Armado")
    : etiqueta(p.ready ? "desarmado" : "averia", p.ready ? "Listo" : "No listo");
  const armar = (id, modo) => accion(async () => { await api("absoluta/armar", "POST", { particion: id, modo }); avisar("Orden enviada"); await cargar(); });
  const desarmar = (id) => accion(async () => { await api("absoluta/desarmar", "POST", { particion: id }); avisar("Desarmado"); await cargar(); });
  const borrar = (acc, txt) => accion(async () => { if (!confirm(txt)) return; await api("absoluta/borrar", "POST", { accion: acc }); avisar("Avisos borrados"); await cargar(); });
  const zonasTodas = Object.values(s.zones || {});
  const abiertas = zonasTodas.filter((z) => z.open && !z.bypassed);
  const anuladas = zonasTodas.filter((z) => z.bypassed);
  const anularUna = (z) => accion(async () => { avisar("Anulando (reconecta la central)…"); await api("absoluta/anular", "POST", { zona: z }); avisar("Zona anulada"); await cargar(); });
  const readmitir = (z) => accion(async () => { avisar("Readmitiendo (reconecta la central)…"); await api("absoluta/anular", "POST", { zona: z, anular: false }); avisar("Zona readmitida"); await cargar(); });
  const anularAbiertas = accion(async () => { if (!confirm("¿Anular (bypass) todas las zonas abiertas? Quedarán excluidas del armado hasta que las readmitas. Cada zona reconecta la central, puede tardar.")) return; avisar("Anulando zonas abiertas…"); await api("absoluta/anular", "POST", {}); avisar("Zonas abiertas anuladas"); await cargar(); });
  const enlace = s._slug ? boton("Abrir panel / configuración", () => { try { window.top.location.href = `/hassio/addon/${s._slug}/info`; } catch { location.href = `/hassio/addon/${s._slug}/info`; } }, "suave") : null;
  return [
    bloque("Central Absoluta",
      h("p", { class: s.connected ? "" : "mal" },
        s.connected ? `Conectada (${s.host}:${s.port})` : "Sin conexión con la central (¿apagada, ocupada por BOSS/app?)"),
      h("div", { class: "acciones" }, enlace)),
    bloque("Avisos del panel",
      avisos.length ? h("div", {}, avisos.map((t) => etiqueta("averia", t.name + (t.status === "memory" ? " (memoria)" : "")))) : vacio("Sin avisos activos"),
      h("div", { class: "acciones" },
        boton("Borrar todos los avisos", borrar("all", "¿Borrar TODOS los avisos del panel (fallos, tampers y memoria de alarmas)?")),
        boton("Borrar fallos", borrar("faults", "¿Borrar los fallos memorizados?"), "suave"),
        boton("Borrar tampers", borrar("tampers", "¿Borrar los tampers memorizados?"), "suave"))),
    bloque("Zonas abiertas",
      abiertas.length
        ? h("div", {}, abiertas.map((z) => h("div", { class: "ficha" },
            h("div", {}, h("b", {}, z.label), " ", etiqueta("averia", "abierta")),
            h("div", { class: "acciones" }, boton("Anular", anularUna(z.id), "suave")))))
        : vacio("Ninguna zona abierta"),
      anuladas.length ? h("div", {},
        h("p", { class: "sub" }, "Anuladas (excluidas del armado):"),
        anuladas.map((z) => h("div", { class: "ficha" },
          h("div", {}, h("b", {}, z.label), " ", etiqueta("desarmado", "anulada")),
          h("div", { class: "acciones" }, boton("Readmitir", readmitir(z.id), "suave"))))) : null,
      h("div", { class: "acciones" },
        abiertas.length ? boton("Anular zonas abiertas", anularAbiertas) : null,
        h("span", { class: "sub" }, "Para armar con zonas abiertas también puedes usar «Forzar total»."))),
    bloque("Particiones",
      parts.length ? h("div", { class: "dos" }, parts.map((p) =>
        h("div", { class: "ficha" },
          h("div", {}, h("b", {}, p.label), " ", estadoPart(p)),
          h("div", { class: "acciones" },
            boton("Armar total", armar(p.id, "away"), "suave"),
            boton("Armar parcial", armar(p.id, "stay"), "suave"),
            boton("Forzar total", armar(p.id, "force_away"), "suave"),
            boton("Desarmar", desarmar(p.id), "suave"))))) : vacio("Sin particiones (¿sin conexión?)")),
  ];
}

/* ── drawing and live updates ── */
const DIBUJO = { monitor: verMonitor, incidencia: verIncidencia, historico: verHistorico, abonados: verAbonados, comunicaciones: verComunicaciones, absoluta: verAbsoluta, ajustes: verAjustes };
let turno = 0;
const ir = (v) => { vista = v; return cargar().then(() => scrollTo(0, 0)); };
async function pintar() {
  const pendientes = estado.incidencias.filter((i) => i.estado === "abierta").length, mio = ++turno;
  $("pestanas").replaceChildren(...Object.entries(VISTAS)
    .filter(([k]) => k !== "absoluta" || estado.absoluta)
    .map(([k, t]) => boton(k === "monitor" && pendientes ? `${t} (${pendientes})` : t, () => ir(k), "",
      { "aria-current": k === vista || (k === "monitor" && vista === "incidencia") ? "page" : null })));
  document.title = (pendientes ? `(${pendientes}) ` : "") + "CRA Receptora";
  const contenido = await DIBUJO[vista]();
  if (mio === turno) $("vista").replaceChildren(...contenido.filter(Boolean));
}
async function cargar() {
  try { estado = await api("estado"); desfase = estado.ahora - Date.now() / 1000; await pintar(); }
  catch (e) { avisar(e.message); }
}
/* Do not redraw under somebody who is typing. */
const escribiendo = () => $("vista").contains(document.activeElement) && document.activeElement.matches("input:not([type=checkbox]), select, textarea");
let pendiente;
function refrescar() {
  clearTimeout(pendiente);
  pendiente = setTimeout(async () => {
    if (escribiendo() || vista === "ajustes") { try { estado = await api("estado"); } catch { /* next time */ } } else await cargar();
  }, 250);
}
function enlace(bien) { $("enlace").textContent = bien ? "En directo" : "Sin conexión con la receptora"; $("enlace").className = bien ? "" : "mal"; }
let intentos = 0;
function conectar() {
  const u = new URL("api/vivo", location.href); u.protocol = u.protocol.replace("http", "ws");
  const s = new WebSocket(u);
  s.onopen = () => { if (intentos) cargar(); intentos = 0; enlace(true); };
  s.onmessage = (m) => { const { que, datos } = JSON.parse(m.data); if (que === "incidencia" && datos.nueva && datos.tipo === "alarma") pitar(); refrescar(); };
  s.onclose = () => { enlace(false); setTimeout(conectar, Math.min(1000 * 2 ** intentos++, 20000)); };
}
setInterval(() => { if (estado && ["monitor", "comunicaciones"].includes(vista) && !$("ventana").open) refrescar(); }, 60000);
pintarSonido(); cargar(); conectar();
