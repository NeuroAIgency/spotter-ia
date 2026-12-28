// Pestaña Piloto: radar, notas, evolución y lo que el ingeniero recuerda.
const AHORA = "#c98500", ANTES = "#3987e5";
const SVG = "http://www.w3.org/2000/svg";
function svg(etiqueta, atributos) { const e = document.createElementNS(SVG, etiqueta); for (const k in atributos) e.setAttribute(k, atributos[k]); return e; }
const fecha = s => new Date(s * 1000).toLocaleDateString(LOCAL, {day: "numeric", month: "short"});
const cambio = (id, valor, hacer) => { const e = $(id), f = JSON.stringify(valor); if (e.dataset.firma === f) return; e.dataset.firma = f; hacer(e); };
const poner_o = (lista, falta) => lista.length ? lista : [el("p", falta, "nota")];

function radar(facetas, color, antes) {
  const s = svg("svg", {viewBox: "-178 -116 356 228", role: "img", "aria-label": T("Radar:") + " " + facetas.map(f => `${T(f.nombre)} ${f.nota ?? T("sin datos")}`).join(", ")}), R = 82, n = facetas.length || 1;
  const p = (i, r) => { const a = -Math.PI / 2 + 2 * Math.PI * i / n; return [Math.cos(a) * r, Math.sin(a) * r]; }, linea = f => facetas.map((_, i) => f(i)).map((r, i) => r === null ? null : p(i, r).map(x => x.toFixed(1)).join(",")).filter(Boolean).join(" ");
  // Una faceta sin datos se salta: dibujarla en el centro parecería un cero.
  const radio = v => v === null || v === undefined ? null : R * v / 100;
  [.25, .5, .75, 1].forEach(k => s.append(svg("polygon", {points: linea(() => R * k), fill: "none", stroke: "#28313c", "stroke-width": 1})));
  facetas.forEach((f, i) => {
    const [x, y] = p(i, R); s.append(svg("line", {x1: 0, y1: 0, x2: x, y2: y, stroke: "#28313c", "stroke-width": 1}));
    const [a, b] = p(i, R + 14), t = svg("text", {x: a, y: b + 4, "text-anchor": Math.abs(a) < 8 ? "middle" : a > 0 ? "start" : "end", "font-size": 11}); t.style.fill = f.nota === null ? "#6b7684" : "#c6ced8"; t.textContent = T(f.nombre); s.append(t);
  });
  if (antes && facetas.some(f => f.antes !== null)) s.append(svg("polygon", {points: linea(i => radio(facetas[i].antes)), fill: "none", stroke: antes, "stroke-width": 2, "stroke-dasharray": "4 4", "stroke-linejoin": "round"}));
  if (facetas.some(f => f.nota !== null)) {
    s.append(svg("polygon", {points: linea(i => radio(facetas[i].nota)), fill: color, "fill-opacity": .18, stroke: color, "stroke-width": 2, "stroke-linejoin": "round"}));
    facetas.forEach((f, i) => { if (f.nota === null) return; const [x, y] = p(i, R * f.nota / 100), c = svg("circle", {cx: x, cy: y, r: 4, fill: color, stroke: "#141920", "stroke-width": 2}), t = svg("title", {}); t.textContent = `${T(f.nombre)}: ${f.nota}`; c.append(t); s.append(c); });
  }
  return s;
}

