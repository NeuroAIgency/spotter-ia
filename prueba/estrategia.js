// El esquema de paradas: cada forma de acabar la carrera, dibujada con sus tandas y lo que se tarda.
function pintarEsquema(e) {
  $("esquemaCaja").hidden = !e; if (!e) return;
  cambio("planes", e, caja => caja.replaceChildren(...e.planes.map(p => filaDePlan(p, e))));
  cambio("planesLeyenda", [e.medido, e.hechas.length], caja => {
    const muestra = (color, t) => { const s = el("span"), i = el("i"); i.style.background = color; s.append(i, T(t)); return s; };
    caja.replaceChildren(muestra("#28313c", "Ya corrido"), muestra("#256abf", "Con las gomas de ahora"), muestra("#8f5f00", "Con gomas nuevas"),
      el("span", e.medido ? "Tiempos calculados con tu ritmo, el desgaste de hoy y lo que cuesta parar aquí. El tráfico no se puede saber." : "Aún no sé cuánto te frenan las gomas gastadas: faltan vueltas seguidas para medirlo, y cambiar parecerá peor de lo que es."));
  });
}

function filaDePlan(p, e) {
  const fila = el("div", null, "plan" + (p.elegido ? " elegido" : "")), nombre = el("div"), barra = el("div", null, "planBarra"), fin = el("div", null, "planFin"), x = v => 100 * v / e.total;
  nombre.append(el("b", p.nombre), el("small", [p.ingeniero && "Lo que propone el ingeniero", p.rapido && "El más rápido sobre el papel"].filter(Boolean).map(T).join(" · ") || " "));
  const trozo = (a, b, clase, texto, titulo) => { const d = el("div", texto, clase); d.style.left = x(a) + "%"; d.style.width = `calc(${x(b - a)}% - 2px)`; if (titulo) d.title = T(titulo); barra.append(d); };
  trozo(0, e.posicion, "hecho", "");
  p.tramos.forEach(t => { const n = Math.round(t.hasta - t.desde), ancho = (t.hasta - t.desde) / e.total;
    trozo(t.desde, t.hasta, t.nuevas ? "nuevas" : "igual", ancho > .16 ? `${n} vueltas` : ancho > .05 ? n : "", t.goma === null ? `${n} vueltas` : `${n} vueltas, y las gomas acaban al ${t.goma} %`); });
  const ahora = document.createElement("i"); ahora.style.left = x(e.posicion) + "%"; ahora.title = T("Estás aquí"); barra.append(ahora);
  p.paradas.forEach(s => { const m = el("span", `V${s.vuelta}` + (s.litros ? ` · ${s.litros} L` : "")); m.style.left = Math.min(90, Math.max(6, x(s.vuelta))) + "%"; m.title = T(s.gomas ? "Con cambio de gomas" : "Sin cambio de gomas"); barra.append(m); });
  const dif = el("div"); dif.append(el("b", p.mas ? `+${p.mas.toFixed(1).replace(".", ",")} s` : "0 s"), el("small", p.sale ? `Saldrías P${p.sale}` : " ")); if (p.sale) dif.title = T("Con los huecos que hay ahora mismo"); fin.append(dif);
  if (!p.elegido) { const b = el("button", "Hacer este", "boton"); b.onclick = () => enviar("/api/ajuste", {plan: p.ingeniero ? [] : p.paradas.map(s => ({vuelta: s.vuelta, gomas: s.gomas}))}); fin.append(b); }
  fila.append(nombre, barra, fin); return fila;
}
