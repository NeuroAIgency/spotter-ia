// La calculadora de combustible: se rellena con lo último medido en ese coche y circuito, y vuelve a echar cuentas con cada cambio.
const Calc = {sitio: null, tocado: false, puesta: false, turno: 0, espera: 0};
const CAMPOS_CALC = ["limite", "largo", "unidad", "vuelta", "litros", "energia", "deposito", "margen", "parada"], MEDIDOS_CALC = ["vuelta", "litros", "energia", "deposito", "parada"];
const cifra = (x, n = 2) => x === null || x === undefined ? "" : String(+(+x).toFixed(n)).replace(".", ",");
const enMinutos = s => { const d = Math.round(s * 10), m = Math.floor(d / 600), r = d - m * 600; return `${m}:${String(Math.floor(r / 10)).padStart(2, "0")},${r % 10}`; };
const campoCalc = k => $("calc_" + k);

function rellenarCalc(s) {
  if (!s) return; campoCalc("limite").value = s.energia ? "energia" : "deposito"; campoCalc("vuelta").value = enMinutos(s.vuelta);
  for (const k of ["litros", "energia", "deposito", "parada"]) if (s[k] || k !== "parada") campoCalc(k).value = cifra(s[k]);
  document.querySelectorAll("[data-calcunidad]").forEach(e => e.textContent = s.unidad || "L"); echarCuentas();
}
function pintarCalculadora(c) {
  if (!c) return;
  if (!Calc.puesta) { Calc.puesta = true; for (const k of CAMPOS_CALC) campoCalc(k).value = typeof c.ultimo[k] === "number" ? cifra(c.ultimo[k]) : c.ultimo[k] ?? ""; $("calc_formacion").checked = !!c.ultimo.formacion; echarCuentas(); }
  Calc.sitios = c.sitios; const caja = $("calcSitio"); $("calcSitioFila").hidden = !c.sitios.length;
  cambio("calcSitio", [c.sitios.map(s => s.id), c.actual, IDIOMA], x => x.replaceChildren(...[["", "Los míos, a mano"], ...c.sitios.map(s => [s.id, s.nombre + (s.agua ? ` (${T("en mojado")})` : "") + (s.id === c.actual ? ` · ${T("ahora")}` : "")])].map(([v, n]) => { const o = el("option", n); o.value = v; return o; })));
  // El coche que se está conduciendo entra solo, salvo que el piloto haya puesto sus números.
  const s = c.sitios.find(x => x.id === c.actual), firma = s ? JSON.stringify(s) : "";
  if (s && !Calc.tocado && firma !== Calc.firma) { Calc.firma = firma; Calc.sitio = s.id; rellenarCalc(s); }
  if (document.activeElement !== caja) caja.value = Calc.tocado ? "" : Calc.sitio || "";
}
function echarCuentas() {
  const e = campoCalc("limite").value === "energia"; $("calcEnergiaFila").hidden = !e; $("calcVueltaNota").hidden = campoCalc("unidad").value !== "vueltas";
  clearTimeout(Calc.espera); Calc.espera = setTimeout(async () => {
    const turno = ++Calc.turno, d = {que: "calculadora", formacion: $("calc_formacion").checked}; for (const k of CAMPOS_CALC) d[k] = campoCalc(k).value;
    try { const r = await enviar("/api/revision", d), x = await r.json(); if (turno === Calc.turno) pintarCuentas(x, e); } catch (_) { /* el motor se ha parado: lo avisa el resto de la pantalla */ }
  }, 180);
}
function pintarCuentas(x, e) {
  $("calcSale").hidden = !!x.error; poner("calcFalta", x.error || " "); if (x.error) return;
  const r = x.cuentas, u = document.querySelector("[data-calcunidad]").textContent, t = r.tandas;
  poner("calcSalir", e ? `${t[0].energia} %` : `${t[0].litros} ${u}`); poner("calcSalirNota", e ? `de energía, y ${t[0].litros} ${u} de gasolina` : "de gasolina");
  poner("calcParadas", r.paradas); poner("calcParadasNota", !r.paradas ? "Llegas de una vez" : r.manda === "energia" ? `Manda la energía: da para ${r.por_tanda} vueltas` : `Manda el depósito: da para ${r.por_tanda} vueltas`);
  poner("calcTotal", `${r.litros} ${u}`); poner("calcTotalNota", e ? `y el ${r.energia} % de energía, para ${r.vueltas} vueltas` : `para ${r.vueltas} vueltas`);
  $("calcBarra").replaceChildren(...t.map((q, i) => { const d = el("div", null, i ? "nuevas" : "igual"); d.style.flexGrow = Math.max(1, q.vueltas); d.append(el("b", q.vueltas === 1 ? "1 vuelta" : `${q.vueltas} vueltas`), el("span", e ? `${q.energia} % · ${q.litros} ${u}` : `${q.litros} ${u}`)); return d; }));
  $("calcLista").replaceChildren(...t.slice(1, 9).map((q, i) => { const f = el("li"), v = q.ventana; f.append(el("b", `Parada ${i + 1}`), el("span", v[0] === v[1] ? `Al acabar la vuelta ${v[0]}` : `Al acabar la vuelta ${t[i].hasta}. Vale entre la ${v[0]} y la ${v[1]}`), el("span", e ? `Pon ${q.energia} % de energía en el menú de boxes` : `Echa ${q.echar} ${u}`)); return f; }));
  if (t.length > 9) $("calcLista").append(el("li", `Y ${t.length - 9} paradas más, iguales.`, "nota"));
  $("calcRelacionFila").hidden = !r.relacion; if (r.relacion) poner("calcRelacion", cifra(r.relacion));
  const a = r.ahorro; $("calcAhorroFila").hidden = !a; if (a) poner("calcAhorro", !a.vale ? `Para ahorrarte una parada tendrías que gastar un ${a.menos} % menos: no compensa.` : e ? `Para ahorrarte una parada, no pases de ${cifra(a.energia)} % de energía por vuelta: un ${a.menos} % menos.` : `Para ahorrarte una parada, no pases de ${cifra(a.litros)} ${u} por vuelta: un ${a.menos} % menos.`);
}
addEventListener("DOMContentLoaded", () => {
  for (const k of CAMPOS_CALC) campoCalc(k).addEventListener("input", () => { if (MEDIDOS_CALC.includes(k) || k === "limite") { Calc.tocado = true; $("calcSitio").value = ""; } echarCuentas(); });
  $("calc_formacion").onchange = echarCuentas;
  $("calcSitio").onchange = ev => { const s = (Calc.sitios || []).find(x => x.id === ev.target.value); Calc.tocado = !s; Calc.sitio = s ? s.id : null; Calc.firma = s ? JSON.stringify(s) : ""; rellenarCalc(s); ev.target.blur(); };
});