function pintarPiloto(p) {
  if (document.activeElement !== $("pilotoNombre")) $("pilotoNombre").value = p.nombre || "";
  poner("pilotoResumen", p.vueltas ? `${p.vueltas} vueltas en ${p.sesiones} sesiones. ${p.carreras} carreras acabadas, ${p.victorias} victorias, ${p.podios} podios.` : "Aún no nos conocemos. Rueda un poco y aquí irá saliendo tu perfil.");
  poner("pilotoNota", p.nota);
  const dif = p.nota !== null && p.nota_antes !== null ? p.nota - p.nota_antes : null;
  poner("pilotoCambio", dif === null ? " " : dif === 0 ? "igual que antes" : `${dif > 0 ? "▲ +" : "▼ "}${dif} que antes`);
  $("pilotoCambio").className = dif > 0 ? "ok" : dif < 0 ? "alerta" : "nota";
  const hayAntes = p.facetas.some(f => f.antes !== null);
  cambio("radar", p.facetas, e => { const r = radar(p.facetas, AHORA, hayAntes ? ANTES : null); r.style.cssText = "width:100%;height:100%;font-family:var(--num)"; e.replaceChildren(r); abrirse(r); });
  cambio("radarLeyenda", hayAntes, e => e.replaceChildren(...(hayAntes ? [[AHORA, "Ahora", "solid"], [ANTES, "Las 10 sesiones anteriores", "dashed"]].map(([c, t, l]) => { const s = el("span"), i = el("i"); i.style.cssText = `display:inline-block;width:18px;border-top:2px ${l} ${c};vertical-align:middle;margin-right:6px`; s.append(i, t); return s; }) : [])));
  cambio("facetas", p.facetas, e => e.replaceChildren(...p.facetas.map(f => {
    const fila = el("div", null, "faceta"), barra = el("div", null, "barra"), i = el("i"), d = f.nota !== null && f.antes !== null ? f.nota - f.antes : null; fila.title = T(f.que_es);
    llenar(i, (f.nota || 0) / 100); barra.append(i); fila.append(el("span", f.nombre), barra, el("b", f.nota ?? "–"), el("span", d === null ? (f.nota === null ? "faltan datos" : "") : d === 0 ? "=" : `${d > 0 ? "▲ +" : "▼ "}${d}`, d > 0 ? "ok" : d < 0 ? "alerta" : "nota")); return fila;
  })));
  poner("facetasNota", p.punto_fuerte ? `Tu punto fuerte es ${T(p.punto_fuerte).toLowerCase()} y lo que más puedes mejorar, ${T(p.punto_debil).toLowerCase()}. Pasa el ratón por cada una para ver cómo se mide.` : "La nota total sale cuando hay al menos tres. Ritmo necesita rivales; defensa y adelantamientos, tres duelos en carrera. Pasa el ratón por cada una para ver cómo se mide.");
  cambio("evolucion", p.evolucion, e => pintarEvolucion(e, p.evolucion));
  cambio("records", p.records, e => e.replaceChildren(...p.records.map(r => { const tr = el("tr"), td = el("td"), b = el("button", r.circuito, "enlace"); b.onclick = () => abrirSitio(r); td.append(b); tr.append(td); [r.coche, r.tiempo || "–", r.vueltas, r.debil || "–"].forEach(x => tr.append(el("td", x))); return tr; })));
  // La ficha abierta se pone al día con cada vuelta.
  const abierto = sitioAbierto && p.records.find(r => ["juego", "coche", "circuito"].every(k => r[k] === sitioAbierto[k])); if (abierto && abierto.vueltas !== sitioAbierto.vueltas) abrirSitio(abierto, true);
  cambio("recuerdos", p.notas, e => e.replaceChildren(...poner_o(p.notas.map(n => { const f = el("div", null, "recuerdo"), b = el("button", "Olvidar"); b.onclick = () => enviar("/api/piloto", {que: "olvidar", id: n.id}); f.append(el("span", n.texto), b); return f; }), "Cuéntale cosas hablando (\"me gusta que el coche subvire\", \"corro los jueves\") y las recordará. También puedes escribirlas aquí.")));
  const lista = (t, l) => [el("p", t, "nota"), ...l.map(x => parDe(x.nombre, `${x.vueltas} vueltas`))];
  cambio("favoritos", [p.circuitos, p.coches], e => e.replaceChildren(...(p.vueltas ? [...lista("Circuitos", p.circuitos), ...lista("Coches", p.coches)] : [el("p", "Todavía nada.", "nota")])));
  cambio("historialReglajes", p.reglajes, e => e.replaceChildren(...poner_o(p.reglajes.map(r => {
    const f = el("div", null, "recuerdo"), a = el("div"); a.append(el("div", r.texto), el("div", `${fecha(r.hora)} · ${r.circuito} · ${r.coche}`, "nota"));
    f.append(a, el("b", r.mejora === null ? "sin probar" : r.mejora > 0 ? `▲ ${r.mejora.toFixed(2)} s mejor` : r.mejora < 0 ? `▼ ${(-r.mejora).toFixed(2)} s peor` : "igual", r.mejora > 0 ? "ok" : r.mejora < 0 ? "alerta" : "nota")); return f;
  }), "Aquí quedará cada reglaje que ponga la IA y si fuiste más rápido con él.")));
}

