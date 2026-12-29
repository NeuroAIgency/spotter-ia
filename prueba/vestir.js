// Pestaña Dashboard: los ajustes finos del dorsal y del nombre, y lo que cada página tiene distinto de las demás.
const Vestir = {parte: "dorsal", tipo: ""};
const sufijo = () => Vestir.parte === "nombre" ? "_nombre" : "";

/** Una fila de botones para elegir uno. */
function elegirUno(id, lista, actual, al) {
  cambio(id, [actual, Object.keys(lista), IDIOMA], c => c.replaceChildren(...Object.entries(lista).map(([k, n]) => { const b = el("button", n, "boton" + (k === actual ? " activo" : "")); b.setAttribute("aria-pressed", k === actual); b.onclick = () => al(k); return b; })));
}
/** Deslizadores: se crean una vez y luego solo cambian de valor, para no soltarse de la mano. lista: [clave, nombre, mínimo, máximo, valor, unidad]. */
function deslizadores(id, lista, al) {
  cambio(id, [lista.map(x => x.slice(0, 4)), IDIOMA], c => c.replaceChildren(...lista.map(([k, n, minimo, maximo]) => { const l = el("label", null, "campo"), d = el("span", null, "deslizar"), i = document.createElement("input"), b = document.createElement("b"); i.type = "range"; i.min = minimo; i.max = maximo; i.dataset.k = k; d.append(i, b); l.append(el("span", n), d); return l; })));
  for (const [k, , , , valor, unidad = " %"] of lista) { const i = $(id).querySelector(`[data-k="${k}"]`); if (i !== document.activeElement || +i.value !== valor) i.value = valor; i.oninput = () => al(k, +i.value); i.nextSibling.textContent = valor + unidad; }
}
/** Colores que, si no se tocan, son los generales. lista: [clave, nombre, el suyo, el general]. */
function tintas(id, lista, al) {
  cambio(id, [lista.map(x => x.slice(0, 2)), IDIOMA], c => c.replaceChildren(...lista.map(([k, n]) => { const l = el("div", null, "tintaLibre"), i = document.createElement("input"), q = document.createElement("button"); i.type = "color"; i.dataset.k = k; i.setAttribute("aria-label", T(n)); q.className = "boton fantasma"; q.textContent = "×"; q.title = T("Volver al general"); q.setAttribute("aria-label", `${T(n)}: ${T("Volver al general")}`); l.append(el("span", n), i, q); return l; })));
  for (const [k, , suyo, general] of lista) { const i = $(id).querySelector(`[data-k="${k}"]`); if (i !== document.activeElement) i.value = suyo || general; i.classList.toggle("general", !suyo); i.oninput = () => al(k, i.value); i.nextSibling.style.visibility = suyo ? "" : "hidden"; i.nextSibling.onclick = () => { i.blur(); al(k, ""); i.value = general; }; }
}

/** Todo lo que se puede tocar del dorsal o del nombre, además del estilo, la textura y el movimiento. */
function pintarParte(t) {
  const e = Tablero.elegido, s = sufijo(), nombre = !!s, v = k => e[k + s], al = (k, x) => { e[k + s] = x; Tablero.pagina = 0; tocarPaginas(); }, suelto = (k, x) => { e[k] = x; Tablero.pagina = 0; tocarPaginas(); };
  elegirUno("tableroParte", {dorsal: "Dorsal", nombre: "Nombre"}, Vestir.parte, k => { Vestir.parte = k; if (Tablero.pagina) { Tablero.pagina = 0; verPagina(0); } pintarTablero(ultimo.tablero); });
  deslizadores("parteMedidas", [["tam", "Tamaño", 50, nombre ? 200 : 130, v("tam")], ["separa", "Separación", -5, 40, v("separa"), ""], ["inclina", "Inclinación", -30, 30, v("inclina"), "°"], ["tex_tam", "Escala de la textura", 40, 300, v("tex_tam")]], al);
  tintas("parteColores", [["color_a", "Color 1", v("color_a"), e.color], ["color_b", "Color 2", v("color_b"), e.color2]], al);
  $("parte3d").hidden = v("estilo") !== "real"; $("parteNombre").hidden = !nombre;
  if (v("estilo") === "real") { elegirUno("parteMaterial", t.materiales, v("material"), k => al("material", k)); deslizadores("parteVolumen", [["grosor", "Grosor", 20, 300, v("grosor")], ["canto", "Canto redondo", 0, 250, v("canto")]], al); tintas("parteLado", [["color_lado", "Color de los lados", v("color_lado"), v("color_a") || e.color]], al); }
  if (nombre) { elegirUno("parteFranja", t.franjas, e.franja, k => suelto("franja", k)); elegirUno("parteSitio", t.sitios, e.sitio_nombre, k => suelto("sitio_nombre", k)); }
  const luz = e.fondo in FONDOS_LUZ; $("esperaFondo").hidden = !luz; if (luz) { deslizadores("esperaFondoMedidas", [["fondo_vel", "Velocidad", 50, 200, e.fondo_vel], ["fondo_brillo", "Brillo", 30, 160, e.fondo_brillo], ...(e.fondo === "estelas" ? [["fondo_cuantas", "Cuántas", 25, 200, e.fondo_cuantas], ["fondo_cola", "Largo de la cola", 40, 200, e.fondo_cola], ["fondo_grosor", "Grosor", 50, 300, e.fondo_grosor]] : [])], suelto); $("esperaFondoSentido").hidden = e.fondo !== "estelas"; elegirUno("esperaFondoSentido", t.sentidos, e.fondo_sentido, k => suelto("fondo_sentido", k)); tintas("esperaFondoColores", e.fondo === "foto" ? [] : [["fondo_a", "Color 1", e.fondo_a, e.color], ["fondo_b", "Color 2", e.fondo_b, e.color2]], suelto); }
}

