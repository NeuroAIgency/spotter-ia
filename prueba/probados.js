// Los reglajes medidos en cada circuito: el mejor arriba, qué llevaba cada uno y en qué se nota el último cambio.
const Probados = {clave: "", datos: null, abiertos: new Set()};
const probadosPedir = d => enviar("/api/revision", {que: "probados", ...d}).then(r => r.json()).catch(() => ({}));
const claveProbado = c => c ? c.join("|") : "";
function pintarProbados(p) {
  const s = $("probadosCual"), sitios = p.sitios, firma = JSON.stringify([sitios.map(x => [x.juego, x.coche, x.circuito, x.probados]), IDIOMA]); s.hidden = !sitios.length;
  if (s.dataset.firma !== firma) { s.dataset.firma = firma; s.replaceChildren(...sitios.map(x => { const o = document.createElement("option"); o.value = claveProbado([x.juego, x.coche, x.circuito]); o.textContent = `${x.circuito} · ${x.coche}`; return o; })); }
  // Al llegar a un circuito se enseña el suyo; si se está mirando otro, no se le quita.
  const aqui = claveProbado(p.aqui); if (aqui && aqui !== Probados.aqui) { Probados.aqui = aqui; Probados.clave = aqui; } if (!Probados.clave && sitios.length) Probados.clave = claveProbado([sitios[0].juego, sitios[0].coche, sitios[0].circuito]);
  if (document.activeElement !== s) s.value = Probados.clave; s.onchange = () => { Probados.clave = s.value; s.blur(); traerProbados(); };
  if (Probados.clave && Probados.clave === claveProbado(p.clave)) dibujarProbados(p); else if (Probados.clave && Probados.traido !== Probados.clave) traerProbados(); else if (!Probados.clave) dibujarProbados(p);
}
async function traerProbados() { const c = Probados.clave; Probados.traido = c; const r = await probadosPedir({de: c.split("|")}); if (Probados.clave === c && r.lista) dibujarProbados(r); }
function dibujarProbados(p) {
  const conComa = x => Math.abs(x).toFixed(2).replace(".", IDIOMA === "en" ? "." : ","), u = p.ultima;
  $("probadosUltima").hidden = !u; if (u) cambio("probadosUltima", [u, IDIOMA], e => {
    const dato = (t, v, c) => { const d = el("div", null, "esqDato"); d.append(el("small", t), el("b", v, c)); return d; }, color = v => v <= -.05 ? "ok" : v >= .05 ? "alerta" : "", cifra = v => `${v < 0 ? "−" : "+"}${conComa(v)} s`, zonas = el("div", null, "contra");
    zonas.append(dato("Por vuelta", cifra(u.dif), u.como === "igual" ? "" : color(u.dif)), ...[["lentas", "Curvas lentas"], ["medias", "Curvas medias"], ["rápidas", "Curvas rápidas"], ["rectas", "Rectas"]].filter(([k]) => k in u.donde).map(([k, t]) => dato(t, cifra(u.donde[k]), color(u.donde[k]))));
    e.replaceChildren(el("h3", `Reglaje ${u.nuevo} contra el ${u.antes}`), el("p", u.frase, u.como === "mejor" ? "ok" : u.como === "peor" ? "alerta" : ""), zonas, ...(u.siguiente ? [el("p", u.siguiente)] : []), el("p", `Ritmo de ${u.vueltas[1]} vueltas contra ${u.vueltas[0]}.` + (u.gasolina ? " Descontada la gasolina, a unas tres décimas cada diez litros." : ""), "nota"));
  });
  cambio("probadosLista", [p.lista, p.conectado, IDIOMA], e => e.replaceChildren(...(p.lista.length ? p.lista.map((x, i) => {
    const f = el("div", null, "probado" + (i === 0 && x.vale ? " gana" : "")), n = document.createElement("b"), que = el("div"), cuanto = el("div", null, "cuanto"), fila = el("div", null, "fila"); n.textContent = x.numero; fila.style.margin = 0;
    const titulo = el("div"); titulo.append(el("b", i === 0 && x.vale ? "El mejor aquí" : x.vale ? `Reglaje ${x.numero}` : "Faltan vueltas para juzgarlo")); if (x.puesto) titulo.append(" ", el("small", "Lo llevas puesto", "etiqueta"));
    que.append(titulo, el("div", [fecha(x.hora), T(`${x.vueltas} vueltas`), x.pista && T(`asfalto a ${x.pista} °`).replace(" °", " °"), x.de && T("Del ingeniero")].filter(Boolean).join(" · "), "nota")); if (x.texto) que.append(el("div", x.texto, "nota"));
    cuanto.append(el("b", x.ritmo), el("small", i && x.vale ? `+${conComa(x.mas)} s` : `mejor vuelta ${x.mejor_vuelta}`, i && x.vale ? "alerta" : "nota"));
    if (x.se_puede && !x.puesto) { const b = el("button", "Ponérmelo", "boton" + (i ? "" : " principal")); b.disabled = !p.conectado; b.title = p.conectado ? "" : T("Entra en Assetto Corsa con este coche."); b.onclick = async () => { const r = await probadosPedir({poner: x.id}), m = $("probadosMensaje"); m.textContent = T(r.error || r.dicho || ""); m.className = r.error ? "aviso" : "ok"; }; fila.append(b); }
    const q = el("button", "×", "boton fantasma"); q.setAttribute("aria-label", T(`Borrar el reglaje ${x.numero}`)); q.onclick = async () => { if (q.dataset.seguro) { await probadosPedir({borrar: x.id}); Probados.traido = ""; traerProbados(); } else { q.dataset.seguro = 1; q.textContent = T("¿Borrar?"); setTimeout(() => { delete q.dataset.seguro; q.textContent = "×"; }, 3000); } }; fila.append(q); f.append(n, que, cuanto, fila);
    if (x.ficha.length) { const d = document.createElement("details"), v = el("div", null, "fichaProbado"); d.append(el("summary", "Ver todos sus valores")); d.open = Probados.abiertos.has(x.id); d.ontoggle = () => Probados.abiertos[d.open ? "add" : "delete"](x.id); v.append(...x.ficha.map(([, a, b]) => parDe(a[0].toUpperCase() + a.slice(1), b))); d.append(v); f.append(d); } return f;
  }) : [el("p", "Todavía no he medido ninguno. Da tres vueltas limpias con un reglaje, cámbialo y da otras tres: te diré cuál va mejor y me lo guardo para este coche en este circuito.", "nota")])));
  poner("probadosNota", p.faltan && p.lista.length ? `Con el que llevas faltan ${p.faltan} vueltas limpias para compararlo con el de antes.` : p.lista.length ? "El ritmo es la media de tus vueltas limpias con cada uno, no una vuelta suelta." : " ");
}
