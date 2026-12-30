// Pestaña Dashboard: la vista previa se dibuja con el mismo archivo que se le da a SimHub, con valores de ejemplo.
const Tablero = {elegido: null, pagina: 0, firma: "", panel: null, moviles: [], fotos: {}};
const PAREJAS = [["#ffb000", "#2f6fd0"], ["#e10600", "#f2f2f2"], ["#1f5fd6", "#ff5a1f"], ["#00a19b", "#c6ced8"], ["#7ed321", "#12355b"], ["#d6249f", "#3b1a7a"], ["#4dff1f", "#ff2f7a"]];
/** Diseños enteros de la pantalla de espera: cada uno cambia el aspecto, no lo que has escrito. */
const ESPERAS = {estelas: ["Estelas de neón", {color: "#4dff1f", color2: "#ff2f7a", fondo: "estelas", fondo_a: "", fondo_b: "", fondo_vel: 100, fondo_brillo: 100, fondo_cuantas: 100, fondo_cola: 100, fondo_grosor: 100, fondo_sentido: "ambos", animado: true, letra_dorsal: "turbo", estilo: "luz", textura: "uno", movimiento: "quieto", tam: 68, separa: 6, inclina: 0, color_a: "", color_b: "", letra_nombre: "turbo", estilo_nombre: "luz", textura_nombre: "dos", movimiento_nombre: "quieto", tam_nombre: 56, separa_nombre: 2, inclina_nombre: 0, color_a_nombre: "", color_b_nombre: "", franja: "ninguna", sitio_nombre: "junto", reloj_espera: true, juego_espera: true, logo_espera: "marca"}]};
const PISTA = "M70 250C60 190 90 120 150 95C215 68 250 120 300 105C360 87 400 40 450 80C495 118 455 170 400 185C345 200 330 235 380 262C430 290 420 330 350 325C270 320 240 270 190 285C140 300 82 318 70 250Z";

function piezaDeTablero(p) {
  if (!p.Visible && !(Banco.activo && p.Bindings?.Visible)) return null;
  const mueve = Object.entries(p.Bindings || {}).filter(([k, b]) => b.Formula.Interpreter === 1 && !b.Formula.Expression.includes("$prop")), tipo = p.$type.split(".Models.")[1].split(",")[0], e = document.createElement("div"), color = c => c ? `#${c.slice(3)}${c.slice(1, 3)}` : "";
  e.style.cssText = `position:absolute;left:${p.Left}px;top:${p.Top}px;width:${p.Width}px;height:${p.Height}px;` + (p.Rotation ? `transform:rotate(${p.Rotation}deg);` : "") + (p.Opacity !== undefined ? `opacity:${p.Opacity / 100};` : "");
  if (mueve.length) { e.mueve = mueve.map(([k, b]) => [k, new Function(b.Formula.Expression)]); Tablero.moviles.push(e); }
  if (tipo === "TextItem") {
    const t = document.createElement("span"); t.textContent = p.Text; t.style.cssText = p.TextWrapping === 2 ? "" : "white-space:nowrap"; e.append(t);
    e.style.cssText += `display:flex;overflow:hidden;font:${{Bold: 700}[p.FontWeight] || 400} ${p.FontSize}px/${Tablero.datos?.familias[p.Font] ? "normal" : 1.25} ${Tablero.datos?.familias[p.Font] ? `letra_${Tablero.datos.familias[p.Font]},` : ""}"Segoe UI",system-ui,sans-serif;color:${color(p.TextColor)};align-items:${p.VerticalAlignment ? "center" : "flex-start"};justify-content:${["flex-start", "center", "flex-end"][p.HorizontalAlignment]};text-align:${["left", "center", "right"][p.HorizontalAlignment]}`;
  } else if (tipo === "RectangleItem") e.style.cssText += `background:${color(p.BackgroundColor)};border-radius:${p.BorderStyle?.RadiusTopLeft || 0}px;box-sizing:border-box` + (p.BorderStyle?.BorderColor ? `;border:0 solid ${color(p.BorderStyle.BorderColor)};border-width:${["Top", "Right", "Bottom", "Left"].map(k => (p.BorderStyle["Border" + k] || 0) + "px").join(" ")}` : "");
  else if (tipo === "GradientItem") { const g = p.Color.LinearGradientBrush, q = g["LinearGradientBrush.GradientStops"].GradientStop.map(s => color(s["@Color"])); e.style.background = `linear-gradient(${g["@StartPoint"] === "0.5,1" ? "to top" : "to bottom"},${q.join(",")})`; }
  else if (tipo === "ImageItem" && p.Image.startsWith("sim_")) { const m = p.Image.match(/^sim_(horquilla|c\d)(i?)$/); e.append(lienzoSimbolo(m ? m[1] : p.Image.slice(4), !!(m && m[2]), p.Width)); }
  else if (tipo === "ImageItem" && p.Image.startsWith("pag_")) { const h = hojaDeFondo(p.Image.slice(4)), l = document.createElement("canvas"); l.width = h.width; l.height = h.height; l.getContext("2d").drawImage(h, 0, 0); l.style.cssText = "display:block;width:100%;height:100%"; e.append(l); }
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
  hoja.append(...p.Screens[Tablero.pagina].Items.map(piezaDeTablero).filter(Boolean)); const misma = Tablero.vista === Tablero.pagina; Tablero.vista = Tablero.pagina; $("tableroVista").replaceChildren(hoja); if (!misma) animar(hoja, [{opacity: .3}, {opacity: 1}], 200); if (ultimo.tablero) { pintarEditor(ultimo.tablero); pintarFondoDePagina(ultimo.tablero); }
  $("tableroVista").setAttribute("aria-label", `${T("Vista previa")}: ${p.Screens[Tablero.pagina].Name}`);
  $("tableroPaginas").replaceChildren(...p.Screens.map((s, i) => { const b = document.createElement("button"); b.className = "boton" + (i === Tablero.pagina ? " activo" : ""); b.textContent = s.Name; b.setAttribute("aria-pressed", i === Tablero.pagina); b.onclick = () => { Editor.elegido = -1; verPagina(i); }; return b; }));
}

