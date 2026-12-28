// Pestaña Dashboard: la vista previa se dibuja con el mismo archivo que se le da a SimHub, con valores de ejemplo.
const Tablero = {elegido: null, pagina: 0, firma: "", panel: null, moviles: [], familias: {}};
const PAREJAS = [["#ffb000", "#2f6fd0"], ["#e10600", "#f2f2f2"], ["#1f5fd6", "#ff5a1f"], ["#00a19b", "#c6ced8"], ["#7ed321", "#12355b"], ["#d6249f", "#3b1a7a"]];
const PISTA = "M70 250C60 190 90 120 150 95C215 68 250 120 300 105C360 87 400 40 450 80C495 118 455 170 400 185C345 200 330 235 380 262C430 290 420 330 350 325C270 320 240 270 190 285C140 300 82 318 70 250Z";

function piezaDeTablero(p) {
  if (!p.Visible) return null;
  const mueve = Object.entries(p.Bindings || {}).filter(([k, b]) => b.Formula.Interpreter === 1), tipo = p.$type.split(".Models.")[1].split(",")[0], e = document.createElement("div"), color = c => c ? `#${c.slice(3)}${c.slice(1, 3)}` : "";
  e.style.cssText = `position:absolute;left:${p.Left}px;top:${p.Top}px;width:${p.Width}px;height:${p.Height}px;` + (p.Rotation ? `transform:rotate(${p.Rotation}deg);` : "") + (p.Opacity !== undefined ? `opacity:${p.Opacity / 100};` : "");
  if (mueve.length) { e.mueve = mueve.map(([k, b]) => [k, new Function(b.Formula.Expression)]); Tablero.moviles.push(e); }
  if (tipo === "TextItem") {
    const t = document.createElement("span"); t.textContent = p.Text; t.style.cssText = (p.TextWrapping === 2 ? "" : "white-space:nowrap;") + (Tablero.familias[p.Font] ? "line-height:normal;margin:0 -200px" : ""); e.append(t);
    e.style.cssText += `display:flex;overflow:hidden;font:${{Bold: 700}[p.FontWeight] || 400} ${p.FontSize}px/1.25 ${Tablero.familias[p.Font] || '"Segoe UI",system-ui,sans-serif'};color:${color(p.TextColor)};align-items:${p.VerticalAlignment ? "center" : "flex-start"};justify-content:${["flex-start", "center", "flex-end"][p.HorizontalAlignment]};text-align:${["left", "center", "right"][p.HorizontalAlignment]}`;
  } else if (tipo === "RectangleItem") e.style.cssText += `background:${color(p.BackgroundColor)};border-radius:${p.BorderStyle?.RadiusTopLeft || 0}px`;
  else if (tipo === "GradientItem") { const g = p.Color.LinearGradientBrush, q = g["LinearGradientBrush.GradientStops"].GradientStop.map(s => color(s["@Color"])); e.style.background = `linear-gradient(${g["@StartPoint"] === "0.5,1" ? "to top" : "to bottom"},${q.join(",")})`; }
  else if (tipo === "LinearGaugeItem") { const i = document.createElement("i"); i.style.cssText = `display:block;height:100%;width:${100 * p.Value / p.Maximum}%;background:${color(p.GaugeColor)}`; e.style.background = color(p.BackgroundColor); e.append(i); }
  else if (tipo === "EllipseItem") e.style.cssText += `background:${color(p.FillColor)};border-radius:50%;box-sizing:border-box;border:${p.EllipseThickness}px solid ${color(p.EllipseColor)}`;
  else if (tipo === "Layer" || tipo === "ButtonItem") e.append(...p.Childrens.map(piezaDeTablero).filter(Boolean));
  else if (tipo === "GeneratedMapItem") {
    const s = svg("svg", {viewBox: "0 0 520 390", width: "100%", height: "100%"}), via = (c, w) => svg("path", {d: PISTA, fill: "none", stroke: c, "stroke-width": w}); s.append(via(color(p.TrackBorderColor), 14), via(color(p.TrackColor), 9));
    [[150, 95, p.OpponentStyle, 1], [300, 105, p.OpponentStyle, 2], [400, 185, p.OpponentStyle, 3], [350, 325, p.PlayerStyle, 4], [190, 285, p.OpponentStyle, 5]].forEach(([x, y, q, n]) => { const t = svg("text", {x, y: y + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 700}); t.textContent = n; t.style.fill = color(q.LabelColor); s.append(svg("circle", {cx: x, cy: y, r: q.DotRadius / 2, fill: color(q.DotColor), stroke: "#0b0e12", "stroke-width": 2}), t); }); e.append(s);
  }
  return e;
}

