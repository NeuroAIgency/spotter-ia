// Pestaña Dashboard: la vista previa se dibuja con el mismo archivo que se le da a SimHub, con valores de ejemplo.
const Tablero = {elegido: null, pagina: 0, firma: "", panel: null, moviles: []};
const PAREJAS = [["#ffb000", "#2f6fd0"], ["#e10600", "#f2f2f2"], ["#1f5fd6", "#ff5a1f"], ["#00a19b", "#c6ced8"], ["#7ed321", "#12355b"], ["#d6249f", "#3b1a7a"]];
const PISTA = "M70 250C60 190 90 120 150 95C215 68 250 120 300 105C360 87 400 40 450 80C495 118 455 170 400 185C345 200 330 235 380 262C430 290 420 330 350 325C270 320 240 270 190 285C140 300 82 318 70 250Z";

function piezaDeTablero(p) {
  if (!p.Visible && !(Banco.activo && p.Bindings?.Visible)) return null;
  const mueve = Object.entries(p.Bindings || {}).filter(([k, b]) => b.Formula.Interpreter === 1 && !b.Formula.Expression.includes("$prop")), tipo = p.$type.split(".Models.")[1].split(",")[0], e = document.createElement("div"), color = c => c ? `#${c.slice(3)}${c.slice(1, 3)}` : "";
  e.style.cssText = `position:absolute;left:${p.Left}px;top:${p.Top}px;width:${p.Width}px;height:${p.Height}px;` + (p.Rotation ? `transform:rotate(${p.Rotation}deg);` : "") + (p.Opacity !== undefined ? `opacity:${p.Opacity / 100};` : "");
  if (mueve.length) { e.mueve = mueve.map(([k, b]) => [k, new Function(b.Formula.Expression)]); Tablero.moviles.push(e); }
  if (tipo === "TextItem") {
    const t = document.createElement("span"); t.textContent = p.Text; t.style.cssText = p.TextWrapping === 2 ? "" : "white-space:nowrap"; e.append(t);
    e.style.cssText += `display:flex;overflow:hidden;font:${{Bold: 700}[p.FontWeight] || 400} ${p.FontSize}px/1.25 "Segoe UI",system-ui,sans-serif;color:${color(p.TextColor)};align-items:${p.VerticalAlignment ? "center" : "flex-start"};justify-content:${["flex-start", "center", "flex-end"][p.HorizontalAlignment]};text-align:${["left", "center", "right"][p.HorizontalAlignment]}`;
  } else if (tipo === "RectangleItem") e.style.cssText += `background:${color(p.BackgroundColor)};border-radius:${p.BorderStyle?.RadiusTopLeft || 0}px`;
  else if (tipo === "GradientItem") { const g = p.Color.LinearGradientBrush, q = g["LinearGradientBrush.GradientStops"].GradientStop.map(s => color(s["@Color"])); e.style.background = `linear-gradient(${g["@StartPoint"] === "0.5,1" ? "to top" : "to bottom"},${q.join(",")})`; }
  else if (tipo === "ImageItem" && p.Image.startsWith("sim_")) { const m = p.Image.match(/^sim_(horquilla|c\d)(i?)$/); e.append(lienzoSimbolo(m ? m[1] : p.Image.slice(4), !!(m && m[2]), p.Width)); }
  else if (tipo === "VideoItem" || tipo === "ImageItem" && !Tablero.conVideo) {
    // Aquí el fondo, el dorsal y el nombre se dibujan en directo: es lo mismo que luego va en el vídeo o en la imagen.
    const l = document.createElement("canvas"); l.width = 800; l.height = 480; l.style.cssText = "display:block;width:100%;height:100%"; e.append(l); const f = s => pintarEspera(l, s); if (tipo === "VideoItem") { e.mueve = [["fondo", f]]; Tablero.moviles.push(e); } f(0); }
  else if (tipo === "ImageItem") return null;   // la foto de debajo del vídeo
  else if (tipo === "LinearGaugeItem") { const i = document.createElement("i"); i.style.cssText = `display:block;height:100%;width:${100 * p.Value / p.Maximum}%;background:${color(p.GaugeColor)}`; e.style.background = color(p.BackgroundColor); e.append(i); }
  else if (tipo === "EllipseItem") e.style.cssText += `background:${color(p.FillColor)};border-radius:50%;box-sizing:border-box;border:${p.EllipseThickness}px solid ${color(p.EllipseColor)}`;
  else if (tipo === "Layer" || tipo === "ButtonItem") e.append(...p.Childrens.map(piezaDeTablero).filter(Boolean));
  else if (tipo === "GeneratedMapItem") {
    const s = svg("svg", {viewBox: "0 0 520 390", width: "100%", height: "100%"}), via = (c, w) => svg("path", {d: PISTA, fill: "none", stroke: c, "stroke-width": w}); s.append(via(color(p.TrackBorderColor), 14), via(color(p.TrackColor), 9));
    [[150, 95, p.OpponentStyle, 1], [300, 105, p.OpponentStyle, 2], [400, 185, p.OpponentStyle, 3], [350, 325, p.PlayerStyle, 4], [190, 285, p.OpponentStyle, 5]].forEach(([x, y, q, n]) => { const t = svg("text", {x, y: y + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 700}); t.textContent = n; t.style.fill = color(q.LabelColor); s.append(svg("circle", {cx: x, cy: y, r: q.DotRadius / 2, fill: color(q.DotColor), stroke: "#0b0e12", "stroke-width": 2}), t); }); e.append(s);
  }
  if (Banco.activo && p.Bindings) { e.verComo = e.style.display; if (!p.Visible) e.style.display = "none"; Banco.piezas.push([e, p]); }
  return e;
}

