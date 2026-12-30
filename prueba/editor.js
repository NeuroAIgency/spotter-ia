// Pestaña Dashboard: páginas propias. Los widgets se colocan sobre la vista previa, en una rejilla de 12 por 6 casillas.
const Editor = {elegido: -1, grupo: "carrera", plantillas: false, borrador: 0};

const paginaPropia = () => { const e = Tablero.elegido, id = e && Tablero.pagina > 0 ? e.paginas[Tablero.pagina - 1] : ""; return e?.propias.find(p => p.id === id); };
const pisa = (a, b) => a[1] < b[1] + b[3] && b[1] < a[1] + a[3] && a[2] < b[2] + b[4] && b[2] < a[2] + a[4];
function cabeWidget(p, z, menos) {
  const c = ultimo.tablero.catalogo, m = c.widgets[z[0]].min; return z[3] >= m[0] && z[4] >= m[1] && z[1] >= 0 && z[2] >= 0 && z[1] + z[3] <= c.columnas && z[2] + z[4] <= c.filas && !p.piezas.some((o, i) => i !== menos && pisa(z, o));
}
/** Todo cambio pasa por aquí: se vuelve a dibujar y queda guardado como borrador, por si se cierra el programa. */
function tocarPaginas() {
  pintarTablero(ultimo.tablero); clearTimeout(Editor.borrador); Editor.borrador = setTimeout(() => enviar("/api/revision", {que: "tablero_borrador", ...Tablero.elegido}), 900);
}
const avisoEditor = x => { $("editorMensaje").textContent = T(x); };
const alaVista = () => $("tableroVista").scrollIntoView({block: "nearest", behavior: "smooth"});
const idNuevo = () => { let id; do id = "m" + Math.random().toString(36).slice(2, 8); while (Tablero.elegido.propias.some(p => p.id === id)); return id; };
/** suya: el fondo, los colores y las cajas con los que nace. */
function crearPagina(nombre, piezas, tras, suya) {
  const e = Tablero.elegido; if (e.propias.length >= 8) { avisoEditor("Caben ocho páginas tuyas. Borra alguna para hacer otra."); return; }
  const id = idNuevo(), de = tras === undefined ? null : e.por_pagina[e.paginas[tras - 1]]; if (de) e.por_pagina[id] = {...de}; if (suya) e.por_pagina[id] = {...Tablero.datos.de_pagina, ...structuredClone(suya)}; e.propias.push({id, nombre: T(nombre).slice(0, 16), piezas: structuredClone(piezas)}); e.paginas.splice(tras ?? e.paginas.length, 0, id); Tablero.pagina = e.paginas.indexOf(id) + 1; Editor.elegido = -1; Editor.plantillas = false; avisoEditor(""); tocarPaginas();
}
function borrarPagina(id) {
  const e = Tablero.elegido; e.propias = e.propias.filter(p => p.id !== id); e.paginas = e.paginas.filter(p => p !== id); delete e.por_pagina[id]; if (!e.paginas.length) e.paginas = ["carrera"]; Tablero.pagina = Math.min(Tablero.pagina, e.paginas.length); Editor.elegido = -1; tocarPaginas();
}
/** El primer hueco donde quepa, y si no cabe a su tamaño, más pequeño. */
function ponerWidget(cual) {
  const p = paginaPropia(), c = ultimo.tablero.catalogo, w = c.widgets[cual]; if (p.piezas.length >= 24) return avisoEditor("En una página caben 24 widgets.");
  const medidas = []; for (let an = w.w; an >= w.min[0]; an--) for (let al = w.h; al >= w.min[1]; al--) medidas.push([an, al]); medidas.sort((a, b) => b[0] * b[1] - a[0] * a[1]);
  for (const [an, al] of medidas) for (let y = 0; y + al <= c.filas; y++) for (let x = 0; x + an <= c.columnas; x++) { const z = [cual, x, y, an, al]; if (cabeWidget(p, z, -1)) { p.piezas.push(z); Editor.elegido = p.piezas.length - 1; avisoEditor(""); return tocarPaginas(); } }
  avisoEditor("No queda sitio. Encoge o quita algún widget.");
}

