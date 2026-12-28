// Pestaña Piloto: sesiones guardadas, vuelta a vuelta. Pestaña Revisión: qué está bien y qué no.
let sesionAbierta = null, sesionVista = "";
const hora = s => new Date(s * 1000).toLocaleString(LOCAL, {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"});
const esCarrera = s => /race|carrera/i.test(s.tipo || "");
const esRally = s => s.tipo === "Rally";
const tipoDe = s => esCarrera(s) ? "Carrera" : esRally(s) ? "Rally" : /qual|clasif/i.test(s.tipo || "") ? "Clasificación" : /prac|warm|libre/i.test(s.tipo || "") ? "Práctica" : /hotlap|time/i.test(s.tipo || "") ? "Contrarreloj" : s.tipo || "–";
const reloj = t => { const ms = Math.round(t * 1000); return `${Math.floor(ms / 60000)}:${(ms % 60000 / 1000).toFixed(3).padStart(6, "0")}`; };

function pintarSesiones(lista) {
  const abierta = lista.find(s => s.id === sesionAbierta);
  if (abierta && !$("sesionCaja").hidden && `${abierta.vueltas} ${abierta.puesto} ${abierta.acabada}` !== sesionVista) abrirSesion(abierta.id, true);
  cambio("sesiones", lista, e => e.replaceChildren(...lista.map(s => {
    const tr = el("tr"), b = el("button", s.circuito || "Sin nombre", "enlace"); b.onclick = () => abrirSesion(s.id);
    const td = el("td"); td.append(b);
    const puesto = !esCarrera(s) ? "–" : !s.acabada ? "Sin acabar" : `${s.puesto || "–"} de ${s.coches || "–"}`;
    tr.append(el("td", hora(s.hora)), td, el("td", s.coche), el("td", tipoDe(s)), el("td", s.vueltas), el("td", s.mejor || "–"), el("td", puesto)); return tr;
  })));
  $("sinSesiones").hidden = lista.length > 0;
}

async function abrirSesion(id, sola) {
  const r = await fetch("/api/sesion?id=" + id, {headers: {"X-Token": TOKEN}}); if (!r.ok) return;
  const s = await r.json(); if (sola && sesionAbierta !== id) return; sesionAbierta = id; $("sesionCaja").hidden = false; sesionVista = `${s.vueltas.length} ${s.puesto} ${s.acabada}`;
  const buenas = s.vueltas.filter(v => v.valida).map(v => v.tiempo), mejor = Math.min(...buenas), normales = buenas.filter(t => t <= mejor * 1.07);
  poner("sesionTitulo", `${s.circuito} · ${s.coche}`);
  const datos = [`${hora(s.hora)}`, `${s.vueltas.length} ${esRally(s) ? (s.vueltas.length === 1 ? "pasada medida" : "pasadas medidas") : "vueltas medidas"}`];
  if (buenas.length) datos.push(`mejor ${reloj(mejor)}`, `media ${reloj(normales.reduce((a, b) => a + b, 0) / normales.length)}`);
  if (s.salida && s.puesto) datos.push(`saliste ${s.salida} y acabaste ${s.puesto}`);
  poner("sesionDatos", datos.join(" · "));
  $("sesionInforme").hidden = !s.informe; $("sesionInforme").textContent = T(s.informe || "");
  poner("sesionMensaje", " "); pintarVueltas($("sesionGrafica"), s.vueltas); if (!sola) $("sesionCaja").scrollIntoView({behavior: "smooth", block: "nearest"});
}

function pintarVueltas(caja, vueltas) {
  if (vueltas.length < 2) return caja.replaceChildren(el("p", "Con dos vueltas o pasadas, aquí sale la gráfica.", "nota"));
  // Una vuelta con un trompo aplastaría a las demás: la escala se queda en las normales y esa se dibuja en el borde.
  const A = 900, H = 200, izq = 74, der = 20, arriba = 14, abajo = 26, t = vueltas.map(v => v.tiempo), min = Math.min(...t), casi = [...t].sort((a, b) => a - b)[Math.floor((t.length - 1) * .8)], tope = Math.min(Math.max(...t), casi + 1.5 * (casi - min)), rango = Math.max(tope - min, .4);
  const x = i => izq + (A - izq - der) * i / (vueltas.length - 1), y = v => arriba + (H - arriba - abajo) * (1 - Math.min(1, (v - min) / rango));
  const s = svg("svg", {viewBox: `0 0 ${A} ${H}`, role: "img", "aria-label": T(`Tiempo por vuelta. La mejor, ${reloj(min)}; la última, ${reloj(t.at(-1))}.`)}); s.style.cssText = "width:100%;height:100%";
  const texto = (px, py, que, ancla) => { const e = svg("text", {x: px, y: py, "font-size": 12, "text-anchor": ancla}); e.style.fill = "#9aa6b4"; e.textContent = que; return e; };
  [0, .5, 1].forEach(k => { const v = min + rango * k; s.append(svg("line", {x1: izq, x2: A - der, y1: y(v), y2: y(v), stroke: "#28313c", "stroke-width": 1}), texto(izq - 8, y(v) + 4, reloj(v), "end")); });
  const cada = Math.ceil(vueltas.length / 12); vueltas.forEach((_, i) => { if (i % cada === 0) s.append(texto(x(i), H - 6, i + 1, "middle")); });
  s.append(svg("polyline", {points: vueltas.map((v, i) => `${x(i)},${y(v.tiempo)}`).join(" "), fill: "none", stroke: AHORA, "stroke-width": 2, "stroke-linejoin": "round"}));
  vueltas.forEach((v, i) => s.append(svg("circle", {cx: x(i), cy: y(v.tiempo), r: 4, fill: v.valida ? AHORA : "#141920", stroke: v.valida ? "#141920" : AHORA, "stroke-width": 2})));
  const guia = svg("line", {y1: arriba, y2: H - abajo, stroke: "#9aa6b4", "stroke-width": 1, opacity: 0}); s.append(guia);
  const consejo = el("div", null, "consejo"); consejo.hidden = true; caja.replaceChildren(s, consejo); trazarse(s);
  s.onpointermove = e => {
    const r = s.getBoundingClientRect(), k = Math.min(r.width / A, r.height / H), ox = (r.width - A * k) / 2, px = (e.clientX - r.left - ox) / k;
    const i = Math.max(0, Math.min(vueltas.length - 1, Math.round((px - izq) / (A - izq - der) * (vueltas.length - 1)))), v = vueltas[i];
    guia.setAttribute("x1", x(i)); guia.setAttribute("x2", x(i)); guia.setAttribute("opacity", .5); consejo.hidden = false;
    consejo.textContent = T(`Vuelta ${i + 1}: ${v.escrito}\n${v.tiempo === min ? "La mejor" : `+${(v.tiempo - min).toFixed(3)} s`}${v.puesto ? ` · puesto ${v.puesto}` : ""}${v.valida ? "" : " · no válida"}`);
    const donde = ox + x(i) * k; consejo.style.left = (donde > r.width / 2 ? donde - consejo.offsetWidth - 12 : donde + 12) + "px"; consejo.style.top = "8px";
  };
  s.onpointerleave = () => { consejo.hidden = true; guia.setAttribute("opacity", 0); };
}

const MARCAS = {bien: "✓", mal: "✕", aviso: "!", espera: "○"}, PALABRAS = {bien: "Bien", mal: "Falla", aviso: "Atención", espera: "Pendiente"};
const ARREGLOS = {modo: ["No es eso, cambiar", () => enviar("/api/revision", {que: "modo"})], entrar: ["Entrar en ChatGPT", () => enviar("/api/revision", {que: "entrar"})], sonido: ["Elegir otro", () => irA("ingeniero")], botones: ["Asignar", () => irA("botones")]};
const irA = t => document.querySelector(`nav button[data-t="${t}"]`).click();

function filaRevision(f) {
  const d = el("div", null, "comprobacion"), m = el("b", MARCAS[f.estado], f.estado), c = el("div"); m.title = T(PALABRAS[f.estado]); m.setAttribute("aria-label", m.title);
  c.append(el("div", f.nombre), el("div", f.detalle, "nota")); d.append(m, c);
  if (ARREGLOS[f.arreglo]) { const b = el("button", ARREGLOS[f.arreglo][0], "boton"); b.onclick = ARREGLOS[f.arreglo][1]; d.append(b); }
  return d;
}

function pintarRevision(r) {
  const antes = pintarRevision.antes || {}; pintarRevision.antes = Object.fromEntries(r.filas.map(f => [f.nombre, f.estado]));
  cambio("comprobaciones", r.filas, e => e.replaceChildren(...r.filas.map((f, i) => {
    const d = filaRevision(f), m = d.firstChild;
    if (antes[f.nombre] !== f.estado) setTimeout(() => animar(m, [{transform: "scale(0) rotate(-40deg)"}, {transform: "scale(1.25)", offset: .7}, {transform: "none"}], 380), i * 45);
    return d;
  })));
}

function pintarVersion(a) {
  const lista = a.estado === "lista", hay = lista || a.plugin;
  poner("versionActual", `Versión ${a.actual_nombre}.`);
  poner("versionEstado", a.plugin ? "La versión nueva ya está puesta, pero falta cambiar el plugin. Se cierra SimHub, Windows te pide permiso y se vuelve a abrir solo." + (a.error ? ` La última vez falló: ${a.error}` : "")
    : lista ? `La versión ${a.nombre} está bajada. ${a.detalle}` : a.detalle);
  $("actualizarYa").hidden = !hay; poner("actualizarYa", a.plugin ? "Cambiar el plugin" : "Actualizar ahora");
  $("buscarVersion").disabled = ["buscando", "bajando"].includes(a.estado); if (document.activeElement !== $("actualizarSola")) $("actualizarSola").checked = a.sola;
  const nuevas = lista ? [`Qué trae la versión ${a.nombre}`, a.notas] : a.novedades.version === a.actual ? [`Qué ha cambiado en la versión ${a.actual_nombre}`, a.novedades.notas] : ["", ""];
  poner("versionNotas", nuevas[1] ? `${nuevas[0]}\n${nuevas[1]}` : " ");
  const h = $("hayNueva"), t = T(a.plugin ? "Falta cambiar el plugin" : lista ? `Versión nueva: ${a.nombre}` : ""); if (h.textContent !== t) { h.textContent = t; if (t) animar(h, [{opacity: 0, transform: "scale(.8)"}, {opacity: 1, transform: "none"}], 300); } h.hidden = !t;
}

addEventListener("DOMContentLoaded", () => {
  const guardar = async (boton, mensaje, datos) => {
    boton.disabled = true; poner(mensaje, "Guardando...");
    try { const r = await (await enviar("/api/revision", datos)).json(); poner(mensaje, r.archivo ? `Guardado en el Escritorio: ${r.archivo}` : "No he podido guardarlo: " + (r.error || "sin motivo")); }
    catch (e) { poner(mensaje, "No he podido guardarlo."); } finally { boton.disabled = false; }
  };
  $("informe").onclick = () => guardar($("informe"), "informeMensaje", {que: "informe"});
  $("avisoTipo").onchange = e => { $("avisoAdjuntar").checked = e.target.value === "fallo"; };
  $("avisoEnviar").onclick = async () => {
    const b = $("avisoEnviar"); b.disabled = true; poner("informeMensaje", "Enviando...");
    try {
      const r = await (await enviar("/api/revision", {que: "aviso", tipo: $("avisoTipo").value, texto: $("avisoTexto").value, contacto: $("avisoContacto").value, adjuntar: $("avisoAdjuntar").checked})).json();
      poner("informeMensaje", r.mensaje || r.error); if (r.mensaje) $("avisoTexto").value = "";
    } catch (e) { poner("informeMensaje", "No he podido enviarlo."); } finally { b.disabled = false; }
  };
  $("sesionCsv").onclick = () => guardar($("sesionCsv"), "sesionMensaje", {que: "csv", id: sesionAbierta});
  $("hayNueva").onclick = () => irA("revision"); $("buscarVersion").onclick = () => enviar("/api/revision", {que: "buscar"});
  $("actualizarSola").onchange = e => enviar("/api/ajuste", {actualizar_sola: e.target.checked});
  $("actualizarYa").onclick = async () => { const r = await (await enviar("/api/revision", {que: "actualizar"})).json(); poner("versionMensaje", r.error || "Actualizando. Vuelve en unos segundos."); };
  $("recomprobar").onclick = () => enviar("/api/revision", {que: "comprobar"});
  $("sesionCerrar").onclick = () => { $("sesionCaja").hidden = true; };
});
