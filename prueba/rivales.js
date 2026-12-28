// Pestaña Rivales: contra quién has corrido, cómo quedasteis y cómo es cada uno.
let Conocidos = [], rivalAbierto = null, pedidoRivales = 0, firmaRivales = "";

async function pedirRivales() {
  pedidoRivales = Date.now();
  try { Conocidos = await (await fetch("/api/rivales", {headers: {"X-Token": TOKEN}})).json(); } catch (err) { return; }
  pintarConocidos(); if (rivalAbierto && !Conocidos.some(f => f.clave === rivalAbierto)) cerrarRival();
}

/** En la clasificación, a quien ya conoces se le puede pulsar. */
function marcarConocidos(lista) {
  const vistos = {};
  lista.forEach(r => { const k = r.nombre + "|" + r.coche; vistos[k] = (vistos[k] || 0) + 1; const tr = [...$("filas").children].find(x => x.dataset.k === k + "#" + vistos[k]); if (!tr) return;
    tr.classList.toggle("conocido", !!r.conocido); tr.dataset.clave = r.conocido ? r.conocido.clave : ""; if (r.conocido) tr.tabIndex = 0; else tr.removeAttribute("tabindex"); });
  const firma = lista.filter(r => r.conocido).map(r => r.conocido.clave).sort().join("|");
  if (firma !== firmaRivales || Date.now() - pedidoRivales > 30000) { firmaRivales = firma; pedirRivales(); }
}

function pintarConocidos() {
  const q = $("buscarRival").value.trim().toLowerCase(), lista = Conocidos.filter(f => f.clave.includes(q));
  $("conocidos").replaceChildren(...lista.map(f => {
    const tr = el("tr"), td = el("td"), b = document.createElement("button"); b.className = "enlace"; b.textContent = f.nombre; b.onclick = () => abrirRival(f.clave); td.append(b); tr.append(td);
    [f.veces, f.le_gano, f.me_gana, f.nivel ?? "–", `${fecha(f.carreras[0].hora)} · ${f.carreras[0].circuito}`].forEach(x => tr.append(el("td", x))); return tr;
  }));
  poner("sinConocidos", lista.length ? " " : Conocidos.length ? "Nadie con ese nombre." : "Al correr contra otros coches, aquí quedarán sus nombres, cómo acabasteis y sus tiempos. Solo se guarda en tu PC.");
}

/** Lo que se puede decir de verdad con lo que se ha medido. */
function resumenRival(f) {
  const r = [], s = v => Math.abs(v).toFixed(2).replace(".", ",");
  if (f.dif !== null) r.push(Math.abs(f.dif) < .05 ? "Vais igual de rápido." : f.dif < 0 ? `Suele sacarte ${s(f.dif)} s en su mejor vuelta.` : `Sueles sacarle ${s(f.dif)} s en la mejor vuelta.`);
  if (f.duelos) r.push(`Cuerpo a cuerpo, has ganado ${f.duelos_ganados} de ${f.duelos}.`);
  if (f.regularidad !== null) r.push(f.regularidad >= 80 ? "Repite tiempos y falla poco: tendrás que ganarle el puesto." : f.regularidad < 55 ? "Sus tiempos bailan mucho: si le aprietas, puede fallar." : "");
  return r.filter(Boolean).map(T).join(" ");
}

function abrirRival(clave) {
  const f = Conocidos.find(x => x.clave === clave), caja = $("fichaRival"); if (!f) return; rivalAbierto = clave;
  const cab = el("div", null, "fila"), titulo = document.createElement("p"), botones = el("span"), olvidar = el("button", "Olvidar", "boton fantasma"), cerrar = el("button", "Cerrar", "boton");
  titulo.className = "medio"; titulo.textContent = f.nombre; cab.style.cssText = "margin:0;justify-content:space-between"; botones.append(olvidar, " ", cerrar); cab.append(titulo, botones); cerrar.onclick = cerrarRival;
  olvidar.onclick = async () => { if (olvidar.dataset.seguro) { await enviar("/api/piloto", {que: "olvidar_rival", clave}); cerrarRival(); pedirRivales(); } else { olvidar.dataset.seguro = 1; olvidar.textContent = T("¿Seguro? Pulsa otra vez"); } };
  const datos = el("div", null, "fichaDatos"), dato = (t, v) => { const d = el("div", null, "esqDato"); d.append(el("small", t), el("b", v)); datos.append(d); };
  dato("Carreras juntos", f.veces); dato("Tú delante", f.le_gano); dato("Tú detrás", f.me_gana); if (f.irating) dato("iRating", f.irating);
  const notas = el("div"); notas.style.cssText = "max-width:560px;margin-top:8px";
  [["Ritmo", f.ritmo, "Su mejor vuelta frente a la más rápida de su clase."], ["Consistencia", f.regularidad, "Lo parecidas que son sus vueltas."], ["Duelos contigo", f.duelos >= 3 ? Math.round(100 * (f.duelos - f.duelos_ganados) / f.duelos) : null, "De los adelantamientos entre vosotros, cuántos se lleva."]].forEach(([n, v, que]) => {
    const fila = el("div", null, "faceta"), barra = el("div", null, "barra"), i = el("i"); fila.title = T(que); llenar(i, (v || 0) / 100); barra.append(i); fila.append(el("span", n), barra, el("b", v ?? "–"), el("span", v === null ? "faltan datos" : "", "nota")); notas.append(fila); });
  const tabla = el("table"), cabeza = el("thead"), tr = el("tr"), cuerpo = el("tbody"), marco = el("div"); marco.style.cssText = "overflow:auto;max-height:300px;margin-top:12px";
  ["Cuándo", "Circuito", "Su coche", "Su puesto", "Tu puesto", "Su mejor", "Tu mejor"].forEach(t => tr.append(el("th", t))); cabeza.append(tr);
  f.carreras.forEach(c => { const l = el("tr"); [fecha(c.hora), c.circuito, c.coche || "–", c.acabada ? c.puesto : "sin acabar", c.acabada ? c.mio ?? "–" : "–", c.su_tiempo || "–", c.mi_tiempo || "–"].forEach(x => l.append(el("td", x))); cuerpo.append(l); });
  tabla.append(cabeza, cuerpo); marco.append(tabla); const frase = document.createElement("p"); frase.textContent = resumenRival(f);
  caja.replaceChildren(cab, datos, frase, notas, marco); caja.hidden = false; enCascada([...datos.children]); caja.scrollIntoView({behavior: "smooth", block: "nearest"});
}
function cerrarRival() { rivalAbierto = null; $("fichaRival").hidden = true; }

addEventListener("DOMContentLoaded", () => {
  const abrir = e => { const tr = e.target.closest("tr"); if (tr && tr.dataset.clave) abrirRival(tr.dataset.clave); };
  $("filas").onclick = abrir; $("filas").onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrir(e); } };
  $("buscarRival").oninput = pintarConocidos;
});