/** Las letras se cargan una vez, con un nombre nuestro: así la vista previa no depende de las que tenga Windows. */
async function cargarLetras(t) {
  if (Tablero.cargadas) return; Tablero.cargadas = true;
  await Promise.all(Object.keys(t.letras).map(async k => { try { const f = await new FontFace(`letra_${k}`, `url(/letra_${k}.ttf)`).load(); document.fonts.add(f); } catch (err) { /* se verá con la de siempre */ } }));
  if (Tablero.panel) verPagina(Tablero.pagina);
}

function verPagina(n) {
  const p = Tablero.panel; if (!p) return; Tablero.pagina = Math.max(0, Math.min(p.Screens.length - 1, n)); const hoja = document.createElement("div"); Tablero.moviles = [];
  hoja.style.cssText = `position:absolute;left:0;top:0;width:${p.BaseWidth}px;height:${p.BaseHeight}px;transform-origin:0 0;transform:scale(${$("tableroVista").clientWidth / p.BaseWidth});background:#0b0e12`;
  hoja.append(...p.Screens[Tablero.pagina].Items.map(piezaDeTablero).filter(Boolean)); $("tableroVista").replaceChildren(hoja); animar(hoja, [{opacity: .3}, {opacity: 1}], 200);
  $("tableroVista").setAttribute("aria-label", `${T("Vista previa")}: ${p.Screens[Tablero.pagina].Name}`);
  $("tableroPaginas").replaceChildren(...p.Screens.map((s, i) => { const b = document.createElement("button"); b.className = "boton" + (i === Tablero.pagina ? " activo" : ""); b.textContent = s.Name; b.setAttribute("aria-pressed", i === Tablero.pagina); b.onclick = () => verPagina(i); return b; }));
}

function moverTablero() {
  if (pestana === "tablero" && !document.hidden) Tablero.moviles.forEach(e => e.mueve.forEach(([k, f]) => { const v = f(); if (k === "Left") e.style.left = v + "px"; else if (k === "Opacity") e.style.opacity = v / 100; else if (k === "Rotation") e.style.transform = `rotate(${v}deg)`; }));
  requestAnimationFrame(moverTablero);
}

async function pedirTablero() {
  const e = Tablero.elegido, q = new URLSearchParams({...e, animado: e.animado ? 1 : 0, paginas: e.paginas.join(",")}).toString(); if (q === Tablero.firma) return; Tablero.firma = q;
  const r = await fetch("/api/tablero?" + q, {headers: {"X-Token": TOKEN}}); if (r.ok && Tablero.firma === q) { Tablero.panel = await r.json(); verPagina(Tablero.pagina); }
}