// --- cada página, a su manera -------------------------------------------------------------------------
const deLaPagina = cual => ({...Tablero.datos.de_pagina, ...Tablero.elegido.por_pagina[cual]});
function cambiarPagina(cual, cosas) {
  const e = Tablero.elegido, serie = Tablero.datos.de_pagina, x = {...deLaPagina(cual), ...cosas}; if (JSON.stringify(x) === JSON.stringify(serie)) delete e.por_pagina[cual]; else e.por_pagina[cual] = x; tocarPaginas();
}
/** Una foto que llena el lienzo sin deformarse. */
function cubrir(g, f, w, h, k = 1) { const z = Math.max(w / f.width, h / f.height) * k; g.drawImage(f, (w - f.width * z) / 2, (h - f.height * z) / 2, f.width * z, f.height * z); }
/** El fondo de una página: quieto, para no quitarle nada al juego. Se guarda el último de cada una, que dibujarlo cuesta. */
function hojaDeFondo(cual, W = 800, H = 480, x = deLaPagina(cual), sinVelo = false) {
  const e = Tablero.elegido, a = x.color || e.color, b = x.color2 || e.color2, tema = "#" + Tablero.datos.temas[x.tema || e.tema][1], foto = Tablero.fotos[x.foto], firma = JSON.stringify([x.fondo, x.foto, !!foto, a, b, tema, x.oscuro, W]), ya = Vestir[cual + W]; if (ya?.firma === firma && !sinVelo) return ya.l;
  const l = document.createElement("canvas"), g = l.getContext("2d"); l.width = W; l.height = H; g.fillStyle = tema; g.fillRect(0, 0, W, H);
  if (x.fondo === "foto") { if (foto) cubrir(g, foto, W, H); } else if (x.fondo.startsWith("t_")) Dorsales.pintarTextura(g, x.fondo.slice(2), W, H, a, b, null, W / 520); else if (x.fondo) { const f = fondoVivo(); if (f.g) { f.dibujar(x.fondo, .13, a, b); g.drawImage(f.lienzo, 0, 0, W, H); } }
  if (sinVelo) return l; g.globalAlpha = x.oscuro / 100; g.fillStyle = tema; g.fillRect(0, 0, W, H); g.globalAlpha = 1; Vestir[cual + W] = {firma, l}; return l;
}
/** Las imágenes de las páginas que llevan, para SimHub. */
async function mandarPaginas() {
  await cargarLetras(ultimo.tablero); for (const cual of Tablero.elegido.paginas) if (deLaPagina(cual).fondo) await subirPieza(`pag_${cual}.jpg`, await new Promise(r => hojaDeFondo(cual).toBlob(r, "image/jpeg", .9)));
}
function pintarFondoDePagina(t) {
  const e = Tablero.elegido, cual = Tablero.pagina > 0 ? e.paginas[Tablero.pagina - 1] : ""; $("paginaFondo").hidden = !cual; if (!cual) return;
  const x = deLaPagina(cual), nombre = t.todas[cual] ? T(t.todas[cual]) : e.propias.find(p => p.id === cual)?.nombre || "", pon = c => cambiarPagina(cual, c), de = f => !f ? "" : f === "foto" ? "foto" : f.startsWith("t_") ? "texturas" : "luces"; $("paginaFondoTitulo").textContent = `${T("Fondo y colores de esta página")}: ${nombre}`;
  if (Vestir.cual !== cual) { Vestir.cual = cual; Vestir.tipo = de(x.fondo); }
  elegirUno("paginaFondoTipo", {"": "Sin imagen", luces: "Luces", texturas: "Texturas", foto: "Tu imagen"}, Vestir.tipo, k => { if (k === "foto") return pedirFoto(cual); Vestir.tipo = k; if (!k) pon({fondo: "", foto: ""}); else pintarFondoDePagina(ultimo.tablero); });
  const lista = Vestir.tipo === "luces" ? t.de_luz.filter(k => k !== "foto").map(k => [k, t.fondos[k]]) : Vestir.tipo === "texturas" ? Object.entries(t.texturas).filter(([k]) => k !== "foto").map(([k, n]) => ["t_" + k, n]) : [];
  cambio("paginaFondoMuestras", [Vestir.tipo, x.fondo, x.color || e.color, x.color2 || e.color2, cual, IDIOMA], c => c.replaceChildren(...lista.map(([k, n]) => { const b = document.createElement("button"); b.className = k === x.fondo ? "activo" : ""; b.setAttribute("aria-pressed", k === x.fondo); b.append(hojaDeFondo(cual, 150, 90, {...x, fondo: k}, true), el("span", n)); b.onclick = () => pon({fondo: k, foto: ""}); return b; })));
  $("paginaFondoMedidas").hidden = !x.fondo; deslizadores("paginaFondoMedidas", [["oscuro", "Oscurecer la imagen", 0, 90, x.oscuro], ["cajas", "Cuánto tapan las cajas", 30, 100, x.cajas]], (k, v) => pon({[k]: v}));
  muestrasDeTema("paginaTemas", x.tema, {"": ["Como las demás", ...t.temas[e.tema].slice(1)], ...t.temas}, k => pon({tema: k}));
  tintas("paginaColores", [["color", "Principal", x.color, e.color], ["color2", "Segundo", x.color2, e.color2], ["color_texto", "Números", x.color_texto, e.color_texto]], (k, v) => pon({[k]: v}));
  $("paginaComoTodas").disabled = !e.por_pagina[cual]; $("paginaComoTodas").onclick = () => { delete e.por_pagina[cual]; Vestir.tipo = ""; tocarPaginas(); };
  $("paginaATodas").onclick = () => { for (const p of e.paginas) if (e.por_pagina[cual]) e.por_pagina[p] = {...x}; else delete e.por_pagina[p]; tocarPaginas(); avisoEditor("Hecho: todas las páginas llevan este fondo y estos colores."); };
}
/** Al bajar, la vista previa va contigo en pequeño: debajo de lo que haya en la columna de al lado, sin taparlo. */
function seguirVista() {
  const v = $("tableroVista"), h = $("tableroHueco").getBoundingClientRect(), m = document.querySelector("main").getBoundingClientRect(), lado = $("tableroMovil").closest(".caja").getBoundingClientRect(), fin = $("tableroMovil").parentElement.lastElementChild.getBoundingClientRect(), junto = lado.left > h.right, alto = Math.min(400, innerWidth * .46) * .6, arriba = Math.max(m.top + 10, fin.bottom + 16);
  const si = junto && h.width > 0 && h.bottom < m.top + 40 && arriba + alto < m.bottom; v.classList.toggle("sigue", si); v.style.top = si ? arriba + "px" : ""; v.style.right = si ? innerWidth - lado.right + Math.max(8, (lado.width - alto / .6) / 2) + "px" : "";
}
addEventListener("DOMContentLoaded", () => { document.querySelector("main").addEventListener("scroll", seguirVista, {passive: true}); addEventListener("resize", seguirVista); document.querySelector("nav").addEventListener("click", () => setTimeout(seguirVista, 60)); });
function muestrasDeTema(id, actual, temas, al) {
  cambio(id, [actual, temas, IDIOMA], c => c.replaceChildren(...Object.entries(temas).map(([k, [n, fondo, caja, carril]]) => { const b = document.createElement("button"), i = document.createElement("i"); i.style.background = `linear-gradient(115deg,#${fondo} 40%,#${caja} 40% 70%,#${carril} 70%)`; b.className = k === actual ? "activo" : ""; b.setAttribute("aria-pressed", k === actual); b.append(i, el("span", n)); b.onclick = () => al(k); return b; })));
}
