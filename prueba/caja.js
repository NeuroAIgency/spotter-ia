// La caja negra: qué hacía el coche, quién estaba cerca y qué se dijo, segundo a segundo.
const Caja = {d: null, t: 0, desde: 0, hasta: 0, rodando: 0, pintar: null};
const pedirCaja = async datos => { const r = await (await enviar("/api/caja", datos)).json(); if (r.error) throw Error(r.error); return r; };
const cajaDecir = (t, c = "nota") => { poner("cajaMensaje", t || " "); $("cajaMensaje").className = c; };
const relojCaja = s => { const a = Math.abs(s); return `${s < -.05 ? "−" : s > .05 ? "+" : ""}${Math.floor(a / 60)}:${String(Math.floor(a % 60)).padStart(2, "0")}`; };
const COLOR_CAJA = {v: "#eef2f6", gas: "#3ecf6b", freno: "#ff5a4d"};

function pintarCaja(c) {
  poner("cajaGrabando", c.grabando ? `Tengo ${c.grabando >= 60 ? `${Math.floor(c.grabando / 60)} min ${c.grabando % 60} s` : `${c.grabando} s`} en memoria` : "Empieza al salir a pista"); $("cajaGuardar").disabled = !c.grabando;
  const s = $("cajaMinutos"); if (!s.options.length) s.replaceChildren(...[2, 5, 10].map(n => { const o = el("option", `Últimos ${n} minutos`); o.value = n; return o; })); if (s !== document.activeElement) s.value = c.minutos;
  $("cajaSola").checked = c.sola; $("cajaVideo").checked = c.video;
  cambio("cajaLista", c.lista, e => e.replaceChildren(...c.lista.map(x => {
    const f = el("div", null, "cajaFila"), n = el("div"), b = el("div"), ver = el("button", "Ver", "boton"), quitar = el("button", "Borrar", "boton fantasma"), t = el("b", x.titulo), l = el("div", null, "nota"); l.textContent = [new Date(x.hora * 1000).toLocaleString(LOCAL, {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"}), x.circuito, x.coche, x.video && T("con vídeo")].filter(Boolean).join(" · ");
    n.append(t, l); if (x.que_paso) n.append(el("div", x.que_paso)); ver.onclick = () => abrirCaja(x.id); quitar.onclick = async () => { if (!quitar.dataset.seguro) { quitar.dataset.seguro = 1; quitar.textContent = T("¿Seguro? Pulsa otra vez"); return; } if (Caja.d && Caja.d.id === x.id) cerrarCaja(); await pedirCaja({que: "borrar", id: x.id}); }; b.append(ver, " ", quitar); f.append(n, b); return f;
  })));
}
function cerrarCaja() { Caja.d = null; Caja.rodando = 0; $("cajaVisor").hidden = true; $("cajaVisor").replaceChildren(); }

async function abrirCaja(id) {
  const r = await fetch("/api/caja?id=" + id, {headers: {"X-Token": TOKEN}}); if (!r.ok) return cajaDecir("Esa caja ya no está.", "aviso"); const d = Caja.d = await r.json(), D = d.datos, n = D.t.length, V = $("cajaVisor"); cajaDecir("");
  const cab = el("div", null, "fila"), tit = el("b", d.titulo, "medio"), ac = el("span"); cab.style.cssText = "justify-content:space-between;margin-top:18px";
  const boton = (t, f, c = "") => { const b = el("button", t, "boton " + c); b.onclick = f; ac.append(b, " "); return b; };
  if (d.video) boton("Ver el vídeo", () => pedirCaja({que: "video", id}).catch(e => cajaDecir(e.message, "aviso")), "principal");
  boton("Guardar para Excel", () => pedirCaja({que: "csv", id}).then(x => cajaDecir(x.mensaje, "ok"), e => cajaDecir(e.message, "aviso"))); boton("Abrir la carpeta", () => pedirCaja({que: "carpeta"}).catch(e => cajaDecir(e.message, "aviso"))); boton("Cerrar", cerrarCaja);
  cab.append(tit, ac); const vista = el("div", null, "cajaVista"), izq = el("div"), der = el("div"), cifras = el("div", null, "cajaCifras"), graf = el("div"), mandos = el("div", null, "fila"), dicho = el("div"), mapa = el("div"); dicho.id = "cajaDicho"; graf.style.cssText = "position:relative;touch-action:none;cursor:crosshair"; graf.tabIndex = 0; graf.setAttribute("role", "slider"); graf.setAttribute("aria-label", T("Momento de la grabación"));
  // Cifras del momento.
  const C = {}; [["v", "Velocidad"], ["marcha", "Marcha"], ["gas", "Acelerador"], ["freno", "Freno"], ["puesto", "Puesto"], ["delante", "Delante"], ["detras", "Detrás"]].forEach(([k, t]) => { const x = el("div", null, "esqDato"); C[k] = document.createElement("b"); x.append(el("small", t), C[k]); cifras.append(x); });
  // Reproducir y acercar.
  const play = el("button", "Reproducir", "boton principal"); play.onclick = () => { if (Caja.rodando) { Caja.rodando = 0; return poner_(play, "Reproducir"); } if (Caja.t >= Caja.hasta - .1) Caja.t = Caja.desde; Caja.rodando = performance.now(); poner_(play, "Parar"); requestAnimationFrame(rodarCaja); };
  mandos.append(play); const zoom = [["Todo", 1e9], ["30 s", 30], ["10 s", 10]].map(([t, s]) => { const b = el("button", t, "boton"); b.onclick = () => { Caja.desde = Math.max(0, d.momento - s * .6); Caja.hasta = Math.min(d.dura, d.momento + s * .4); if (Caja.hasta - Caja.desde < 5) Caja.desde = Math.max(0, Caja.hasta - 5); zoom.forEach(x => x.classList.toggle("activo", x === b)); Caja.t = Math.max(Caja.desde, Math.min(Caja.hasta, Caja.t)); dibujar(); }; mandos.append(b); return b; });
  // La radio, al lado.
  const oido = d.sucesos.filter(s => ["Tú", "Ingeniero", "Spotter"].includes(s[1])), lineas = oido.map(([t, q, x]) => { const b = document.createElement("button"), h = document.createElement("b"), p = document.createElement("span"), i = el("i", q); h.textContent = relojCaja(t - d.momento); p.append(i, x); b.append(h, p); b.className = q === "Tú" ? "yo" : q === "Spotter" ? "sp" : ""; b.onclick = () => { if (t < Caja.desde || t > Caja.hasta) zoom[0].click(); Caja.t = Math.max(0, t); ponerCursor(); }; b.dataset.t = t; dicho.append(b); return b; });
  if (!oido.length) dicho.append(el("p", "En estos minutos no os dijisteis nada.", "nota")); der.append(el("h2", "Lo que se oyó"), dicho);
  // El sitio en la pista.
  let punto = null; if (d.mapa) { const m = d.mapa, s = svg("svg", {viewBox: `-20 -20 ${m.ancho + 40} ${m.alto + 40}`, "aria-hidden": true}), L = "M" + m.x.map((x, i) => `${x} ${m.y[i]}`).join("L") + (m.cerrado ? "Z" : ""); s.style.cssText = "width:100%;max-height:190px;display:block;margin-bottom:12px"; s.append(svg("path", {d: L, fill: "none", stroke: "#3a4654", "stroke-width": 16, "stroke-linejoin": "round"})); punto = svg("circle", {r: 15, fill: "#ffb000", stroke: "#141920", "stroke-width": 5}); s.append(punto); mapa.append(s); der.prepend(mapa); }
  const en = t => { let a = 0, b = n - 1; while (a < b) { const m = (a + b + 1) >> 1; D.t[m] <= t ? a = m : b = m - 1; } return a; };
  const A = 1000, izqM = 38, der_ = 8, X = t => izqM + (t - Caja.desde) / (Caja.hasta - Caja.desde || 1) * (A - izqM - der_); let cursor = null;
  function dibujar() {
    const H = 330, s = svg("svg", {viewBox: `0 0 ${A} ${H}`}); s.style.cssText = "width:100%;height:auto;display:block"; const txt = (x, y, t, c, anc = "start", tam = 13) => { const e = svg("text", {x, y, "font-size": tam, "text-anchor": anc}); e.style.fill = c; e.textContent = t; return e; };
    const a = en(Caja.desde), b = en(Caja.hasta), paso = Math.max(1, Math.floor((b - a) / 900)), max = Math.max(60, Math.ceil(Math.max(...D.v) / 50) * 50);
    const linea = (k, y0, alto, tope, g) => { const p = []; for (let i = a; i <= b; i += paso) p.push(`${X(D.t[i]).toFixed(1)},${(y0 + alto - (D[k][i] || 0) / tope * alto).toFixed(1)}`); return svg("polyline", {points: p.join(" "), fill: "none", stroke: COLOR_CAJA[k], "stroke-width": g, "stroke-linejoin": "round"}); };
    [[22, 170], [224, 74]].forEach(([y, h]) => [0, .5, 1].forEach(k => s.append(svg("line", {x1: izqM, x2: A - der_, y1: y + h * k, y2: y + h * k, stroke: "#28313c", "stroke-width": 1}))));
    s.append(txt(izqM, 13, T("Velocidad, km/h"), "#9aa6b4"), txt(izqM - 6, 27, max, "#9aa6b4", "end"), txt(izqM - 6, 196, 0, "#9aa6b4", "end"), txt(izqM, 216, T("Acelerador"), COLOR_CAJA.gas), txt(izqM + 100, 216, T("Freno"), COLOR_CAJA.freno), txt(izqM - 6, 229, 100, "#9aa6b4", "end"), txt(izqM - 6, 302, 0, "#9aa6b4", "end"));
    // Un coche al lado: una franja arriba, por el lado que sea.
    ["izq", "der"].forEach((k, q) => { for (let i = a; i <= b; i++) if (D[k][i]) { let j = i; while (j < b && D[k][j + 1]) j++; s.append(svg("rect", {x: X(D.t[i]), width: Math.max(2, X(D.t[j]) - X(D.t[i])), y: 22 + q * 5, height: 4, fill: "#ff5a4d", "fill-opacity": .8})); i = j; } });
    s.append(linea("v", 22, 170, max, 2), linea("gas", 224, 74, 100, 1.8), linea("freno", 224, 74, 100, 1.8));
    oido.filter(o => o[0] >= Caja.desde && o[0] <= Caja.hasta).forEach(o => s.append(svg("circle", {cx: X(o[0]), cy: 316, r: 4, fill: o[1] === "Tú" ? "#4da3ff" : o[1] === "Spotter" ? "#ff5a4d" : "#ffb000"})));
    if (d.motivo !== "a_mano") s.append(svg("line", {x1: X(d.momento), x2: X(d.momento), y1: 18, y2: 306, stroke: "#ffb000", "stroke-width": 2, "stroke-dasharray": "5 4"}), txt(X(d.momento), 13, T(d.titulo), "#ffb000", X(d.momento) > A * .8 ? "end" : "middle"));
    s.append(txt(izqM, 328, relojCaja(Caja.desde - d.momento), "#9aa6b4"), txt(A - der_, 328, relojCaja(Caja.hasta - d.momento), "#9aa6b4", "end"));
    cursor = svg("line", {y1: 18, y2: 306, stroke: "#eef2f6", "stroke-width": 1.5}); s.append(cursor); graf.replaceChildren(s); ponerCursor();
  }
  function ponerCursor() {
    const i = en(Caja.t), x = X(Caja.t); cursor.setAttribute("x1", x); cursor.setAttribute("x2", x); const seg = v => v === null ? "–" : v.toFixed(1).replace(".", ",") + " s";
    C.v.textContent = Math.round(D.v[i]); C.marcha.textContent = D.marcha[i] < 0 ? "R" : D.marcha[i] || "N"; C.gas.textContent = D.gas[i] + " %"; C.freno.textContent = D.freno[i] + " %"; C.puesto.textContent = D.puesto[i] ? "P" + D.puesto[i] : "–"; C.delante.textContent = seg(D.delante[i]); C.detras.textContent = seg(D.detras[i]);
    graf.setAttribute("aria-valuetext", relojCaja(Caja.t - d.momento)); let ya = null; lineas.forEach(l => { l.classList.remove("ya"); if (+l.dataset.t <= Caja.t + .05) ya = l; }); if (ya && Caja.t - ya.dataset.t < 8) { ya.classList.add("ya"); const r = ya.offsetTop - dicho.offsetTop; if (r < dicho.scrollTop || r > dicho.scrollTop + dicho.clientHeight - 60) dicho.scrollTop = r - 80; }
    if (punto && D.pos[i] !== null) { const m = d.mapa, k = Math.min(m.x.length - 1, Math.max(0, Math.round(D.pos[i] * (m.x.length - 1)))); punto.setAttribute("cx", m.x[k]); punto.setAttribute("cy", m.y[k]); }
  }
  Caja.pintar = () => { ponerCursor(); if (!Caja.rodando) poner_(play, "Reproducir"); };
  const tocar = e => { const r = graf.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * A; Caja.t = Math.max(Caja.desde, Math.min(Caja.hasta, Caja.desde + (x - izqM) / (A - izqM - der_) * (Caja.hasta - Caja.desde))); ponerCursor(); };
  graf.onpointerdown = e => { graf.setPointerCapture(e.pointerId); Caja.rodando = 0; poner_(play, "Reproducir"); tocar(e); }; graf.onpointermove = e => { if (e.buttons) tocar(e); };
  graf.onkeydown = e => { const s = {ArrowLeft: -.5, ArrowRight: .5, PageUp: -5, PageDown: 5}[e.key]; if (s) { e.preventDefault(); Caja.t = Math.max(Caja.desde, Math.min(Caja.hasta, Caja.t + s)); ponerCursor(); } };
  izq.append(cifras, graf, mandos, el("p", "Arrastra por la gráfica para moverte. Abajo, cada punto es algo que se dijo.", "nota")); vista.append(izq, der); V.replaceChildren(cab, ...(d.que_paso ? [el("p", d.que_paso)] : []), vista); V.hidden = false;
  Caja.t = Math.max(0, d.momento - (d.motivo === "a_mano" ? 10 : 2)); zoom[d.motivo === "a_mano" ? 0 : 1].click(); V.scrollIntoView({behavior: "smooth", block: "start"});
}
function rodarCaja(ahora) {
  if (!Caja.rodando || !Caja.d) return; Caja.t += (ahora - Caja.rodando) / 1000; Caja.rodando = ahora; if (Caja.t >= Caja.hasta) { Caja.t = Caja.hasta; Caja.rodando = 0; } Caja.pintar(); if (Caja.rodando) requestAnimationFrame(rodarCaja);
}
addEventListener("DOMContentLoaded", () => {
  $("cajaGuardar").onclick = () => pedirCaja({que: "guardar"}).then(() => cajaDecir("Guardada.", "ok"), e => cajaDecir(e.message, "aviso"));
  $("cajaMinutos").onchange = e => { pedirCaja({que: "ajuste", minutos: +e.target.value}); e.target.blur(); }; $("cajaSola").onchange = e => pedirCaja({que: "ajuste", sola: e.target.checked}); $("cajaVideo").onchange = e => pedirCaja({que: "ajuste", video: e.target.checked});
});