const suyaDe = m => m.estilo ? {estilo: m.estilo, tema: m.tema, radio: m.radio} : undefined;
function pintarEditor(t) {
  const p = paginaPropia(), e = Tablero.elegido, fija = !p && Tablero.pagina > 0 ? e.paginas[Tablero.pagina - 1] : "", c = t.catalogo;
  $("editor").hidden = !p; $("editorCopiar").hidden = !fija; $("editorCopiar").onclick = () => crearPagina(t.todas[fija], c.plantillas[fija].piezas, Tablero.pagina);
  $("editorPlantillas").hidden = !Editor.plantillas; cambio("editorPlantillas", [IDIOMA], x => x.replaceChildren(el("span", "Empieza con:", "nota"), ...Object.entries(c.plantillas).filter(([k]) => !(k in t.todas)).map(([, m]) => { const b = el("button", m.nombre, "boton"); b.onclick = () => crearPagina(m.piezas.length ? m.nombre : "Mi página", m.piezas, undefined, suyaDe(m)); return b; })));
  $("editorVolante").onclick = () => { if (e.propias.length + c.volante.length > 8) return avisoEditor("Caben ocho páginas tuyas. Borra alguna para hacer otra."); const n = e.paginas.length; c.volante.forEach(k => { const m = c.plantillas[k]; crearPagina(m.nombre, m.piezas, undefined, suyaDe(m)); }); Tablero.pagina = n + 1; tocarPaginas(); alaVista(); avisoEditor("Añadidas: Volante, Relativo y Mapa de pista. Toca un widget para cambiarlo."); };
  if (!p) return pintarMarcos(null);
  const n = $("editorNombre"); if (n !== document.activeElement) n.value = p.nombre; n.oninput = () => { p.nombre = n.value; tocarPaginas(); }; $("editorBorrar").onclick = () => borrarPagina(p.id); $("editorDuplicar").onclick = () => crearPagina(p.nombre, p.piezas, Tablero.pagina);
  cambio("editorGrupos", [Editor.grupo, IDIOMA], x => x.replaceChildren(...Object.entries(c.grupos).map(([k, m]) => { const b = el("button", m, "boton" + (k === Editor.grupo ? " activo" : "")); b.setAttribute("aria-pressed", k === Editor.grupo); b.onclick = () => { Editor.grupo = k; pintarEditor(ultimo.tablero); }; return b; })));
  const r = $("editorRadio"); r.checked = deLaPagina(p.id).radio; r.onchange = () => cambiarPagina(p.id, {radio: r.checked});
  const puestos = p.piezas.map(z => z[0]); cambio("editorWidgets", [Editor.grupo, puestos, IDIOMA], x => x.replaceChildren(...Object.entries(c.widgets).filter(([, w]) => w.grupo === Editor.grupo).map(([k, w]) => { const b = el("button", w.nombre, puestos.includes(k) ? "puesto" : ""); b.title = T("Añadir a la página"); b.onclick = () => ponerWidget(k); return b; })));
  pintarMarcos(p);
}
/** Un marco por widget, encima de la vista previa: se arrastra para moverlo, y de la esquina para cambiar el tamaño. */
function pintarMarcos(p) {
  const v = $("tableroVista"); let capa = $("editorCapa"); if (!p) { capa?.remove(); return; }
  if (!capa) { capa = document.createElement("div"); capa.id = "editorCapa"; } if (capa.parentElement !== v || capa.nextSibling) v.append(capa); if (Editor.moviendo) return;
  const c = ultimo.tablero.catalogo, X = 776 + 8, Y = c.alto[deLaPagina(p.id).radio ? 0 : 1], sitio = (e, [, x, y, w, h]) => { e.style.left = (12 + x * X / c.columnas) / 8 + "%"; e.style.top = (24 + y * Y / c.filas) / 4.8 + "%"; e.style.width = (w * X / c.columnas - 8) / 8 + "%"; e.style.height = (h * Y / c.filas - 8) / 4.8 + "%"; };
  const con = document.activeElement?.dataset?.marco;
  capa.replaceChildren(...p.piezas.map((z, i) => {
    const m = document.createElement("div"), quitar = document.createElement("button"), asa = document.createElement("i"), nombre = T(c.widgets[z[0]].nombre); m.className = "marco" + (i === Editor.elegido ? " activo" : ""); m.tabIndex = 0; m.dataset.marco = i; m.setAttribute("role", "group"); m.setAttribute("aria-label", `${nombre}. ${T("Flechas para mover, mayúsculas y flechas para el tamaño, Supr para quitar")}`); m.title = nombre; sitio(m, z);
    quitar.textContent = "×"; quitar.setAttribute("aria-label", `${T("Quitar")}: ${nombre}`); quitar.onpointerdown = x => x.stopPropagation(); quitar.onclick = x => { x.stopPropagation(); p.piezas.splice(i, 1); Editor.elegido = -1; tocarPaginas(); }; m.append(quitar, asa);
    m.onpointerdown = x => {
      if (x.button) return; x.preventDefault(); m.focus({preventScroll: true}); Editor.elegido = i; Aspecto.donde = "widget"; Aspecto.pintar(ultimo.tablero); capa.querySelectorAll(".marco").forEach(o => o.classList.toggle("activo", o === m)); const estira = x.target === asa, r = v.getBoundingClientRect(), cx = r.width * X / 800 / c.columnas, cy = r.height * Y / 480 / c.filas, x0 = x.clientX, y0 = x.clientY; let nuevo = [...z]; Editor.moviendo = true; m.setPointerCapture(x.pointerId);
      m.onpointermove = y => { const dx = Math.round((y.clientX - x0) / cx), dy = Math.round((y.clientY - y0) / cy), k = c.widgets[z[0]].min, L = (a, b, q) => Math.max(a, Math.min(b, q)); nuevo = estira ? [z[0], z[1], z[2], L(k[0], c.columnas - z[1], z[3] + dx), L(k[1], c.filas - z[2], z[4] + dy), ...z.slice(5)] : [z[0], L(0, c.columnas - z[3], z[1] + dx), L(0, c.filas - z[4], z[2] + dy), z[3], z[4], ...z.slice(5)]; sitio(m, nuevo); m.classList.toggle("mal", !cabeWidget(p, nuevo, i)); };
      m.onpointerup = m.onpointercancel = () => { m.onpointermove = m.onpointerup = m.onpointercancel = null; Editor.moviendo = false; if (String(nuevo) !== String(z) && cabeWidget(p, nuevo, i)) { p.piezas[i] = nuevo; tocarPaginas(); } else { m.classList.remove("mal"); sitio(m, z); } };
    };
    m.onkeydown = x => { const d = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[x.key]; if (x.key === "Delete" || x.key === "Backspace") { x.preventDefault(); quitar.click(); return; } if (!d || x.target !== m) return; x.preventDefault(); const q = x.shiftKey ? [z[0], z[1], z[2], z[3] + d[0], z[4] + d[1], ...z.slice(5)] : [z[0], z[1] + d[0], z[2] + d[1], z[3], z[4], ...z.slice(5)]; if (cabeWidget(p, q, i)) { p.piezas[i] = q; Editor.elegido = i; tocarPaginas(); } };
    return m;
  })); if (con !== undefined) capa.querySelector(`[data-marco="${con}"]`)?.focus({preventScroll: true});
}

