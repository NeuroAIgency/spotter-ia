// El circuito visto desde arriba, con todos los coches y el sitio donde saldrías si pararas ahora.
const MapaVivo = {clave: "", mapa: null, coches: new Map(), elegido: null, gomas: true, hora: 0};
async function pintarMapaVivo(v) {
  const caja = $("mapaCaja"); caja.hidden = !v; if (!v) return;
  if (MapaVivo.clave !== v.clave) { MapaVivo.clave = v.clave; const r = await fetch("/api/mapavivo", {headers: {"X-Token": TOKEN}}); MapaVivo.mapa = r.ok ? await r.json() : null; dibujarMapaVivo(); }
  const m = MapaVivo, t = performance.now(); m.ritmo = v.ritmo; m.hora = t;
  const ya = new Set(); for (const c of v.coches) { ya.add(c.nombre); let e = m.coches.get(c.nombre); if (!e) { e = {g: svg("g", {class: "mapaCoche", tabindex: 0, role: "button"}), p: c.pos}; const r = svg("circle", {r: c.yo ? 17 : 13, stroke: "#0b0e12", "stroke-width": 3}), x = svg("text", {"text-anchor": "middle", y: 5, "font-size": c.yo ? 16 : 13, "font-weight": 700}); e.g.append(r, x, svg("circle", {r: 26, fill: "transparent"})); e.g.onclick = ev => { ev.stopPropagation(); m.elegido = m.elegido === c.nombre ? null : c.nombre; pintarFichaMapa(); }; e.g.onkeydown = ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); e.g.onclick(ev); } }; m.coches.set(c.nombre, e); m.capa?.append(e.g); }
    e.c = c; e.g.setAttribute("aria-label", `${c.puesto}. ${c.nombre}`); const [r, x] = e.g.children; r.setAttribute("fill", c.yo ? "#ffb000" : c.boxes ? "#39434f" : c.hueco !== null && Math.abs(c.hueco) < 1 ? "#ff5a4d" : "#c6ced8"); x.style.fill = "#0b0e12"; x.textContent = c.puesto || ""; }
  for (const [k, e] of m.coches) if (!ya.has(k)) { e.g.remove(); m.coches.delete(k); }
  // Que el mío quede siempre por encima.
  const yo = [...m.coches.values()].find(e => e.c.yo); if (yo && m.capa && m.capa.lastChild !== yo.g) m.capa.append(yo.g);
  m.zonas = v.zonas; $("mapaGomas").hidden = !v.zonas; pintarZona(); pintarFichaMapa(); if (!m.vivo) { m.vivo = true; requestAnimationFrame(moverMapa); }
}
function dibujarMapaVivo() {
  const m = MapaVivo.mapa || {x: Array.from({length: 181}, (_, i) => 500 + 440 * Math.cos(i * Math.PI / 90)), y: Array.from({length: 181}, (_, i) => 260 + 250 * Math.sin(i * Math.PI / 90)), ancho: 1000, alto: 520, cerrado: true, inventado: true}, M = 40, s = svg("svg", {viewBox: `${-M} ${-M} ${m.ancho + 2 * M} ${m.alto + 2 * M}`, role: "group", "aria-label": T("Mapa de la carrera")}), n = m.x.length;
  MapaVivo.en = p => { const k = (p % 1 + 1) % 1 * (n - 1), i = Math.min(n - 2, Math.floor(k)), r = k - i; return [m.x[i] + (m.x[i + 1] - m.x[i]) * r, m.y[i] + (m.y[i + 1] - m.y[i]) * r]; };
  const d = "M" + m.x.map((x, i) => `${x.toFixed(1)} ${m.y[i].toFixed(1)}`).join("L") + "Z", via = (c, w) => svg("path", {d, fill: "none", stroke: c, "stroke-width": w, "stroke-linejoin": "round"}); s.append(via("#0b0e12", 26), via("#3a4654", 16), via("#1a212a", 11));
  const [x, y] = MapaVivo.en(0), [u, v] = MapaVivo.en(.004), g = Math.atan2(v - y, u - x) * 180 / Math.PI; s.append(svg("rect", {x: -3, y: -15, width: 6, height: 30, fill: "#eef2f6", transform: `translate(${x} ${y}) rotate(${g})`}));
  MapaVivo.zona = svg("path", {fill: "none", "stroke-width": 11, "stroke-linecap": "round", class: "mapaZona"}); MapaVivo.sale = svg("g", {class: "mapaSale"}); MapaVivo.sale.append(svg("circle", {r: 15, fill: "none", stroke: "#fff", "stroke-width": 3, "stroke-dasharray": "5 4"})); MapaVivo.capa = svg("g", {}); s.append(MapaVivo.zona, MapaVivo.sale, MapaVivo.capa); for (const e of MapaVivo.coches.values()) MapaVivo.capa.append(e.g); s.onclick = () => { MapaVivo.elegido = null; pintarFichaMapa(); };
  $("mapaVivo").replaceChildren(s); $("mapaInventado").hidden = !m.inventado;
}
const SALES = {libre: ["#3ecf6b", "ok"], cerca: ["#ffb000", "alerta"], trafico: ["#ff5a4d", "aviso"]};
function pintarZona() {
  const z = MapaVivo.zonas?.[MapaVivo.gomas ? "con" : "sin"], hay = !!z && !!MapaVivo.zona; if (!MapaVivo.zona) return; MapaVivo.zona.style.display = MapaVivo.sale.style.display = hay ? "" : "none"; $("mapaSalida").hidden = !hay; if (!hay) return;
  $("mapaSalida").className = SALES[z.como][1]; const de = x => x ? `${x.nombre} a ${coma(x.segundos, 1)} s` : ""; poner("mapaSalida", [`Si paras ahora, sales el ${z.puesto}.`, z.delante && `Delante, ${de(z.delante)}.`, z.detras && `Detrás, ${de(z.detras)}.`, z.como === "libre" ? "Pista libre." : ""].filter(Boolean).map(T).join(" "));
  document.querySelectorAll("[data-mapagomas]").forEach(b => { const si = (b.dataset.mapagomas === "si") === MapaVivo.gomas; b.classList.toggle("activo", si); b.setAttribute("aria-pressed", si); b.onclick = () => { MapaVivo.gomas = b.dataset.mapagomas === "si"; pintarZona(); }; });
}
function moverMapa() {
  const m = MapaVivo; if (pestana !== "carrera" || document.hidden || $("mapaCaja").hidden) { m.vivo = false; return; }
  if (m.capa && m.ritmo > 0) {
    const pasa = Math.min(3, (performance.now() - m.hora) / 1000) / m.ritmo;
    // Entre dato y dato cada coche sigue a su ritmo; cuando llega el bueno, se corrige poco a poco para que no dé saltos.
    for (const e of m.coches.values()) { const meta = e.c.pos + (e.c.boxes ? 0 : pasa); let d = ((meta - e.p) % 1 + 1.5) % 1 - .5; e.p += Math.abs(d) > .08 ? d : d * .12; const [x, y] = m.en(e.p); e.g.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)})`); }
    const z = m.zonas?.[m.gomas ? "con" : "sin"]; if (z) { const p = z.pos + pasa, a = 2 / m.ritmo, l = []; for (let i = 0; i <= 16; i++) l.push(m.en(p - a + 2 * a * i / 16).map(q => q.toFixed(1)).join(" ")); m.zona.setAttribute("d", "M" + l.join("L")); m.zona.setAttribute("stroke", SALES[z.como][0]); const [x, y] = m.en(p); m.sale.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)})`); }
  }
  requestAnimationFrame(moverMapa);
}
function pintarFichaMapa() {
  const e = MapaVivo.coches.get(MapaVivo.elegido), c = e?.c, f = $("mapaFicha"); for (const x of MapaVivo.coches.values()) x.g.classList.toggle("elegido", x === e); f.hidden = !c; if (!c) return;
  const n = document.createElement("b"), datos = el("span", null, "nota"); n.textContent = `${c.puesto || "–"}. ${c.nombre}`; datos.textContent = [c.coche, c.hueco !== null && !c.yo && T(hueco(c.hueco)), c.ultima && `${T("Última")} ${c.ultima}`, c.mejor && `${T("Mejor")} ${c.mejor}`, c.paradas !== null && T(c.paradas === 1 ? "1 parada" : `${c.paradas || 0} paradas`), c.boxes && T("En boxes")].filter(Boolean).join(" · "); f.replaceChildren(n, datos);
}