/** Las letras se cargan una vez, con un nombre nuestro: así la vista previa no depende de las que tenga Windows. */
async function cargarLetras(t) {
  if (Tablero.cargadas) return Tablero.cargando; Tablero.cargadas = 1; return Tablero.cargando = (async () => {
  await Promise.all(Object.keys(t.letras).map(async k => { try { const f = await new FontFace(`letra_${k}`, `url(/letra_${k}.ttf)`).load(); document.fonts.add(f); } catch (err) { /* se verá con la de siempre */ } }));
  await cargarFoto().catch(() => {}); Tablero.cargadas = 2; if (Tablero.panel) verPagina(Tablero.pagina); pintarMuestras(t); })();
}

function verPagina(n) { Banco.piezas = [];
  const p = Tablero.panel; if (!p) return; Tablero.pagina = Math.max(0, Math.min(p.Screens.length - 1, n)); const hoja = document.createElement("div"); Tablero.moviles = [];
  hoja.style.cssText = `position:absolute;left:0;top:0;width:${p.BaseWidth}px;height:${p.BaseHeight}px;transform-origin:0 0;transform:scale(${$("tableroVista").clientWidth / p.BaseWidth});background:#${p.Screens[Tablero.pagina].BackgroundColor.slice(3)}`;
  Tablero.conVideo = p.Screens[Tablero.pagina].Items.some(x => x.$type.includes("VideoItem"));
  hoja.append(...p.Screens[Tablero.pagina].Items.map(piezaDeTablero).filter(Boolean)); const misma = Tablero.vista === Tablero.pagina; Tablero.vista = Tablero.pagina; $("tableroVista").replaceChildren(hoja); if (!misma) animar(hoja, [{opacity: .3}, {opacity: 1}], 200); if (ultimo.tablero) pintarEditor(ultimo.tablero);
  $("tableroVista").setAttribute("aria-label", `${T("Vista previa")}: ${p.Screens[Tablero.pagina].Name}`);
  $("tableroPaginas").replaceChildren(...p.Screens.map((s, i) => { const b = document.createElement("button"); b.className = "boton" + (i === Tablero.pagina ? " activo" : ""); b.textContent = s.Name; b.setAttribute("aria-pressed", i === Tablero.pagina); b.onclick = () => { Editor.elegido = -1; verPagina(i); }; return b; }));
}

