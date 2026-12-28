// La evolución del reglaje: tu mejor vuelta con cada versión, qué cambió y cómo lo notaste.
let evolucionElegida = "", evoluciones = [];
const claveDe = x => [x.juego, x.coche, x.circuito].join("|");

function pintarReglajes(lista, aqui) {
  evoluciones = lista; $("cambioNuevo").disabled = $("cambioApuntar").disabled = !aqui; $("cambioNuevo").title = aqui ? "" : T("Sal a pista para apuntar un cambio.");
  const s = $("evolucionCual"), suya = aqui && lista.find(x => claveDe(x) === claveDe(aqui)), firma = lista.map(claveDe).join("\n"); s.hidden = !lista.length;
  if (s.dataset.firma !== firma) { s.dataset.firma = firma; s.replaceChildren(...lista.map(x => { const o = document.createElement("option"); o.value = claveDe(x); o.textContent = `${x.circuito} · ${x.coche}`; return o; })); }
  if (!lista.some(x => claveDe(x) === evolucionElegida)) evolucionElegida = lista.length ? claveDe(suya || lista[0]) : "";
  if (document.activeElement !== s) s.value = evolucionElegida;
  const x = lista.find(y => claveDe(y) === evolucionElegida); if ($("evolucionReglaje").contains(document.activeElement)) return;  // está escribiendo
  cambio("evolucionReglaje", x || null, e => {
    if (!x) return e.replaceChildren(el("p", "Cada reglaje que ponga la IA, o que apuntes tú, será una versión. Aquí verás tu mejor vuelta con cada una y si vas a mejor.", "nota"));
    const datos = el("div", null, "fichaDatos"), dato = (t, v, c) => { const d = el("div", null, "esqDato"); d.append(el("small", t), el("b", v, c)); datos.append(d); }, medidas = x.versiones.filter(v => v.tiempo), mejor = medidas.reduce((a, b) => !a || b.tiempo < a.tiempo ? b : a, null);
    dato("Mejora acumulada", x.mejora === null ? "–" : `${x.mejora > 0 ? "−" : ""}${x.mejora.toFixed(2).replace(".", ",")} s`, x.mejora > 0 ? "ok" : ""); dato("Versiones probadas", x.probadas); dato("La mejor", mejor ? `${mejor.nombre} · ${mejor.escrito}` : "–");
    const dibujo = el("div"); dibujo.style.position = "relative"; const lista_ = el("div"); lista_.id = "versiones"; lista_.append(...x.versiones.map((v, i) => filaDeVersion(v, x.versiones.slice(0, i).reverse().find(a => a.tiempo), v === mejor)).reverse());
    e.replaceChildren(datos, dibujo, lista_); graficaDeVersiones(dibujo, x.versiones, mejor);
  });
}

function filaDeVersion(v, antes, mejor) {
  const f = el("div", null, "version" + (mejor ? " mejor" : "")), que = el("div"), fin = el("div"), d = v.tiempo && antes ? v.tiempo - antes.tiempo : null, nombre = document.createElement("b"); nombre.textContent = v.nombre === "Base" ? T("Base") : v.nombre;
  que.append(el("div", v.id ? v.texto : "El reglaje con el que empezaste"));
  if (v.id) que.append(el("div", [fecha(v.hora), T(`${v.vueltas || 0} vueltas`), v.pista && T(`asfalto a ${v.pista} °`).replace(" °", "\u00a0°")].filter(Boolean).join(" · "), "nota"));
  fin.append(el("div", v.escrito || "sin probar"), el("small", d === null ? " " : `${d < 0 ? "▼ −" : "▲ +"}${Math.abs(d).toFixed(2).replace(".", ",")} s`, d < 0 ? "ok" : d > 0 ? "alerta" : "nota"));
  let nota = el("span"); if (v.id) { nota = document.createElement("input"); nota.type = "text"; nota.maxLength = 300; nota.value = v.sensacion; nota.placeholder = T("¿Cómo lo notas?"); nota.setAttribute("aria-label", T("¿Cómo lo notas?")); nota.onchange = () => { enviar("/api/piloto", {que: "sensacion", id: v.id, texto: nota.value}); nota.blur(); }; nota.onkeydown = e => e.key === "Enter" && nota.blur(); }
  f.append(nombre, que, nota, fin); return f;
}