// --- la memoria de un circuito o tramo ------------------------------------------------------
let sitioAbierto = null;
const ESTADOS = {corregida: "Corregida", sigue: "Se resiste", nueva: "Empeora", falla: "Pierdes aquí", bien: "Bien"}, COLORES = {corregida: "#3ecf6b", sigue: "#ff5a4d", nueva: "#ffb000", falla: "#ff5a4d", bien: "#5b6775"};
const segundosDe = v => v === null ? "–" : `+${v.toFixed(2)} s`;
async function abrirSitio(r, sola) {
  const res = await fetch("/api/circuito?" + new URLSearchParams({juego: r.juego, coche: r.coche, circuito: r.circuito}), {headers: {"X-Token": TOKEN}}), f = res.ok ? await res.json() : null;
  if (sola && !sitioAbierto) return; sitioAbierto = {juego: r.juego, coche: r.coche, circuito: r.circuito, vueltas: r.vueltas};
  $("sitioCaja").hidden = false; poner("sitioTitulo", `${r.circuito} · ${r.coche}`); $("sitioTabla").hidden = $("sitioNota").hidden = !f; $("sitioMapa").replaceChildren(); $("sitioCurvas").replaceChildren();
  if (!f) { poner("sitioFrase", "Todavía no tengo curvas guardadas de este sitio. Se guardan desde esta versión: da unas vueltas limpias y aparecerán aquí."); poner("sitioDatos", " "); }
  else {
    const v = f.visitas, u = v.at(-1), a = v.at(-2);
    poner("sitioDatos", [`${v.length} ${v.length === 1 ? "visita guardada" : "visitas guardadas"}`, `última ${fecha(u.hora)}: ${u.vueltas} vueltas`, u.mejor && `mejor ${u.mejor}`, a && `la anterior, ${fecha(a.hora)}` + (a.mejor ? `: ${a.mejor}` : "")].filter(Boolean).map(T).join(" · "));
    poner("sitioFrase", f.frase || (v.length === 1 ? "Es la primera visita que guardo. La próxima vez te diré qué curvas has arreglado y cuáles no." : "Sin cambios que contar respecto a la otra vez."));
    $("sitioMapa").append(tiraDeCurvas(f));
    const tope = Math.max(.3, ...f.curvas.flatMap(c => [c.hoy || 0, c.antes || 0]));
    $("sitioCurvas").replaceChildren(...f.curvas.map(c => {
      const tr = el("tr"), barra = (x, color) => { const td = el("td"); if (x !== null) { const b = el("span", null, "barra"), i = el("i"); llenar(i, x / tope); i.style.background = color; b.append(i); td.append(b); } td.append(segundosDe(x)); return td; };
      const estado = el("td"); if (c.estado) estado.append(el("span", ESTADOS[c.estado], "estadoCurva " + c.estado)); else estado.append(el("span", "faltan vueltas", "nota"));
      tr.append(el("td", c.nombre), barra(c.antes, ANTES), barra(c.hoy, AHORA), el("td", [c.causa && T(c.causa), c.trompos && T(c.trompos === 1 ? "te has ido 1 vez" : `te has ido ${c.trompos} veces`)].filter(Boolean).map(t => t[0].toUpperCase() + t.slice(1)).join(". ") || "–"), estado); return tr;
    }));
  }
  if (!sola) $("sitioCaja").scrollIntoView({behavior: "smooth", block: "nearest"});
}
/** La vuelta estirada, de meta a meta: cada curva en su sitio, más grande cuanto más se pierde. */
function tiraDeCurvas(f) {
  const A = 1000, H = 92, izq = 34, der = 34, y = 40, x = d => izq + d * (A - izq - der), s = svg("svg", {viewBox: `0 0 ${A} ${H}`, role: "img", "aria-label": T(`Las ${f.curvas.length} curvas, por orden, con lo que pierdes en cada una`)}); s.style.cssText = "width:100%;height:auto;display:block";
  const texto = (px, py, t, color, tam) => { const e = svg("text", {x: px, y: py, "font-size": tam, "text-anchor": "middle"}); e.style.fill = color; e.textContent = t; return e; };
  s.append(svg("line", {x1: izq, x2: A - der, y1: y, y2: y, stroke: "#28313c", "stroke-width": 7, "stroke-linecap": "round"})); [[izq, f.rally ? "Salida" : "Meta"], [A - der, "Meta"]].forEach(([px, t]) => s.append(svg("line", {x1: px, x2: px, y1: y - 13, y2: y + 13, stroke: "#8e9aa8", "stroke-width": 3}), texto(px, H - 6, T(t), "#8e9aa8", 13)));
  let antes = -99, baja = false;
  f.curvas.forEach(c => { const px = x(c.donde), v = Math.min(1, Math.max(c.hoy ?? 0, c.estado === "corregida" ? .06 : 0) / .5), r = 7 + 13 * Math.sqrt(v), color = COLORES[c.estado] || "#39434f", g = svg("circle", {cx: px, cy: y, r, fill: color, "fill-opacity": .9, stroke: "#141920", "stroke-width": 2}), t = svg("title", {}); t.textContent = `${T(c.nombre)}: ${segundosDe(c.hoy)}`; g.append(t);
    baja = px - antes < 26 && !baja; antes = px; s.append(g, texto(px, baja ? y + 42 : y - 24, c.numero, "#c6ced8", 13)); });
  return s;
}
addEventListener("DOMContentLoaded", () => { $("sitioCerrar").onclick = () => { sitioAbierto = null; $("sitioCaja").hidden = true; }; });