/** Un solo dibujante para todo: cada lienzo con WebGL propio agotaría la gráfica. */
function fondoVivo() { return Tablero.vivo ||= new FondoVivo(800, 480); }
function pintarFondo(lienzo, segundos, cual = Tablero.elegido.fondo) {
  const f = fondoVivo(), e = Tablero.elegido, F = FONDOS_LUZ[cual]; if (!f.g || !F) return; f.dibujar(cual, segundos / F[1] % 1, e.color, e.color2); lienzo.getContext("2d").drawImage(f.lienzo, 0, 0, lienzo.width, lienzo.height);
}
const deEspera_ = () => ({...Tablero.elegido, foto: Tablero.foto, sello: Tablero.sello});
/** La pantalla de espera entera, en el segundo que toque. */
function pintarEspera(lienzo, segundos) {
  const g = lienzo.getContext("2d"), o = deEspera_(), F = FONDOS_LUZ[o.fondo], u = F ? segundos / F[1] % 1 : 0; g.clearRect(0, 0, 800, 480); if (F) { pintarFondo(lienzo, segundos); Dorsales.velo(g); } Dorsales.encima(g, o, u);
}
async function cargarFoto() {
  const r = await fetch("/api/tablerofoto", {headers: {"X-Token": TOKEN}}); if (r.status === 200) { Tablero.foto = await createImageBitmap(await r.blob()); Tablero.sello = Date.now(); }
}
async function elegirFoto(archivo) {
  if (!archivo) return; try { const b = await createImageBitmap(archivo), k = Math.min(1, 1400 / Math.max(b.width, b.height)), l = document.createElement("canvas"); l.width = Math.round(b.width * k); l.height = Math.round(b.height * k); l.getContext("2d").drawImage(b, 0, 0, l.width, l.height); await subirPieza("textura.jpg", await new Promise(r => l.toBlob(r, "image/jpeg", .88))); Tablero.foto = b; Tablero.sello = Date.now(); Tablero.elegido.textura = "foto"; Tablero.pagina = 0; Tablero.firma = ""; pintarTablero(ultimo.tablero); }
  catch (e) { poner("tableroMensaje", "No puedo abrir esa imagen. Prueba con un JPG o un PNG."); $("tableroMensaje").className = "aviso"; }
}
const subirPieza = async (n, cuerpo) => { const r = await (await fetch("/api/tableropieza?n=" + n, {method: "POST", headers: {"X-Token": TOKEN}, body: cuerpo})).json(); if (r.error) throw Error(r.error); };
/** Cada estilo y cada textura, dibujados con su número y sus colores. */
function pintarMuestras(t) {
  const e = Tablero.elegido, elegir = (k, v) => { e[k] = v; Tablero.pagina = 0; pintarTablero(ultimo.tablero); }, base = {...deEspera_(), dorsal: e.dorsal || "27"};
  const caja = (id, k, lista, W, H, o) => cambio(id, [e[k], base.dorsal, e.letra_dorsal, e.color, e.color2, k === "estilo" ? e.textura : 0, Tablero.sello, Tablero.cargadas === 2, IDIOMA], c => c.replaceChildren(...Object.entries(lista).map(([v, n]) => {
    const b = document.createElement("button"), l = document.createElement("canvas"), s = document.createElement("span"); l.width = W; l.height = H; s.textContent = T(n); b.className = v === e[k] ? "activo" : ""; b.setAttribute("aria-pressed", v === e[k]); b.append(l, s); if (o(l, v) === false) return b; b.onclick = () => v === "foto" ? $("tableroFoto").click() : elegir(k, v); return b; })));
  caja("tableroEstilos", "estilo", t.estilos, 220, 124, (l, v) => Dorsales.muestra(l, {...base, estilo: v}));
  caja("tableroTexturas", "textura", t.texturas, 150, 90, (l, v) => { Dorsales.TEXTURAS[v][1](l.getContext("2d"), 150, 90, e.color, e.color2, Tablero.foto); });
  // El 3D real tiene sus propios giros; los demás estilos, los suyos.
  const suyos = e.estilo === "real" ? {...t.movimientos3d, quieto: t.movimientos.quieto} : t.movimientos; if (!(e.movimiento in suyos)) e.movimiento = Object.keys(suyos)[0];
  cambio("tableroMovimientos", [e.movimiento, e.estilo === "real", IDIOMA], c => c.replaceChildren(...Object.entries(suyos).map(([v, n]) => { const b = el("button", n, "boton" + (v === e.movimiento ? " activo" : "")); b.onclick = () => elegir("movimiento", v); return b; })));
}
/** Las miniaturas, con sus colores. Al pasar por encima, se mueve. */
function pintarMiniaturas(t) {
  const e = Tablero.elegido, elegir = k => { e.fondo = k; Tablero.pagina = 0; pintarTablero(ultimo.tablero); };
  cambio("tableroFondos", [e.fondo, e.color, e.color2, IDIOMA], c => c.replaceChildren(...t.de_luz.map(k => {
    const b = document.createElement("button"), l = document.createElement("canvas"), s = document.createElement("span"); l.width = 264; l.height = 158; s.textContent = T(t.fondos[k]); b.className = k === e.fondo ? "activo" : ""; b.setAttribute("aria-pressed", k === e.fondo); b.append(l, s); pintarFondo(l, FONDOS_LUZ[k][1] * .13, k); b.onclick = () => elegir(k);
    let vivo = false, t0 = 0; const paso = ahora => { if (!vivo) return; pintarFondo(l, FONDOS_LUZ[k][1] * .13 + (ahora - t0) / 1000, k); requestAnimationFrame(paso); }; b.onpointerenter = () => { vivo = true; t0 = performance.now(); requestAnimationFrame(paso); }; b.onpointerleave = () => { vivo = false; }; return b;
  })));
  cambio("tableroLigeros", [e.fondo, IDIOMA], c => c.replaceChildren(el("span", "Más sencillos, para PC justos:", "nota"), ...Object.keys(t.fondos).filter(k => !t.de_luz.includes(k)).map(k => { const b = el("button", t.fondos[k], "boton" + (k === e.fondo ? " activo" : "")); b.onclick = () => elegir(k); return b; })));
}
/** La pantalla de espera hecha vídeo, y una foto suya, para que SimHub las tenga. Con un fondo ligero basta la imagen del dorsal. */
async function mandarFondo(avisar) {
  await cargarLetras(ultimo.tablero); const e = Tablero.elegido, F = FONDOS_LUZ[e.fondo], hoja = document.createElement("canvas"), g = hoja.getContext("2d"), o = deEspera_(), jpg = (l, tipo, q) => new Promise(r => l.toBlob(r, tipo, q)); hoja.width = 800; hoja.height = 480;
  if (!F) { Dorsales.encima(g, {...o, animado: false}, 0); return subirPieza("numero.png", await jpg(hoja, "image/png")); }
  const f = new FondoVivo(800, 480); if (!f.g) throw Error("Este PC no puede dibujar estos fondos. Elige uno de los sencillos.");
  const pintar = u => { f.dibujar(e.fondo, u, e.color, e.color2); g.drawImage(f.lienzo, 0, 0); Dorsales.velo(g); Dorsales.encima(g, o, u); }; pintar(0); await subirPieza("fondo.jpg", await jpg(hoja, "image/jpeg", .9));
  if (e.animado) { const v = await Video.hacer(hoja, pintar, F[1], avisar); await subirPieza("fondo.webm", v.webm); if (v.mp4) await subirPieza("fondo.mp4", v.mp4); }
  f.g.getExtension("WEBGL_lose_context")?.loseContext();
}