function graficaDeVersiones(caja, versiones, mejor) {
  const con = versiones.map((v, i) => ({...v, i})).filter(v => v.tiempo); if (con.length < 2) return caja.replaceChildren(el("p", "La gráfica sale cuando des una vuelta limpia con el reglaje nuevo.", "nota"));
  const A = 1000, H = 210, izq = 46, der = 46, arriba = 34, abajo = 58, t = con.map(v => v.tiempo), min = Math.min(...t), max = Math.max(...t), x = i => izq + i * (A - izq - der) / (versiones.length - 1), y = v => arriba + (max - v) * (H - arriba - abajo) / (max - min || 1);
  const s = svg("svg", {viewBox: `0 0 ${A} ${H}`, role: "img", "aria-label": T("Mejor vuelta con cada reglaje")}); s.style.cssText = "width:100%;height:auto;display:block;overflow:visible";
  const texto = (px, py, v, color, tam) => { const e = svg("text", {x: px, y: py, "font-size": tam, "text-anchor": "middle"}); e.style.fill = color; e.textContent = v; return e; };
  s.append(svg("line", {x1: izq, x2: A - der, y1: H - 26, y2: H - 26, stroke: "#28313c", "stroke-width": 1})); versiones.forEach((v, i) => s.append(texto(x(i), H - 6, v.nombre === "Base" ? T("Base") : v.nombre, "#9aa6b4", 13)));
  s.append(svg("polyline", {points: con.map(v => `${x(v.i)},${y(v.tiempo)}`).join(" "), fill: "none", stroke: AHORA, "stroke-width": 2, "stroke-linejoin": "round"}));
  const consejo = el("div", null, "consejo"); consejo.hidden = true;
  con.forEach((v, k) => {
    const es = v.nombre === mejor.nombre, g = svg("g", {}), px = x(v.i), py = y(v.tiempo); g.append(svg("rect", {x: px - 26, y: 0, width: 52, height: H, fill: "transparent"}), svg("circle", {cx: px, cy: py, r: es ? 7 : 5, fill: es ? "#3ecf6b" : AHORA, stroke: "#141920", "stroke-width": 2}));
    if (es || con.length <= 8 || !k || k === con.length - 1) g.append(texto(px, py + ([con[k - 1], con[k + 1]].every(o => !o || o.tiempo > v.tiempo) ? 24 : -14), v.escrito, es ? "#eef2f6" : "#c6ced8", 13));
    g.onpointerenter = () => { consejo.textContent = [`${v.nombre === "Base" ? T("Base") : v.nombre}: ${v.escrito}`, v.texto && (v.texto.length > 160 ? v.texto.slice(0, 160) + "…" : v.texto), v.sensacion].filter(Boolean).join("\n"); consejo.hidden = false; consejo.style.maxWidth = "320px"; const r = s.getBoundingClientRect(), q = px * r.width / A; consejo.style.left = (q > r.width / 2 ? Math.max(0, q - consejo.offsetWidth - 14) : q + 14) + "px"; consejo.style.top = "8px"; };
    g.onpointerleave = () => { consejo.hidden = true; }; s.append(g);
  });
  caja.replaceChildren(s, consejo, el("p", "Cuanto más abajo, más rápido.", "nota")); trazarse(s);
}

addEventListener("DOMContentLoaded", () => {
  $("evolucionCual").onchange = e => { evolucionElegida = e.target.value; e.target.blur(); if (ultimo && ultimo.evolucion) pintarReglajes(ultimo.evolucion, ultimo.coche.aqui); };
  const apuntar = () => { const t = $("cambioNuevo").value.trim(); if (t) enviar("/api/piloto", {que: "reglaje", texto: t}); $("cambioNuevo").value = ""; $("cambioNuevo").blur(); };
  $("cambioApuntar").onclick = apuntar; $("cambioNuevo").onkeydown = e => e.key === "Enter" && apuntar();
});