/** Las páginas que salen, en su orden. */
function pintarPaginas(t) {
  const e = Tablero.elegido, nombre = k => t.todas[k] ? T(t.todas[k]) : e.propias.find(p => p.id === k)?.nombre || "", todas = [...e.paginas, ...Object.keys(t.todas).filter(k => !e.paginas.includes(k)), ...e.propias.map(p => p.id).filter(k => !e.paginas.includes(k))];
  cambio("tableroCuales", [e.paginas, e.propias.map(p => [p.id, p.nombre]), IDIOMA], c => c.replaceChildren(...todas.map(k => {
    const f = el("div", null, "paginaFila"), l = el("label", null, "marca"), i = document.createElement("input"), s = document.createElement("span"), n = e.paginas.indexOf(k); i.type = "checkbox"; i.checked = n >= 0; i.disabled = i.checked && e.paginas.length === 1; s.textContent = nombre(k); l.append(i, s); f.append(l);
    i.onchange = () => { e.paginas = i.checked ? [...e.paginas, k] : e.paginas.filter(x => x !== k); Tablero.pagina = Math.min(Tablero.pagina, e.paginas.length); tocarPaginas(); };
    if (n >= 0) for (const [d, que, signo] of [[-1, "Antes", "↑"], [1, "Después", "↓"]]) { const b = document.createElement("button"); b.className = "boton fantasma"; b.textContent = signo; b.setAttribute("aria-label", `${nombre(k)}: ${T(que)}`); b.disabled = !e.paginas[n + d]; b.onclick = () => { const a = [...e.paginas]; [a[n], a[n + d]] = [a[n + d], a[n]]; e.paginas = a; tocarPaginas(); }; f.append(b); }
    return f; })));
}

