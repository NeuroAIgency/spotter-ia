// Lo que hace que la pantalla se sienta viva: la radio en directo, los subtítulos y los cambios que se ven llegar.
const CURVA = "cubic-bezier(.2,.8,.2,1)";
const animar = (e, cuadros, ms, mas) => Bola.quieta() ? null : e.animate(cuadros, {duration: ms, easing: CURVA, ...mas});

// --- radio en directo ---------------------------------------------------------
const Radio = {e: "", trozos: [], trozo: -1, voz: null, aviso: 0};
const PIES = {arrancando: "Arrancando. La primera vez puede tardar un minuto.", escuchando: "Te escucho", pensando: "Pensando", elegir: "Pulsa el botón que quieras usar"};

function subtitulo(texto, clase = "") {
  const s = $("subtitulo"), firma = clase + texto; if (s.dataset.firma === firma) return; s.dataset.firma = firma; s.className = clase; s.textContent = T(texto);
  if (texto) animar(s, [{opacity: 0, transform: "translateY(6px)"}, {opacity: 1, transform: "none"}], 220);
}
// Parte lo que dice en renglones y reparte el tiempo según lo largo que es cada palabra.
function preparar(voz) {
  const palabras = voz.texto.split(/\s+/).filter(Boolean), peso = w => w.length + 2 + (/[.!?…]$/.test(w) ? 7 : /[,;:]$/.test(w) ? 3 : 0), total = palabras.reduce((a, w) => a + peso(w), 0) || 1;
  let t = 0, linea = []; Radio.trozos = [];
  palabras.forEach((w, i) => { linea.push({w, t: t * voz.dura / total}); t += peso(w); const largo = linea.reduce((a, x) => a + x.w.length + 1, 0); if (i === palabras.length - 1 || largo > 84 || largo > 46 && /[.!?…,;:]$/.test(w)) { Radio.trozos.push(linea); linea = []; } });
  Radio.trozo = -1; Radio.voz = voz;
}
function leer() {
  const v = Radio.voz; if (!v) return;
  const t = (performance.now() - v.empieza) / 1000; let i = Radio.trozos.findLastIndex(l => l[0].t <= t + .05); if (i < 0) i = 0;
  const s = $("subtitulo");
  if (i !== Radio.trozo && Radio.trozos[i]) {
    Radio.trozo = i; s.className = v.quien === "spotter" ? "urgente" : "dicho"; s.dataset.firma = ""; s.replaceChildren(...Radio.trozos[i].flatMap(x => [el("span", x.w), " "]));
    animar(s, [{opacity: 0, transform: "translateY(8px)"}, {opacity: 1, transform: "none"}], 240);
  }
  [...s.children].forEach((x, k) => x.classList.toggle("ya", Radio.trozos[i][k] && Radio.trozos[i][k].t <= t + .08));
}
setInterval(() => { if (Radio.voz && !document.hidden) leer(); }, 60);

let quitarAviso = 0;
function vivir(m) {
  if (m.sonido) { m.sonido.empieza = performance.now() - m.t * 1000; preparar(m.sonido); Bola.sonar(m.sonido, m.t); }
  else if (m.voz && m.t !== undefined) { Bola.sonar(null, m.t); if (Radio.voz) { const n = performance.now() - m.t * 1000; if (Math.abs(n - Radio.voz.empieza) > 150) Radio.voz.empieza = n; } }
  if (!m.voz) { Bola.callar(); Radio.voz = null; }
  const e = m.voz && Radio.voz && Radio.voz.quien === "spotter" ? "spotter" : m.e; Bola.mic(m.mic);
  if (e !== Radio.e) { Radio.e = e; Bola.estado(e); $("presencia").dataset.e = e; $("presencia").classList.toggle("crecida", Bola.crece(e)); $("bolaBoton").setAttribute("aria-label", e === "lista" ? "Mantén pulsado para hablar" : PIES[e] || "Hablando"); }
  if (m.mensaje) { subtitulo(m.mensaje, "fallo"); clearTimeout(quitarAviso); quitarAviso = setTimeout(() => { quitarAviso = 0; }, 4500); }
  if (!m.voz && !(quitarAviso && e === "lista")) subtitulo(e === "lista" ? `Radio lista. Mantén ${m.boton || "la bola"} para hablar${m.boton ? ", o la bola" : ""}.` : m.pregunta ? `«${m.pregunta}»` : PIES[e] || "", Bola.crece(e) ? "" : "calmado");
  $("ladoIzq").classList.toggle("hay", m.izq); $("ladoDer").classList.toggle("hay", m.der); $("marco").dataset.b = m.bandera;
}
async function conectar() {
  try {
    const r = await fetch("/api/vivo", {headers: {"X-Token": TOKEN}}), l = r.body.getReader(), d = new TextDecoder(); let resto = "";
    for (;;) { const {done, value} = await l.read(); if (done) break; const lineas = (resto + d.decode(value, {stream: true})).split("\n"); resto = lineas.pop(); lineas.forEach(x => x && vivir(JSON.parse(x))); }
  } catch (e) { /* se reintenta abajo */ }
  Bola.estado("parado"); Radio.e = ""; $("presencia").classList.remove("crecida"); subtitulo("Sin conexión con el motor. Reinicia SimHub si no vuelve.", "fallo"); setTimeout(conectar, 1500);
}

