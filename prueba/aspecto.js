// Pestaña Dashboard: cómo son las cajas. Se cambia para todas las páginas, para una o para un solo widget, y cada uno hereda del de encima.
const Aspecto = (() => {
  const ORDEN = ["forma", "letra", "esquinas", "grosor", "tam", "numero", "titulo", "borde", "caja", "acento"], DE_DONDE = {todas: "Todas las páginas", pagina: "Solo esta página", widget: "Solo un widget"}; let donde = "todas";
  const ordenado = x => Object.fromEntries(ORDEN.filter(k => x[k] !== undefined && x[k] !== "").map(k => [k, x[k]]));
  const cualPagina = () => Tablero.pagina > 0 ? Tablero.elegido.paginas[Tablero.pagina - 1] : "";
  const elWidget = () => paginaPropia()?.piezas[Editor.elegido];
  /** Lo que lleva puesto ese sitio, sin lo heredado. */
  const propio = (en = donde) => en === "todas" ? Tablero.elegido.aspecto : en === "pagina" ? cualPagina() ? deLaPagina(cualPagina()).estilo : {} : elWidget()?.[5] || {};
  const heredado = () => ({...(donde !== "todas" ? propio("todas") : {}), ...(donde === "widget" ? propio("pagina") : {})});
  function vestirWidget(z, x) { const n = ordenado(x); z.length = 5; if (Object.keys(n).length) z.push(n); }
  function guardar(x) {
    x = ordenado(x); if (donde === "todas") { Tablero.elegido.aspecto = x; if (!Tablero.pagina) Tablero.pagina = 1; tocarPaginas(); } else if (donde === "pagina") cambiarPagina(cualPagina(), {estilo: x}); else { const z = elWidget(); if (z) { vestirWidget(z, x); tocarPaginas(); } }
  }
  const pon = (k, v) => guardar({...propio(), [k]: v});
  /** Una caja de muestra, con el mismo aspecto que tendrá. */
  function muestra(x, ancho = 84) {
    const e = Tablero.elegido, tema = Tablero.datos.temas[(cualPagina() && deLaPagina(cualPagina()).tema) || e.tema], forma = x.forma || "llena", claro = x.numero || e.color_texto, borde = x.borde || claro, conBorde = forma === "marco" || forma === "cristal", fondo = x.caja || "#" + (forma === "marco" ? tema[1] : tema[2]);
    const f = el("i", null, "muestraCaja"), c = document.createElement("b"), n = document.createElement("span"); f.style.background = "#" + tema[1]; n.textContent = "187"; n.style.color = claro; n.style.fontSize = 22 * (x.tam || 100) / 100 + "px"; if (x.letra && x.letra !== "normal") { n.style.fontFamily = `letra_${x.letra}`; n.style.fontWeight = 400; }
    c.style.cssText = `border-radius:${forma === "linea" ? 0 : Math.min(16, (x.esquinas ?? 8) * .8)}px;background:${forma === "linea" || forma === "suelta" ? "transparent" : fondo};` + (conBorde ? `border:${Math.min(5, x.grosor ?? 2)}px solid ${borde}` : forma === "linea" ? `border-bottom:${Math.min(5, x.grosor ?? 2)}px solid ${borde}` : "");
    c.append(n); if (conBorde) { const t = document.createElement("u"); t.style.cssText = `background:${fondo};color:${x.titulo || (x.borde ? borde : "#" + tema[4])}`; t.textContent = "KM/H"; c.append(t); } f.append(c); return f;
  }
  const botones = (id, firma, lista) => cambio(id, [firma, IDIOMA, Tablero.cargadas === 2], c => c.replaceChildren(...lista.map(([nombre, x, si, al]) => { const b = document.createElement("button"); b.className = si ? "activo" : ""; b.setAttribute("aria-pressed", !!si); b.append(muestra(x), el("span", nombre)); b.onclick = al; return b; })));
  function pintar(t) {
    const p = paginaPropia(), cual = cualPagina(), z = elWidget(); if (donde === "pagina" && !cual) donde = "todas";
    elegirUno("aspectoDonde", DE_DONDE, donde, k => { donde = k; if (k !== "todas" && !Tablero.pagina) { Tablero.pagina = 1; verPagina(1); } pintar(Tablero.datos); });
    const falta = donde === "widget" && !z; $("aspectoMandos").hidden = falta;
    poner("aspectoQue", donde === "todas" ? "Lo que cambies aquí lo llevan todas, menos las que tengan lo suyo." : donde === "pagina" ? `${T("Estás cambiando la página")}: ${t.todas[cual] ? T(t.todas[cual]) : p?.nombre || ""}` : z ? `${T("Estás cambiando el widget")}: ${T(t.catalogo.widgets[z[0]].nombre)}` : p ? "Toca un widget en la vista previa." : "Los widgets se cambian uno a uno en tus páginas. Pulsa «Cambiar esta a mi gusto» y toca el que quieras."); if (falta) return;
    const suyo = propio(), todo = {...heredado(), ...suyo}, F = t.medidas_de_caja, C = t.colores_de_caja, tema = t.temas[(cual && deLaPagina(cual).tema) || Tablero.elegido.tema], texto = (cual && deLaPagina(cual).color_texto) || Tablero.elegido.color_texto, firma = [donde, cual, Editor.elegido, todo, tema, texto];
    const igual = x => JSON.stringify(ordenado(x)) === JSON.stringify(ordenado(suyo));
    botones("aspectoHechos", firma, Object.values(t.catalogo.aspectos).map(a => [a.nombre, a.estilo, igual(a.estilo), () => guardar(a.estilo)]));
    botones("aspectoFormas", firma, Object.entries(t.formas).map(([k, n]) => [n, {...todo, forma: k}, (todo.forma || "llena") === k, () => pon("forma", k)]));
    const v = k => todo[k] ?? F[k][0], forma = todo.forma || "llena"; deslizadores("aspectoMedidas", [["tam", "Tamaño de los números", F.tam[1], F.tam[2], v("tam")], ...(forma === "linea" || forma === "suelta" ? [] : [["esquinas", "Esquinas redondas", F.esquinas[1], F.esquinas[2], v("esquinas"), ""]]), ...(forma === "llena" || forma === "suelta" ? [] : [["grosor", "Grosor de la raya", F.grosor[1], F.grosor[2], v("grosor"), ""]])], pon);
    cambio("aspectoLetras", [todo.letra, IDIOMA, Tablero.cargadas === 2], c => c.replaceChildren(...["normal", ...t.letras_de_datos].map(k => { const b = document.createElement("button"), s = document.createElement("span"), si = (todo.letra || "normal") === k, n = k === "normal" ? T("Normal") : T(t.letras[k]); s.textContent = "1:47"; b.append(s); if (k !== "normal") b.style.fontFamily = `letra_${k}`; b.title = n; b.setAttribute("aria-label", n); b.setAttribute("aria-pressed", si); b.className = si ? "activo" : ""; b.onclick = () => pon("letra", k); return b; })));
    const base = {numero: texto, titulo: "#" + tema[4], borde: todo.numero || texto, caja: "#" + (forma === "marco" ? tema[1] : tema[2]), acento: (cual && deLaPagina(cual).color) || Tablero.elegido.color}, arriba = heredado();
    tintas("aspectoColores", Object.entries(C).map(([k, n]) => [k, n, suyo[k] || "", arriba[k] || base[k]]), pon);
    $("aspectoQuitar").disabled = !Object.keys(suyo).length; $("aspectoQuitar").onclick = () => guardar({});
    $("aspectoIguales").hidden = donde === "todas"; poner("aspectoIguales", donde === "widget" ? "Poner así todos los de la página" : "Poner así todas las páginas");
    $("aspectoIguales").onclick = () => { const x = {...suyo}; if (donde === "widget") p.piezas.forEach(o => vestirWidget(o, x)); else for (const q of Tablero.elegido.paginas) { const y = {...deLaPagina(q), estilo: {...x}}; Tablero.elegido.por_pagina[q] = y; } tocarPaginas(); };
  }
  return {pintar, get donde() { return donde; }, set donde(x) { donde = x; }};
})();