/** Un solo dibujante para todo: cada lienzo con WebGL propio agotaría la gráfica. */
function fondoVivo() { return Tablero.vivo ||= new FondoVivo(800, 480); }
function pintarFondo(lienzo, segundos, cual = Tablero.elegido.fondo) {
  const F = FONDOS_LUZ[cual]; if (F) unFondo(fondoVivo(), lienzo, cual, segundos / duraFondo(F) % 1);
}
/** Lo que tarda en dar la vuelta, a la velocidad elegida. */
const duraFondo = F => F[1] * 100 / Tablero.elegido.fondo_vel;
function unFondo(f, lienzo, cual, u) {
  const e = Tablero.elegido, g = lienzo.getContext("2d"), a = e.fondo_a || e.color, b = e.fondo_b || e.color2, W = lienzo.width, H = lienzo.height;
  if (cual !== "foto") { if (f.g) { f.dibujar(cual, u, a, b, e.fondo_brillo / 100, comoVan(e)); g.drawImage(f.lienzo, 0, 0, W, H); } return; }
  g.save(); g.filter = `brightness(${e.fondo_brillo}%)`; if (Tablero.fotos.espera) cubrir(g, Tablero.fotos.espera, W, H, 1.07 - .06 * Math.cos(2 * Math.PI * u)); else { const d = g.createLinearGradient(0, 0, W, H); d.addColorStop(0, a); d.addColorStop(1, b); g.fillStyle = d; g.fillRect(0, 0, W, H); } g.restore();
}
/** Cuántas estelas, su cola, su grosor y hacia dónde. */
const comoVan = e => [e.fondo_cuantas / 100, e.fondo_cola / 100, e.fondo_grosor / 100, {izquierda: -1, derecha: 1}[e.fondo_sentido] || 0];
const deEspera_ = () => ({...Tablero.elegido, foto: Tablero.foto, sello: Tablero.sello, logo: Tablero.logo});
/** La pantalla de espera entera, en el segundo que toque. */
function pintarEspera(lienzo, segundos) {
  const g = lienzo.getContext("2d"), o = deEspera_(), F = FONDOS_LUZ[o.fondo], u = F ? segundos / duraFondo(F) % 1 : 0; g.clearRect(0, 0, 800, 480); if (F) { pintarFondo(lienzo, segundos); Dorsales.velo(g, o.fondo); } Dorsales.encima(g, o, u);
}
async function cargarFoto() {
  const e = Tablero.elegido, traer = async n => { const r = await fetch("/api/tablerofoto" + (n ? `?n=foto_${n}.jpg` : ""), {headers: {"X-Token": TOKEN}}); return r.status === 200 ? createImageBitmap(await r.blob()) : null; }; fetch("/api/tablerofoto?n=logo.png", {headers: {"X-Token": TOKEN}}).then(async r => { if (r.status === 200) Tablero.logo = await createImageBitmap(await r.blob()); }).catch(() => {});
  Tablero.foto = await traer(""); Tablero.sello = Date.now(); for (const n of new Set([...(e.fondo === "foto" ? ["espera"] : []), ...Object.values(e.por_pagina).map(x => x.foto).filter(Boolean)])) Tablero.fotos[n] ||= await traer(n);
}
/** Abre el selector de archivos. para: «textura», «espera» o la página que la va a llevar. */
function pedirFoto(para) { Tablero.para = para; $("tableroFoto").click(); }
async function elegirFoto(archivo) {
  if (!archivo) return; try { if (Tablero.para === "logo") return await elegirLogo(archivo); const b = await createImageBitmap(archivo), k = Math.min(1, 1400 / Math.max(b.width, b.height)), l = document.createElement("canvas"); l.width = Math.round(b.width * k); l.height = Math.round(b.height * k); l.getContext("2d").drawImage(b, 0, 0, l.width, l.height); const para = Tablero.para, clave = para === "espera" ? "espera" : Math.random().toString(36).slice(2, 10).padEnd(8, "0"); await subirPieza(para === "textura" ? "textura.jpg" : `foto_${clave}.jpg`, await new Promise(r => l.toBlob(r, "image/jpeg", .88))); if (para === "textura") { Tablero.foto = b; Tablero.sello = Date.now(); Tablero.elegido["textura" + sufijo()] = "foto"; Tablero.pagina = 0; Tablero.firma = ""; } else { Tablero.fotos[clave] = b; if (para === "espera") { Tablero.elegido.fondo = "foto"; Tablero.pagina = 0; $("tableroFondos").dataset.firma = ""; Tablero.firma = ""; } else { Vestir.tipo = "foto"; return cambiarPagina(para, {fondo: "foto", foto: clave}); } } tocarPaginas(); }
  catch (e) { poner("tableroMensaje", "No puedo abrir esa imagen. Prueba con un JPG o un PNG."); $("tableroMensaje").className = "aviso"; }
}
/** El logo, en PNG: así no pierde lo transparente. */
async function elegirLogo(archivo) {
  const b = await createImageBitmap(archivo), k = Math.min(1, 520 / Math.max(b.width, b.height)), l = document.createElement("canvas"); l.width = Math.max(1, Math.round(b.width * k)); l.height = Math.max(1, Math.round(b.height * k)); const g = l.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(b, 0, 0, l.width, l.height);
  await subirPieza("logo.png", await new Promise(r => l.toBlob(r, "image/png"))); Tablero.logo = await createImageBitmap(l); Tablero.elegido.logo_espera = "suyo"; Tablero.pagina = 0; Tablero.firma = ""; tocarPaginas();
}
const subirPieza = async (n, cuerpo) => { const r = await (await fetch("/api/tableropieza?n=" + n, {method: "POST", headers: {"X-Token": TOKEN}, body: cuerpo})).json(); if (r.error) throw Error(r.error); };
/** Cada estilo y cada textura, dibujados con su número y sus colores. */
function pintarMuestras(t) {
  const e = Tablero.elegido, s = sufijo(), elegir = (k, v) => { e[k + s] = v; Tablero.pagina = 0; tocarPaginas(); }, base = {...Dorsales.parte(deEspera_(), Vestir.parte), tam: 100, separa: 0, inclina: 0, tex_tam: 100, grosor: 100, canto: 100}; base.dorsal = s ? (e.nombre || "ABC").slice(0, 5) : e.dorsal || "27";
  const caja = (id, k, lista, W, H, o) => cambio(id, [e[k + s], s, base.dorsal, base.letra_dorsal, base.color, base.color2, k === "estilo" ? [base.textura, base.material, base.color_lado] : 0, Tablero.sello, Tablero.cargadas === 2, IDIOMA], c => c.replaceChildren(...Object.entries(lista).map(([v, n]) => {
    const b = document.createElement("button"), l = document.createElement("canvas"), si = v === e[k + s]; l.width = W; l.height = H; b.className = si ? "activo" : ""; b.setAttribute("aria-pressed", si); b.append(l, el("span", n)); if (o(l, v) === false) return b; b.onclick = () => v === "foto" ? pedirFoto("textura") : elegir(k, v); return b; })));
  caja("tableroEstilos", "estilo", t.estilos, 220, 124, (l, v) => Dorsales.muestra(l, {...base, estilo: v}));
  caja("tableroTexturas", "textura", t.texturas, 150, 90, (l, v) => { Dorsales.TEXTURAS[v][1](l.getContext("2d"), 150, 90, base.color, base.color2, Tablero.foto); });
  // El 3D real tiene sus propios giros; los demás estilos, los suyos.
  const mov = "movimiento" + s, real = e["estilo" + s] === "real", suyos = real ? {...t.movimientos3d, quieto: t.movimientos.quieto} : t.movimientos; if (!(e[mov] in suyos)) e[mov] = s ? "quieto" : Object.keys(suyos)[0];
  elegirUno("tableroMovimientos", suyos, e[mov], v => elegir("movimiento", v));
}
/** Las miniaturas, con sus colores. Al pasar por encima, se mueve. */
function pintarMiniaturas(t) {
  const e = Tablero.elegido, elegir = k => { e.fondo = k; Tablero.pagina = 0; tocarPaginas(); };
  cambio("tableroFondos", [e.fondo, e.fondo_a || e.color, e.fondo_b || e.color2, comoVan(e), IDIOMA], c => c.replaceChildren(...t.de_luz.map(k => {
    const b = document.createElement("button"), l = document.createElement("canvas"), s = document.createElement("span"); l.width = 264; l.height = 158; s.textContent = T(t.fondos[k]); b.className = k === e.fondo ? "activo" : ""; b.setAttribute("aria-pressed", k === e.fondo); b.append(l, s); pintarFondo(l, FONDOS_LUZ[k][1] * .13, k); b.onclick = () => k === "foto" ? pedirFoto("espera") : elegir(k);
    let vivo = false, t0 = 0; const paso = ahora => { if (!vivo) return; pintarFondo(l, FONDOS_LUZ[k][1] * .13 + (ahora - t0) / 1000, k); requestAnimationFrame(paso); }; b.onpointerenter = () => { vivo = true; t0 = performance.now(); requestAnimationFrame(paso); }; b.onpointerleave = () => { vivo = false; }; return b;
  })));
  cambio("tableroLigeros", [e.fondo, IDIOMA], c => c.replaceChildren(el("span", "Más sencillos, para PC justos:", "nota"), ...Object.keys(t.fondos).filter(k => !t.de_luz.includes(k)).map(k => { const b = el("button", t.fondos[k], "boton" + (k === e.fondo ? " activo" : "")); b.onclick = () => elegir(k); return b; })));
}
/** La pantalla de espera hecha vídeo, y una foto suya, para que SimHub las tenga. Con un fondo ligero basta la imagen del dorsal. */
async function mandarFondo(avisar) {
  await cargarLetras(ultimo.tablero); const e = Tablero.elegido, F = FONDOS_LUZ[e.fondo], hoja = document.createElement("canvas"), g = hoja.getContext("2d"), o = deEspera_(), jpg = (l, tipo, q) => new Promise(r => l.toBlob(r, tipo, q)); hoja.width = 800; hoja.height = 480;
  if (!F) { Dorsales.encima(g, {...o, animado: false}, 0); return subirPieza("numero.png", await jpg(hoja, "image/png")); }
  const f = new FondoVivo(800, 480); if (!f.g) throw Error("Este PC no puede dibujar estos fondos. Elige uno de los sencillos.");
  const pintar = u => { unFondo(f, hoja, e.fondo, u); Dorsales.velo(g, o.fondo); Dorsales.encima(g, o, u); }; pintar(0); await subirPieza("fondo.jpg", await jpg(hoja, "image/jpeg", .9));
  if (e.animado) { const v = await Video.hacer(hoja, pintar, duraFondo(F), avisar); await subirPieza("fondo.webm", v.webm); if (v.mp4) await subirPieza("fondo.mp4", v.mp4); }
  f.g.getExtension("WEBGL_lose_context")?.loseContext();
}