// --- números que cambian -------------------------------------------------------
function rodar(e, texto, sentido, clase) {
  texto = T(texto); if (e.textContent === texto) return; const habia = e.textContent !== "–" && texto !== "–"; e.textContent = texto; if (!habia) return;
  animar(e, [{transform: `translateY(${sentido * 60}%)`, opacity: 0}, {transform: "none", opacity: 1}], 380);
  if (clase && !Bola.quieta()) { e.classList.remove("sube", "baja", "brilla"); void e.offsetWidth; e.classList.add(clase); }
}
const primero = {};
function numero(id, v, menosEsMejor) {
  const t = v === null || v === undefined || v === "" ? "–" : String(v), n = parseFloat(t.replace(/[^\d.]/g, "")), a = primero[id]; primero[id] = n;
  rodar($(id), t, a > n ? -1 : 1, menosEsMejor === undefined || !(a >= 0) || !(n >= 0) || a === n ? "" : (n < a) === menosEsMejor ? "sube" : "baja");
}

// --- listas que se reordenan: cada fila viaja a su sitio nuevo ---------------------
function reordenar(cuerpo, filas) {
  const quieto = Bola.quieta() || document.hidden, antes = new Map([...cuerpo.children].map(tr => [tr.dataset.k, tr.offsetTop])), vistos = {};
  const viejas = new Map([...cuerpo.children].map(tr => [tr.dataset.k, tr]));
  const nuevas = filas.map(f => {
    const k = f.k + "#" + (vistos[f.k] = (vistos[f.k] || 0) + 1), tr = viejas.get(k) || el("tr"); tr.dataset.k = k; tr.className = f.clase || "";
    f.celdas.forEach((x, i) => { const td = tr.children[i] || tr.appendChild(el("td")), t = i < 3 ? String(x ?? "") : T(String(x ?? "")); if (td.textContent !== t) td.textContent = t; }); return tr;
  });
  if (nuevas.length !== cuerpo.children.length || nuevas.some((tr, i) => cuerpo.children[i] !== tr)) cuerpo.replaceChildren(...nuevas);
  if (quieto) return;
  nuevas.forEach(tr => {
    const y = antes.get(tr.dataset.k); if (y === undefined) return; const d = y - tr.offsetTop; if (Math.abs(d) < 2) return;
    animar(tr, [{transform: `translateY(${d}px)`, background: d > 0 ? "rgba(62,207,107,.22)" : "rgba(255,90,77,.18)"}, {transform: "none", background: "transparent"}], 620);
  });
}
// Añade solo lo nuevo, para que se vea entrar.
function apilar(caja, lineas, clase) {
  const antes = caja.lineas || []; let igual = 0;
  for (let salto = 0; salto <= antes.length; salto++) if (antes.slice(salto).every((l, i) => l === lineas[i])) { igual = antes.length - salto; for (let i = 0; i < salto; i++) caja.firstChild?.remove(); break; }
  const primera = !antes.length; caja.lineas = lineas;
  lineas.slice(igual).forEach(l => { const d = clase(l); caja.append(d); if (!primera) animar(d, [{opacity: 0, transform: "translateX(-10px)"}, {opacity: 1, transform: "none"}], 260); });
  if (lineas.length > igual) caja.scrollTo({top: caja.scrollHeight, behavior: primera || Bola.quieta() ? "auto" : "smooth"});
}
const DICHO = /^(Tú|Ingeniero|Copiloto|Spotter|Informe de la carrera|Informe del tramo)(?: \(([\d.,]+) s\))?: ([\s\S]*)$/;
function lineaDeRadio(l) {
  const m = DICHO.exec(l); if (!m) return el("div", l, "sistema");
  const d = el("div", null, "dicho"), quien = m[1].startsWith("Informe") ? "Ingeniero" : m[1], texto = el("span", m[3]); d.dataset.q = quien;
  if (m[2]) texto.append(el("small", `${m[2].replace(".", ",")} s`)); d.append(el("b", quien), texto); return d;
}
const enCascada = filas => filas.forEach((f, i) => animar(f, [{opacity: 0, transform: "translateY(8px)"}, {opacity: 1, transform: "none"}], 260, {delay: Math.min(i, 14) * 28, fill: "backwards"}));