function pintarEvolucion(caja, serie) {
  if (serie.length < 2) return caja.replaceChildren(el("p", "Hacen falta dos sesiones con cuatro vueltas limpias o más.", "nota"));
  const A = 1000, H = 190, izq = 34, der = 40, arriba = 14, abajo = 26, x = i => izq + i * (A - izq - der) / (serie.length - 1);
  const min = Math.max(0, Math.floor((Math.min(...serie.map(s => s.nota)) - 5) / 10) * 10), max = Math.min(100, Math.ceil((Math.max(...serie.map(s => s.nota)) + 3) / 10) * 10), y = v => arriba + (max - v) * (H - arriba - abajo) / (max - min || 1);
  const s = svg("svg", {viewBox: `0 0 ${A} ${H}`, role: "img", "aria-label": T(`Nota por sesión, de ${serie[0].nota} a ${serie.at(-1).nota}`)}); s.style.cssText = "width:100%;height:100%;overflow:visible";
  const texto = (px, py, t, ancla) => { const e = svg("text", {x: px, y: py, "font-size": 12, "text-anchor": ancla}); e.style.fill = "#9aa6b4"; e.textContent = t; return e; };
  for (let v = min; v <= max; v += Math.max(10, Math.round((max - min) / 40) * 10)) s.append(svg("line", {x1: izq, x2: A - der, y1: y(v), y2: y(v), stroke: "#28313c", "stroke-width": 1}), texto(izq - 8, y(v) + 4, v, "end"));
  s.append(texto(izq, H - 6, fecha(serie[0].hora), "start"), texto(A - der, H - 6, fecha(serie.at(-1).hora), "end"));
  s.append(svg("polyline", {points: serie.map((d, i) => `${x(i)},${y(d.nota)}`).join(" "), fill: "none", stroke: AHORA, "stroke-width": 2, "stroke-linejoin": "round"}));
  const guia = svg("line", {y1: arriba, y2: H - abajo, stroke: "#9aa6b4", "stroke-width": 1, opacity: 0}), punto = svg("circle", {r: 5, fill: AHORA, stroke: "#141920", "stroke-width": 2, cx: x(serie.length - 1), cy: y(serie.at(-1).nota)});
  const fin = texto(A - der + 10, y(serie.at(-1).nota) + 5, serie.at(-1).nota, "start"); fin.style.cssText = "fill:#eef2f6;font-size:15px;font-weight:700"; s.append(guia, punto, fin);
  const consejo = el("div"); consejo.id = "consejo"; consejo.hidden = true; caja.replaceChildren(s, consejo); trazarse(s);
  const ir = i => { const d = serie[i], r = s.getBoundingClientRect(), k = Math.min(r.width / A, r.height / H), ox = (r.width - A * k) / 2; guia.setAttribute("x1", x(i)); guia.setAttribute("x2", x(i)); guia.setAttribute("opacity", .5); punto.setAttribute("cx", x(i)); punto.setAttribute("cy", y(d.nota)); consejo.hidden = false; consejo.textContent = `${fecha(d.hora)}: ${d.nota}\n${d.circuito} · ${d.coche}\n${Object.entries(d.partes).map(([a, b]) => `${T(a)} ${b}`).join(" · ")}`; const px = ox + x(i) * k; consejo.style.left = (px > r.width / 2 ? px - consejo.offsetWidth - 12 : px + 12) + "px"; consejo.style.top = "8px"; };
  s.onpointermove = e => { const r = s.getBoundingClientRect(), k = Math.min(r.width / A, r.height / H), px = (e.clientX - r.left - (r.width - A * k) / 2) / k; ir(Math.max(0, Math.min(serie.length - 1, Math.round((px - izq) / (A - izq - der) * (serie.length - 1))))); };
  s.onpointerleave = () => { consejo.hidden = true; guia.setAttribute("opacity", 0); punto.setAttribute("cx", x(serie.length - 1)); punto.setAttribute("cy", y(serie.at(-1).nota)); };
}
addEventListener("DOMContentLoaded", () => {
  $("pilotoNombre").onchange = e => { enviar("/api/piloto", {nombre: e.target.value}); e.target.blur(); };
  const anotar = () => { if ($("recuerdoNuevo").value.trim()) enviar("/api/piloto", {que: "anotar", texto: $("recuerdoNuevo").value}); $("recuerdoNuevo").value = ""; };
  $("recordar").onclick = anotar; $("recuerdoNuevo").onkeydown = e => e.key === "Enter" && anotar();
});