function moverTablero() {
  if (pestana === "tablero" && !document.hidden) Tablero.moviles.forEach(e => e.mueve.forEach(([k, f]) => { const v = k === "fondo" ? 0 : f(); if (k === "Left") e.style.left = v + "px"; else if (k === "Opacity") e.style.opacity = v / 100; else if (k === "fondo") f(performance.now() / 1000); else if (k === "Rotation") e.style.transform = `rotate(${v}deg)`; }));
  requestAnimationFrame(moverTablero);
}

async function pedirTablero() {
  const e = {...Tablero.elegido}; for (const k of [...Dorsales.DE_PARTE.flatMap(k => [k, k + "_nombre"]), "fondo_vel", "fondo_brillo", "fondo_cuantas", "fondo_cola", "fondo_grosor", "fondo_sentido", "fondo_a", "fondo_b"]) delete e[k];   // se ven en directo, sin pedir nada
  const q = JSON.stringify(e); if (q === Tablero.firma) return; Tablero.firma = q;
  const r = await fetch("/api/tablero", {method: "POST", headers: {"X-Token": TOKEN}, body: q}); if (r.ok && Tablero.firma === q) { Tablero.panel = await r.json(); verPagina(Tablero.pagina); }
}

const DE_TABLERO = ["color", "color2", "nombre", "dorsal", "letra_dorsal", "letra_nombre", ...Dorsales.DE_PARTE.flatMap(k => [k, k + "_nombre"]), "franja", "sitio_nombre", "reloj_espera", "juego_espera", "logo_espera", "texto_espera", "texto2_espera", "fondo", "fondo_vel", "fondo_brillo", "fondo_cuantas", "fondo_cola", "fondo_grosor", "fondo_sentido", "fondo_a", "fondo_b", "por_pagina", "animado", "paginas", "propias", "tema", "color_texto", "cambio", "cambio_a", "cambio_color", "paradas_solas", "aspecto"];
function pintarTablero(t) { Tablero.datos = t;
  if (t.simbolos) simbolosNuevos(...t.simbolos);
  if (!Tablero.elegido) Tablero.elegido = Object.fromEntries(DE_TABLERO.map(k => [k, structuredClone((t.borrador || t)[k])]));
  const e = Tablero.elegido, distinto = DE_TABLERO.some(k => JSON.stringify(e[k]) !== JSON.stringify(t[k])), tocar = (k, v) => { e[k] = v; pintarTablero(ultimo.tablero); };
  cambio("tableroColores", [e.color, e.color2], c => c.replaceChildren(...PAREJAS.map(([a, b]) => { const x = document.createElement("button"), si = a === e.color && b === e.color2; x.className = "tinte" + (si ? " activo" : ""); x.style.background = `linear-gradient(115deg,${a} 50%,${b} 50%)`; x.setAttribute("aria-label", `${a} ${b}`); x.setAttribute("aria-pressed", si); x.onclick = () => { e.color2 = b; tocar("color", a); }; return x; })));
  for (const [id, k] of [["tableroColor", "color"], ["tableroColor2", "color2"], ["tableroNombre", "nombre"], ["tableroDorsal", "dorsal"]]) { const x = $(id); if (x !== document.activeElement) x.value = e[k]; x.oninput = () => { if (k === "nombre" || k === "dorsal") Tablero.pagina = 0; tocar(k, x.value); }; }
  const deEspera = (k, v) => { Tablero.pagina = 0; tocar(k, v); };
  for (const [id, k] of [["esperaTexto", "texto_espera"], ["esperaTexto2", "texto2_espera"]]) { const x = $(id); if (x !== document.activeElement) x.value = e[k]; x.oninput = () => { Tablero.pagina = 0; e[k] = x.value; tocarPaginas(); }; }
  for (const [id, k] of [["esperaReloj", "reloj_espera"], ["esperaJuego", "juego_espera"]]) { $(id).checked = e[k]; $(id).onchange = x => { Tablero.pagina = 0; e[k] = x.target.checked; tocarPaginas(); }; }
  elegirUno("esperaLogo", {...t.logos, ...(e.logo_espera === "suyo" ? {suyo: "Cambiar tu logo"} : {})}, e.logo_espera, k => { if (k === "suyo" && (!Tablero.logo || e.logo_espera === "suyo")) return pedirFoto("logo"); Tablero.pagina = 0; e.logo_espera = k; tocarPaginas(); });
  cambio("tableroDisenos", [IDIOMA], c => c.replaceChildren(...Object.values(ESPERAS).map(([n, d]) => { const b = el("button", n, "boton"); b.onclick = () => { Object.assign(Tablero.elegido, d); Tablero.pagina = 0; tocarPaginas(); }; return b; })));
  for (const [id, k, muestra] of [["letraDorsal", "letra_dorsal", e.dorsal || "27"], ["letraNombre", "letra_nombre", (e.nombre || "ABC").slice(0, 4).toUpperCase()]]) cambio(id, [e[k], muestra, IDIOMA], c => c.replaceChildren(...Object.entries(t.letras).map(([l, n]) => {
    const b = document.createElement("button"), s = document.createElement("span"); s.textContent = muestra; b.append(s); b.style.fontFamily = `letra_${l}`; b.title = T(n); b.setAttribute("aria-label", T(n)); b.className = l === e[k] ? "activo" : ""; b.setAttribute("aria-pressed", l === e[k]); b.onclick = () => deEspera(k, l); return b; })));
  pintarMiniaturas(t);
  if (Tablero.cargadas === 2) pintarMuestras(t);
  pintarParte(t); pintarFondoDePagina(t); Aspecto.pintar(t);
  $("tableroAnimado").disabled = e.fondo === "liso"; $("tableroAnimado").checked = e.animado; $("tableroAnimado").onchange = x => { Tablero.pagina = 0; tocar("animado", x.target.checked); };
  poner("tableroPoner", t.puesto ? distinto ? "Guardar los cambios" : "Volver a ponerlo" : "Ponerlo en SimHub"); $("tableroQuitar").hidden = !t.puesto; $("tableroPoner").classList.toggle("principal", !t.puesto || distinto);
  $("tableroMovil").hidden = !t.direccion; poner("tableroDireccion", t.direccion);
  pintarPaginas(t); pintarColoresYLuz(t); pintarEditor(t); cargarLetras(t); pedirTablero();
  // Con un fondo ligero el dashboard no cambia al tocar el dorsal, pero la imagen sí.
  const ligero = JSON.stringify(e); if (Tablero.pagina === 0 && !(e.fondo in FONDOS_LUZ) && Tablero.panel && Tablero.ligero !== ligero) verPagina(0); Tablero.ligero = ligero;
}