// --- gráficas que se dibujan ------------------------------------------------------
function trazarse(svg) {
  svg.querySelectorAll("polyline").forEach(l => { const n = l.getTotalLength?.() || 0; if (n) animar(l, [{strokeDasharray: n, strokeDashoffset: n}, {strokeDasharray: n, strokeDashoffset: 0}], 750); });
  svg.querySelectorAll("circle").forEach((c, i, t) => animar(c, [{opacity: 0}, {opacity: 1}], 160, {delay: 650 * i / t.length, fill: "backwards"}));
}
function abrirse(svg) { svg.querySelectorAll("polygon[fill-opacity], circle, polygon[stroke-dasharray]").forEach(x => animar(x, [{transform: "scale(.1)", opacity: 0}, {transform: "none", opacity: 1}], 620)); }

// --- encima del juego -------------------------------------------------------------------
const Sobre = {puesto: null, fallo: ""};
function pintarSobre(s) {
  Sobre.puesto = s.puesto; if ($("sobreFuerza") !== document.activeElement) $("sobreFuerza").value = s.fuerza;
  $("sobreQuitar").hidden = !s.puesto; $("sobrePoner").hidden = s.puesto;
  poner("sobreMensaje", Sobre.fallo || (s.puesto ? "Ya está en SimHub. Ábrelo en Dash Studio, pestaña Overlays: en «Spotter IA» pulsa Load. Con AUTO se abre solo cada vez. Si cambias cuánto brilla, vuelve a pulsar Load." : ""));
}

// --- pestañas ------------------------------------------------------------------------
function subrayar(suave) {
  const b = document.querySelector("nav button[aria-selected=true]"), m = $("subrayado"); m.style.transition = suave && !Bola.quieta() ? "" : "none";
  m.style.transform = `translate(${b.offsetLeft}px,${b.offsetTop + b.offsetHeight - 3}px) scaleX(${b.offsetWidth / 100})`;
}
addEventListener("DOMContentLoaded", () => {
  const botones = [...document.querySelectorAll("nav button")]; let actual = 0;
  botones.forEach((b, i) => b.addEventListener("click", () => {
    if (i === actual) return; const lado = i > actual ? 1 : -1; actual = i; subrayar(true); document.querySelector("main").scrollTop = 0;
    animar(document.querySelector("section.activa"), [{opacity: 0, transform: `translateX(${lado * 18}px)`}, {opacity: 1, transform: "none"}], 240);
  }));
  const nav = document.querySelector("nav"), masPestanas = () => nav.classList.toggle("mas", nav.scrollWidth - nav.clientWidth - nav.scrollLeft > 8);
  nav.addEventListener("scroll", masPestanas, {passive: true}); addEventListener("resize", masPestanas); masPestanas();
  subrayar(false); addEventListener("resize", () => subrayar(false)); document.fonts?.ready.then(() => subrayar(false));
  // Mantener la bola es lo mismo que mantener el botón del volante.
  const bola = $("bolaBoton"); let pulsada = false;
  const hablar = si => { if (si === pulsada) return; pulsada = si; enviar("/api/boton", {que: si ? "pulsar" : "soltar", accion: "hablar"}); };
  bola.onpointerdown = e => { bola.setPointerCapture(e.pointerId); hablar(true); }; bola.onpointerup = bola.onpointercancel = () => hablar(false);
  bola.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); hablar(true); } }; bola.onkeyup = e => e.key === "Enter" && hablar(false); bola.onblur = () => hablar(false);
  const sobre = async (boton, datos) => { boton.disabled = true; try { const r = await enviar("/api/revision", {que: "sobre_juego", ...datos}), x = r.status === 204 ? {} : await r.json().catch(() => ({})); Sobre.fallo = x?.error || ""; } finally { boton.disabled = false; } };
  $("sobrePoner").onclick = e => sobre(e.target, {fuerza: $("sobreFuerza").value}); $("sobreQuitar").onclick = e => sobre(e.target, {quitar: true}); $("sobreFuerza").onchange = e => { if (Sobre.puesto) sobre(e.target, {fuerza: e.target.value}); };
  $("animaciones").onchange = e => { Bola.viva(e.target.checked); enviar("/api/ajuste", {animaciones: e.target.checked}); };
  conectar();
});