function moverTablero() {
  if (pestana === "tablero" && !document.hidden) Tablero.moviles.forEach(e => e.mueve.forEach(([k, f]) => { const v = k === "fondo" ? 0 : f(); if (k === "Left") e.style.left = v + "px"; else if (k === "Opacity") e.style.opacity = v / 100; else if (k === "fondo") f(performance.now() / 1000); else if (k === "Rotation") e.style.transform = `rotate(${v}deg)`; }));
  requestAnimationFrame(moverTablero);
}

async function pedirTablero() {
  const e = Tablero.elegido, q = new URLSearchParams({...e, animado: e.animado ? 1 : 0, paradas_solas: e.paradas_solas ? 1 : 0, paginas: e.paginas.join(","), propias: JSON.stringify(e.propias)}).toString(); if (q === Tablero.firma) return; Tablero.firma = q;
  const r = await fetch("/api/tablero?" + q, {headers: {"X-Token": TOKEN}}); if (r.ok && Tablero.firma === q) { Tablero.panel = await r.json(); verPagina(Tablero.pagina); }
}

const DE_TABLERO = ["color", "color2", "nombre", "dorsal", "letra_dorsal", "letra_nombre", "estilo", "textura", "movimiento", "fondo", "animado", "paginas", "propias", "tema", "color_texto", "cambio", "cambio_a", "cambio_color", "paradas_solas"];
function pintarTablero(t) {
  if (t.simbolos) simbolosNuevos(...t.simbolos);
  if (!Tablero.elegido) Tablero.elegido = Object.fromEntries(DE_TABLERO.map(k => [k, structuredClone((t.borrador || t)[k])]));
  const e = Tablero.elegido, distinto = DE_TABLERO.some(k => JSON.stringify(e[k]) !== JSON.stringify(t[k])), tocar = (k, v) => { e[k] = v; pintarTablero(ultimo.tablero); };
  cambio("tableroColores", [e.color, e.color2], c => c.replaceChildren(...PAREJAS.map(([a, b]) => { const x = document.createElement("button"), si = a === e.color && b === e.color2; x.className = "tinte" + (si ? " activo" : ""); x.style.background = `linear-gradient(115deg,${a} 50%,${b} 50%)`; x.setAttribute("aria-label", `${a} ${b}`); x.setAttribute("aria-pressed", si); x.onclick = () => { e.color2 = b; tocar("color", a); }; return x; })));
  for (const [id, k] of [["tableroColor", "color"], ["tableroColor2", "color2"], ["tableroNombre", "nombre"], ["tableroDorsal", "dorsal"]]) { const x = $(id); if (x !== document.activeElement) x.value = e[k]; x.oninput = () => { if (k === "nombre" || k === "dorsal") Tablero.pagina = 0; tocar(k, x.value); }; }
  const deEspera = (k, v) => { Tablero.pagina = 0; tocar(k, v); };
  for (const [id, k, muestra] of [["letraDorsal", "letra_dorsal", e.dorsal || "27"], ["letraNombre", "letra_nombre", (e.nombre || "ABC").slice(0, 4).toUpperCase()]]) cambio(id, [e[k], muestra, IDIOMA], c => c.replaceChildren(...Object.entries(t.letras).map(([l, n]) => {
    const b = document.createElement("button"), s = document.createElement("span"); s.textContent = muestra; b.append(s); b.style.fontFamily = `letra_${l}`; b.title = T(n); b.setAttribute("aria-label", T(n)); b.className = l === e[k] ? "activo" : ""; b.setAttribute("aria-pressed", l === e[k]); b.onclick = () => deEspera(k, l); return b; })));
  pintarMiniaturas(t);
  if (Tablero.cargadas === 2) pintarMuestras(t);
  $("tableroAnimado").disabled = e.fondo === "liso"; $("tableroAnimado").checked = e.animado; $("tableroAnimado").onchange = x => { Tablero.pagina = 0; tocar("animado", x.target.checked); };
  poner("tableroPoner", t.puesto ? distinto ? "Guardar los cambios" : "Volver a ponerlo" : "Ponerlo en SimHub"); $("tableroQuitar").hidden = !t.puesto; $("tableroPoner").classList.toggle("principal", !t.puesto || distinto);
  $("tableroMovil").hidden = !t.direccion; poner("tableroDireccion", t.direccion);
  pintarPaginas(t); pintarColoresYLuz(t); pintarEditor(t); cargarLetras(t); pedirTablero();
  // Con un fondo ligero el dashboard no cambia al tocar el dorsal, pero la imagen sí.
  const ligero = JSON.stringify(e); if (Tablero.pagina === 0 && !(e.fondo in FONDOS_LUZ) && Tablero.panel && Tablero.ligero !== ligero) verPagina(0); Tablero.ligero = ligero;
}