/** Colores de fondo, color de los números y la luz de cambio de marcha. */
function pintarColoresYLuz(t) {
  const e = Tablero.elegido, juego = (k, v) => { e[k] = v; if (!Tablero.pagina) Tablero.pagina = 1; tocarPaginas(); };
  muestrasDeTema("tableroTemas", e.tema, t.temas, k => juego("tema", k));
  for (const [id, k] of [["tableroTexto", "color_texto"], ["tableroCambioColor", "cambio_color"]]) { const x = $(id); if (x !== document.activeElement) x.value = e[k]; x.oninput = () => juego(k, x.value); }
  cambio("tableroCambio", [e.cambio, IDIOMA], c => c.replaceChildren(...Object.entries(t.cambios).map(([k, n]) => { const b = el("button", n, "boton" + (k === e.cambio ? " activo" : "")); b.setAttribute("aria-pressed", k === e.cambio); b.onclick = () => { juego("cambio", k); setTimeout(probarCambio, 350); }; return b; })));
  const sola = $("tableroCambioSolo"), a = $("tableroCambioA"); $("tableroCambioMas").hidden = e.cambio === "no"; sola.checked = !e.cambio_a; sola.onchange = () => juego("cambio_a", sola.checked ? 0 : +a.value); a.disabled = !e.cambio_a; if (a !== document.activeElement) a.value = e.cambio_a || 94; a.oninput = () => juego("cambio_a", +a.value); $("tableroCambioValor").textContent = e.cambio_a ? `${e.cambio_a} %` : "";
  $("tableroParadas").checked = e.paradas_solas; $("tableroParadas").onchange = x => juego("paradas_solas", x.target.checked); $("tableroVerParadas").hidden = !e.paradas_solas; $("tableroVerParadas").onclick = verParadas; $("tableroProbarCambio").onclick = probarCambio;
}
const hojaDePagina = () => $("tableroVista").firstElementChild;
/** Un segundo y medio de parpadeo sobre la vista previa, igual que en pista. */
function probarCambio() {
  const e = Tablero.elegido, h = hojaDePagina(); if (!h || e.cambio === "no") return; alaVista(); if (!Tablero.pagina) { Tablero.pagina = 1; verPagina(1); } h.parentElement.querySelector(".destello")?.remove();
  const d = document.createElement("div"); d.className = "destello luz-" + e.cambio; d.style.setProperty("--c", e.cambio_color); $("tableroVista").append(d); d.animate([{opacity: 1}, {opacity: 1, offset: .5}, {opacity: 0, offset: .5}, {opacity: 0}], {duration: 140, iterations: 11}).onfinish = () => d.remove();
}
/** El aviso de varias estrategias, tal como sale en pista. */
function verParadas() {
  alaVista();  if (!Tablero.pagina) { Tablero.pagina = 1; verPagina(1); } const p = Tablero.panel?.Screens[Tablero.pagina]?.Items.find(x => x.Childrens && x.Bindings?.Visible?.Formula.Expression.includes("EsquemaALaVista")), h = hojaDePagina(); if (!p || !h || h.querySelector(".aviso-paradas")) return;
  const x = piezaDeTablero({...p, Visible: true}); x.style.background = "#" + Tablero.panel.Screens[Tablero.pagina].BackgroundColor.slice(3); x.classList.add("aviso-paradas"); h.append(x); animar(x, [{opacity: 0, transform: "translateY(-12px)"}, {opacity: 1, transform: "none"}], 260); setTimeout(() => x.remove(), 6000);
}

addEventListener("DOMContentLoaded", () => { $("editorNueva").onclick = () => { Editor.plantillas = !Editor.plantillas; pintarEditor(ultimo.tablero); }; });