const DE_TABLERO = ["color", "color2", "nombre", "dorsal", "letra_dorsal", "letra_nombre", "estilo", "fondo", "animado", "paginas"];
function pintarTablero(t) {
  if (!Tablero.elegido) Tablero.elegido = Object.fromEntries(DE_TABLERO.map(k => [k, structuredClone(t[k])]));
  const e = Tablero.elegido, distinto = DE_TABLERO.some(k => String(e[k]) !== String(t[k])), tocar = (k, v) => { e[k] = v; pintarTablero(ultimo.tablero); };
  cambio("tableroColores", [e.color, e.color2], c => c.replaceChildren(...PAREJAS.map(([a, b]) => { const x = document.createElement("button"), si = a === e.color && b === e.color2; x.className = "tinte" + (si ? " activo" : ""); x.style.background = `linear-gradient(115deg,${a} 50%,${b} 50%)`; x.setAttribute("aria-label", `${a} ${b}`); x.setAttribute("aria-pressed", si); x.onclick = () => { e.color2 = b; tocar("color", a); }; return x; })));
  for (const [id, k] of [["tableroColor", "color"], ["tableroColor2", "color2"], ["tableroNombre", "nombre"], ["tableroDorsal", "dorsal"]]) { const x = $(id); if (x !== document.activeElement) x.value = e[k]; x.oninput = () => { if (k === "nombre" || k === "dorsal") Tablero.pagina = 0; tocar(k, x.value); }; }
  const deEspera = (k, v) => { Tablero.pagina = 0; tocar(k, v); };
  for (const [id, k, muestra] of [["letraDorsal", "letra_dorsal", e.dorsal || "27"], ["letraNombre", "letra_nombre", (e.nombre || "ABC").slice(0, 4).toUpperCase()]]) cambio(id, [e[k], muestra, IDIOMA], c => c.replaceChildren(...Object.entries(t.letras).map(([l, n]) => {
    const b = document.createElement("button"), s = document.createElement("span"); s.textContent = muestra; b.append(s); b.style.fontFamily = `letra_${l}`; b.title = T(n); b.setAttribute("aria-label", T(n)); b.className = l === e[k] ? "activo" : ""; b.setAttribute("aria-pressed", l === e[k]); b.onclick = () => deEspera(k, l); return b; })));
  for (const [id, k, lista] of [["tableroEstilo", "estilo", t.estilos], ["tableroFondo", "fondo", t.fondos]]) { const s = $(id); if (!s.options.length) s.replaceChildren(...Object.entries(lista).map(([v, n]) => { const o = el("option", n); o.value = v; return o; })); if (s !== document.activeElement) s.value = e[k]; s.onchange = () => { deEspera(k, s.value); s.blur(); }; }
  $("tableroAnimado").disabled = e.fondo === "liso"; $("tableroAnimado").checked = e.animado; $("tableroAnimado").onchange = x => { Tablero.pagina = 0; tocar("animado", x.target.checked); };
  cambio("tableroCuales", [e.paginas, Object.keys(t.todas)], c => c.replaceChildren(...Object.entries(t.todas).map(([k, n]) => { const l = el("label", null, "marca"), i = document.createElement("input"); i.type = "checkbox"; i.checked = e.paginas.includes(k); i.disabled = i.checked && e.paginas.length === 1;
    i.onchange = () => tocar("paginas", Object.keys(t.todas).filter(x => x === k ? i.checked : e.paginas.includes(x))); l.append(i, el("span", n)); return l; })));
  poner("tableroPoner", t.puesto ? distinto ? "Guardar los cambios" : "Volver a ponerlo" : "Ponerlo en SimHub"); $("tableroQuitar").hidden = !t.puesto; $("tableroPoner").classList.toggle("principal", !t.puesto || distinto);
  $("tableroMovil").hidden = !t.direccion; poner("tableroDireccion", t.direccion);
  Tablero.familias = t.familias; cargarLetras(t); pedirTablero();
}

addEventListener("DOMContentLoaded", () => {
  const mandar = async (boton, datos, bien) => { boton.disabled = true; try { const r = await enviar("/api/revision", {que: "tablero", ...datos}), x = await r.json().catch(() => ({})); poner("tableroMensaje", x.error || (x.reiniciar ? "Puesto. La letra es nueva: cierra SimHub y vuelve a abrirlo para que la coja." : bien)); $("tableroMensaje").className = x.error ? "aviso" : "ok"; } finally { boton.disabled = false; } };
  $("tableroPoner").onclick = e => mandar(e.target, Tablero.elegido, "Puesto. Si no lo ves en Dash Studio, cierra SimHub y vuelve a abrirlo.");
  $("tableroQuitar").onclick = e => mandar(e.target, {quitar: true}, "Quitado de SimHub.");
  moverTablero();
  new ResizeObserver(() => Tablero.panel && $("tableroVista").clientWidth && verPagina(Tablero.pagina)).observe($("tableroVista"));
});