addEventListener("DOMContentLoaded", () => {
  const mandar = async (boton, datos, bien) => { boton.disabled = true; try { const r = await enviar("/api/revision", {que: "tablero", ...datos}), x = await r.json().catch(() => ({})); poner("tableroMensaje", x.error || (x.letras ? "Puesto. Lleva letras nuevas: cierra SimHub y vuelve a abrirlo para que las coja." : bien)); $("tableroMensaje").className = x.error ? "aviso" : "ok"; } finally { boton.disabled = false; } };
  $("tableroPoner").onclick = async e => {
    const b = e.target; b.disabled = true; $("tableroMensaje").className = "nota";
    try { if (Tablero.elegido.propias.some(p => p.piezas.some(z => z[0] === "nota_rally"))) await mandarSimbolos(); await mandarPaginas(); await mandarFondo(p => poner("tableroMensaje", `Dibujando el fondo: ${Math.round(p * 100)} %`)); } catch (x) { poner("tableroMensaje", x.message); $("tableroMensaje").className = "aviso"; b.disabled = false; return; }
    await mandar(b, Tablero.elegido, "Puesto. Si no lo ves en Dash Studio, cierra SimHub y vuelve a abrirlo.");
  };
  $("tableroQuitar").onclick = e => mandar(e.target, {quitar: true}, "Quitado de SimHub.");
  moverTablero(); $("tableroFoto").onchange = e => { elegirFoto(e.target.files[0]); e.target.value = ""; };
  new ResizeObserver(() => Tablero.panel && $("tableroVista").clientWidth && verPagina(Tablero.pagina)).observe($("tableroVista"));
});