addEventListener("DOMContentLoaded", () => {
  const mandar = async (boton, datos, bien) => { boton.disabled = true; try { const r = await enviar("/api/revision", {que: "tablero", ...datos}), x = await r.json().catch(() => ({})); poner("tableroMensaje", x.error || bien); $("tableroMensaje").className = x.error ? "aviso" : "ok"; } finally { boton.disabled = false; } };
  $("tableroPoner").onclick = async e => {
    const b = e.target; b.disabled = true; $("tableroMensaje").className = "nota";
    try { if (Tablero.elegido.propias.some(p => p.piezas.some(z => z[0] === "nota_rally"))) await mandarSimbolos(); await mandarFondo(p => poner("tableroMensaje", `Dibujando el fondo: ${Math.round(p * 100)} %`)); } catch (x) { poner("tableroMensaje", x.message); $("tableroMensaje").className = "aviso"; b.disabled = false; return; }
    await mandar(b, Tablero.elegido, "Puesto. Si no lo ves en Dash Studio, cierra SimHub y vuelve a abrirlo.");
  };
  $("tableroQuitar").onclick = e => mandar(e.target, {quitar: true}, "Quitado de SimHub.");
  moverTablero(); $("tableroFoto").onchange = e => { elegirFoto(e.target.files[0]); e.target.value = ""; };
  new ResizeObserver(() => Tablero.panel && $("tableroVista").clientWidth && verPagina(Tablero.pagina)).observe($("tableroVista"));
});
