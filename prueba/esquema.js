// El esquema del circuito: su forma, cada curva con su número y su color, el coche en directo y, al pulsar una curva, qué pasa en ella.
const TINTE = {verde: "#3ecf6b", ambar: "#ffb000", rojo: "#ff5a4d"}, LLANO = "#3a4654", PRUEBA_DE = {verde: "Bien", ambar: "Mejorable", rojo: "Pierdes tiempo"};
const signo = (v, n = 2) => v === null || v === undefined ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(n)} s`;

function crearEsquema(raiz) {
  const dibujo = el("div", null, "esqDibujo"), leyenda = el("div", null, "esqLeyenda nota"), detalle = el("div", null, "esqDetalle"), grafica = el("div", null, "esqGrafica"), arriba = el("div", null, "esqArriba"), izq = el("div");
  izq.append(dibujo, leyenda); arriba.append(izq, detalle); raiz.classList.add("esquema"); raiz.replaceChildren(arriba, grafica);
  let f = null, elegida = null, punto = null, coche = null, clave = "";

  /** De cada curva, desde dónde hasta dónde se colorea, sin pisar a las vecinas. */
  function tramos() {
    const c = f.curvas, buscadas = f.velocidad?.curvas || [];
    return c.map((x, i) => {
      const suya = buscadas.map(b => [Math.abs(b[1] - x.donde), b]).sort((a, b) => a[0] - b[0])[0], margen = 70 / f.largo, a = suya && suya[0] * f.largo < 80 ? suya[1][0] : x.donde - margen, b = suya && suya[0] * f.largo < 80 ? suya[1][2] : x.donde + margen;
      return [Math.max(a - 25 / f.largo, i ? (c[i - 1].donde + x.donde) / 2 : 0), Math.min(b + 25 / f.largo, i < c.length - 1 ? (x.donde + c[i + 1].donde) / 2 : 1)];
    });
  }
  function pintarDibujo() {
    const m = f.mapa; punto = coche = null; dibujo.classList.toggle("sin", !m); if (!m) { dibujo.replaceChildren(tiraDeCurvas(f)); return; }
    const M = 46, s = svg("svg", {viewBox: `${-M} ${-M} ${m.ancho + 2 * M} ${m.alto + 2 * M}`, role: "group", "aria-label": T(`Esquema de ${f.circuito}, con ${f.curvas.length} curvas`)}), n = m.x.length, en = p => { const k = Math.max(0, Math.min(1, p)) * (n - 1), i = Math.min(n - 2, Math.floor(k)), r = k - i; return [m.x[i] + (m.x[i + 1] - m.x[i]) * r, m.y[i] + (m.y[i + 1] - m.y[i]) * r]; };
    const camino = (a, b) => { const l = [en(a)]; for (let i = Math.ceil(a * (n - 1)); i <= Math.floor(b * (n - 1)); i++) l.push([m.x[i], m.y[i]]); l.push(en(b)); return "M" + l.map(p => p.map(v => v.toFixed(1)).join(" ")).join("L"); }, trazo = (d, color, ancho, mas) => svg("path", {d, fill: "none", stroke: color, "stroke-width": ancho, "stroke-linejoin": "round", "stroke-linecap": "round", ...mas});
    const todo = camino(0, 1) + (m.cerrado ? "Z" : ""); s.append(trazo(todo, "#0b0e12", 26), trazo(todo, LLANO, 15), trazo(todo, "#1a212a", 11));
    const T_ = tramos(), numeros = [];
    // Salida y meta.
    for (const [p, t] of m.cerrado ? [[0, "Meta"]] : [[0, "Salida"], [1, "Meta"]]) { const [x, y] = en(p), [u, v] = en(p ? p - .004 : .004), g = Math.atan2(v - y, u - x) * 180 / Math.PI; s.append(svg("rect", {x: -3, y: -15, width: 6, height: 30, fill: "#eef2f6", transform: `translate(${x} ${y}) rotate(${g})`})); if (!m.cerrado) { const e = svg("text", {x, y: y + 38, "text-anchor": "middle", "font-size": 17}); e.style.fill = "#9aa6b4"; e.textContent = T(t); s.append(e); } }
    f.curvas.forEach((c, i) => {
      const g = svg("g", {tabindex: 0, role: "button", class: "esqCurva", "aria-label": `${T(c.nombre)}: ${T(PRUEBA_DE[c.color] || "faltan vueltas")}`}), d = camino(...T_[i]), [x, y] = en(c.donde), [a, b] = en(c.donde - .006), [u, v] = en(c.donde + .006), largo = Math.hypot(u - a, v - b) || 1;
      // El número, por fuera de la curva: el lado contrario a donde gira; si ahí estorba, se aparta más.
      const giro = (x - a) * (v - y) - (y - b) * (u - x), lado = Math.abs(giro) > 1e-6 ? -Math.sign(giro) : 1, nx = -(v - b) / largo * lado, ny = (u - a) / largo * lado;
      let X, Y, mejor = -1e9;
      for (const l of [1, -1]) for (let lejos = 32; lejos <= 62; lejos += 10) {
        const px = x + nx * lejos * l, py = y + ny * lejos * l, aPista = Math.min(...m.x.map((q, k) => Math.hypot(q - px, m.y[k] - py))), aOtro = Math.min(99, ...numeros.map(q => Math.hypot(q[0] - px, q[1] - py))), nota_ = Math.min(aPista - 26, 0) * 2 + Math.min(aOtro - 31, 0) * 3 - lejos * .25 - (l < 0 ? 6 : 0);
        if (nota_ > mejor) { mejor = nota_; X = px; Y = py; }
      }
      numeros.push([X, Y]);
      g.append(trazo(d, "transparent", 40), trazo(d, TINTE[c.color] || "#5b6775", 11, {class: "esqTramo"}), svg("circle", {cx: X, cy: Y, r: 14, fill: "#141920", stroke: TINTE[c.color] || "#5b6775", "stroke-width": 2.5, class: "esqBola"}));
      const t = svg("text", {x: X, y: Y + 5, "text-anchor": "middle", "font-size": f.rally ? 11 : 14, "font-weight": 700}); t.style.fill = "#eef2f6"; t.textContent = c.numero; g.append(t); g.dataset.i = i;
      if (c.propio) { const e = svg("text", {x: X + (X > m.ancho * .8 ? -20 : 20), y: Y + 5, "text-anchor": X > m.ancho * .8 ? "end" : "start", "font-size": 15, "font-weight": 600, class: "esqNombre"}); e.textContent = c.propio; g.append(e); }
      g.onclick = e => { e.stopPropagation(); elegir(elegida === i ? null : i); }; g.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); elegir(elegida === i ? null : i); } }; s.append(g);
    });
    punto = svg("circle", {r: 8, fill: "#4aa8ff", stroke: "#fff", "stroke-width": 2.5, opacity: 0}); coche = svg("circle", {r: 9, fill: "#fff", stroke: "#0b0e12", "stroke-width": 4, opacity: 0, class: "esqCoche"}); s.append(coche, punto); s.onclick = () => elegir(null); s.en = en; dibujo.replaceChildren(s);
  }
  function pintarLeyenda() {
    leyenda.replaceChildren(...["verde", "ambar", "rojo"].map(k => { const e = el("span"), i = el("i"); i.style.background = TINTE[k]; e.append(i, T(PRUEBA_DE[k])); return e; }));
    if (f.mapa) { const b = el("button", "¿Sale al revés? Dale la vuelta", "enlace"); b.onclick = async () => { await enviar("/api/piloto", {que: "espejo", juego: f.juego}); raiz.dispatchEvent(new Event("cambiado")); }; leyenda.append(b); }
  }
  function dato(titulo, valor, clase) { const d = el("div", null, "esqDato"); d.append(el("small", titulo), el("b", valor, clase)); return d; }
  function pintarDetalle() {
    const c = f.curvas[elegida];
    if (!c) {
      const malas = f.curvas.filter(x => x.hoy !== null && x.color !== "verde").sort((a, b) => b.hoy - a.hoy).slice(0, 4), suma = k => f.curvas.reduce((t, x) => t + (x[k] || 0), 0), datos = el("div", null, "esqDatos");
      if (f.curvas.some(x => x.entrada)) datos.append(dato("Pierdes frenando y entrando", `${suma("entrada").toFixed(2)} s`), dato("Pierdes acelerando al salir", `${suma("salida").toFixed(2)} s`));
      const lista = el("div", null, "esqLista"); lista.append(...malas.map(x => { const b = el("button"), i = el("i"); b.type = "button"; i.style.background = TINTE[x.color]; b.append(i, el("span", x.nombre), el("b", signo(x.hoy)), el("small", x.causa || " ")); b.onclick = () => elegir(f.curvas.indexOf(x)); return b; }));
      detalle.replaceChildren(el("h2", "Dónde se te va"), malas.length ? lista : el("p", f.curvas.some(x => x.hoy !== null) ? "Ninguna curva se te resiste. Toca bajar tu mejor vuelta." : "Da unas vueltas más y aquí saldrá dónde pierdes.", "nota"), datos, el("p", "Pulsa una curva para verla de cerca.", "nota")); return;
    }
    const cab = el("div", null, "fila"), cerrar = el("button", "Ver todo", "boton"), datos = el("div", null, "esqDatos"); cab.style.cssText = "margin:0 0 8px;justify-content:space-between"; cerrar.onclick = () => elegir(null); cab.append(el("b", c.nombre, "medio"), cerrar);
    datos.append(dato("Última visita", signo(c.hoy), c.color === "rojo" ? "alerta" : c.color === "verde" ? "ok" : "aviso"), dato("La otra vez", signo(c.antes)), dato("Frenando y entrando", signo(c.entrada)), dato("Acelerando al salir", signo(c.salida)));
    detalle.replaceChildren(cab, el("p", [c.causa && T(c.causa), c.trompos && T(c.trompos === 1 ? "te has ido 1 vez" : `te has ido ${c.trompos} veces`)].filter(Boolean).map(t => t[0].toUpperCase() + t.slice(1)).join(". ") || (c.hoy === null ? "Faltan vueltas para saber qué tal la haces." : c.color === "verde" ? "La tienes." : " ")), datos);
    if (!f.rally) {
      const fila = el("div", null, "fila"), campo = el("input"), b = el("button", "Guardar", "boton"); campo.type = "text"; campo.maxLength = 24; campo.value = c.propio; campo.placeholder = T("Ponle nombre: Spoon, Eau Rouge..."); campo.setAttribute("aria-label", T("Nombre de la curva")); campo.style.cssText = "flex:1;min-width:0";
      b.onclick = async () => { await enviar("/api/piloto", {que: "curva", juego: f.juego, circuito: f.circuito, metros: c.metros, texto: campo.value}); raiz.dispatchEvent(new Event("cambiado")); }; campo.onkeydown = e => { if (e.key === "Enter") b.click(); };
      fila.append(campo, b); detalle.append(fila, el("p", "Por radio la llamará así.", "nota"));
    }
  }
  function pintarGrafica() {
    const v = f.velocidad; if (!v) { grafica.replaceChildren(el("p", "La comparación de velocidad sale cuando des una vuelta limpia con esta versión.", "nota")); return; }
    const c = f.curvas[elegida], n = v.mejor.length, zoom = 170 / v.largo, t = c && tramos()[elegida], a = c ? Math.max(0, t[0] - zoom) : 0, b = c ? Math.min(1, t[1] + zoom) : 1, i0 = Math.floor(a * (n - 1)), i1 = Math.ceil(b * (n - 1)), A = 1200, H = 230, I = 44, D = 14, U = 14, F = 30;
    const trozo = x => x.slice(i0, i1 + 1), todas = [...trozo(v.mejor), ...trozo(v.ultima)], min = Math.max(0, Math.floor(Math.min(...todas) / 20) * 20), max = Math.ceil(Math.max(...todas) / 20) * 20, x = i => I + (A - I - D) * (i - i0) / Math.max(1, i1 - i0), y = k => U + (H - U - F) * (1 - (k - min) / Math.max(1, max - min));
    const s = svg("svg", {viewBox: `0 0 ${A} ${H}`, role: "img", "aria-label": T("Velocidad en la última vuelta y en la mejor")}), texto = (px, py, q, ancla) => { const e = svg("text", {x: px, y: py, "font-size": 13, "text-anchor": ancla}); e.style.fill = "#9aa6b4"; e.textContent = q; return e; };
    for (let k = min; k <= max; k += max - min > 160 ? 80 : 40) s.append(svg("line", {x1: I, x2: A - D, y1: y(k), y2: y(k), stroke: "#28313c", "stroke-width": 1}), texto(I - 8, y(k) + 4, k, "end"));
    let previo = -99, abajo = false;
    f.curvas.forEach((q, k) => { if (q.donde < a || q.donde > b) return; const px = x(q.donde * (n - 1)); if (q.color) { const [p, r] = tramos()[k]; s.append(svg("rect", {x: x(Math.max(i0, p * (n - 1))), y: U, width: Math.max(1, x(Math.min(i1, r * (n - 1))) - x(Math.max(i0, p * (n - 1)))), height: H - U - F, fill: TINTE[q.color], opacity: k === elegida ? .16 : .07})); } abajo = px - previo < 24 && !abajo; previo = px; s.append(texto(px, abajo ? H - 2 : H - 15, q.numero, "middle")); });
    const linea = (d, color, ancho) => svg("polyline", {points: trozo(d).map((k, i) => `${x(i0 + i).toFixed(1)},${y(k).toFixed(1)}`).join(" "), fill: "none", stroke: color, "stroke-width": ancho, "stroke-linejoin": "round"}); s.append(linea(v.mejor, ANTES, 2)); if (!v.misma) s.append(linea(v.ultima, AHORA, 2.5));
    const guia = svg("line", {y1: U, y2: H - F, stroke: "#9aa6b4", "stroke-width": 1, opacity: 0}), consejo = el("div", null, "consejo"), pie = el("div", null, "esqLeyenda nota"); consejo.hidden = true; s.append(guia);
    pie.append(...(v.misma ? [[ANTES, `Tu mejor vuelta, ${reloj(v.tiempos[0])}: es también la última`]] : [[AHORA, v.antigua ? `Tu mejor de antes, ${reloj(v.tiempos[1])}` : `Última, ${reloj(v.tiempos[1])}`], [ANTES, `Mejor, ${reloj(v.tiempos[0])}`]]).map(([k, q]) => { const e = el("span"), i = el("i"); i.style.background = k; e.append(i, T(q)); return e; }));
    if (c && !v.misma) { const [p, r] = t, g = v.diferencia[Math.round(r * (n - 1))] - v.diferencia[Math.round(p * (n - 1))]; pie.append(el("span", g > .005 ? (v.antigua ? `Aquí has ganado ${g.toFixed(2)} s` : `Aquí perdiste ${g.toFixed(2)} s`) : g < -.005 ? (v.antigua ? `Aquí has perdido ${(-g).toFixed(2)} s` : `Aquí ganaste ${(-g).toFixed(2)} s`) : "Aquí, clavadas")); }
    const cab = el("div", null, "fila"); cab.style.cssText = "margin:0 0 4px;justify-content:space-between"; cab.append(el("h2", c ? "Velocidad en esta curva" : "Velocidad en toda la vuelta"), pie); const marco = el("div"); marco.style.position = "relative"; marco.append(s, consejo); grafica.replaceChildren(cab, marco);
    s.onpointermove = e => { const r = s.getBoundingClientRect(), i = Math.max(i0, Math.min(i1, Math.round(i0 + ((e.clientX - r.left) / r.width * A - I) / (A - I - D) * (i1 - i0)))), px = x(i); guia.setAttribute("x1", px); guia.setAttribute("x2", px); guia.setAttribute("opacity", .6); consejo.hidden = false; consejo.textContent = `${T(`A ${(i / (n - 1) * v.largo / 1000).toFixed(2)} km`)}\n${v.misma ? "" : `${T(v.antigua ? "Antes" : "Última")}: ${v.ultima[i]} km/h\n`}${T("Mejor")}: ${v.mejor[i]} km/h${v.misma ? "" : `\n${signo(v.diferencia[i])}`}`;
      const dx = px / A * r.width; consejo.style.left = (dx > r.width / 2 ? dx - consejo.offsetWidth - 12 : dx + 12) + "px"; consejo.style.top = "8px"; const m = dibujo.firstChild; if (punto && m.en) { const [u, w] = m.en(i / (n - 1)); punto.setAttribute("cx", u); punto.setAttribute("cy", w); punto.setAttribute("opacity", 1); } };
    s.onpointerleave = () => { consejo.hidden = true; guia.setAttribute("opacity", 0); punto?.setAttribute("opacity", 0); };
  }
  function elegir(i) { elegida = i; dibujo.querySelectorAll(".esqCurva").forEach(g => { g.classList.toggle("elegida", +g.dataset.i === i); g.classList.toggle("lejos", i !== null && +g.dataset.i !== i); }); pintarDetalle(); pintarGrafica(); }
  return {
    pintar(nueva) { const k = nueva.juego + nueva.circuito + nueva.coche, metros = f && elegida !== null ? f.curvas[elegida]?.metros : null; f = nueva; const misma = k === clave; clave = k; pintarDibujo(); pintarLeyenda(); const i = misma && metros !== null ? f.curvas.findIndex(c => Math.abs(c.metros - metros) < 60) : -1; elegir(i < 0 ? null : i); },
    coche(pos) { const m = dibujo.firstChild; if (!coche || !m?.en) return; if (pos === null || pos === undefined) return coche.setAttribute("opacity", 0); const [x, y] = m.en(pos); coche.setAttribute("cx", x); coche.setAttribute("cy", y); coche.setAttribute("opacity", 1); },
  };
}
const pedirSitio = async r => { const res = await fetch("/api/circuito?" + new URLSearchParams({juego: r.juego, coche: r.coche, circuito: r.circuito}), {headers: {"X-Token": TOKEN}}); return res.ok ? res.json() : null; };

// En la pestaña Coche, el sitio donde se está rodando, al día con cada vuelta.
const Vivo = {esquema: null, firma: "", pidiendo: false};
async function pintarAqui(a) {
  const caja = $("aquiCaja"); if (!a) { Vivo.esquema?.coche(null); return; }
  Vivo.esquema ||= crearEsquema($("aquiEsquema")); Vivo.esquema.coche(a.pos); const firma = [a.juego, a.coche, a.circuito, a.vueltas].join("|"); if (firma === Vivo.firma || Vivo.pidiendo) return;
  Vivo.pidiendo = true; try { const f = await pedirSitio(a); Vivo.firma = firma; caja.hidden = !f; if (f) { poner("aquiTitulo", `${f.circuito} · ${f.coche}`); Vivo.esquema.pintar(f); Vivo.esquema.coche(a.pos); } } catch { /* a la siguiente */ } finally { Vivo.pidiendo = false; }
}
addEventListener("DOMContentLoaded", () => $("aquiEsquema").addEventListener("cambiado", () => { Vivo.firma = ""; }));
