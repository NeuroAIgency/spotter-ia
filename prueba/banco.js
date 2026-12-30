// Modo de prueba: telemetría inventada para ver el dashboard moverse sin abrir ningún juego. Las fórmulas son las mismas que se le dan a SimHub.
const Banco = {activo: false, datos: null, formulas: new Map(), piezas: [], pidiendo: false};
const bancoPedir = d => enviar("/api/revision", {que: "banco", ...d}).then(r => r.json()).then(r => { if (r.error) $("bancoMensaje").textContent = T(r.error); return r; }).catch(() => ({}));

/** De una fórmula de SimHub a una función. Solo entiende lo que usan nuestras páginas. */
function compilarFormula(texto) {
  if (Banco.formulas.has(texto)) return Banco.formulas.get(texto);
  let f = null, js = "";
  try {
    for (const m of texto.matchAll(/'((?:[^'\\]|\\.)*)'|\[([^\]]+)\]|([A-Za-z_]\w*)\s*\(|(\d+(?:\.\d+)?)|(<>|<=|>=|!=|==|&&|\|\||[-+*\/%()<>,=!])|\b(and|or|not|true|false)\b|(\s+)|(.)/gi)) {
      if (m[1] !== undefined) js += JSON.stringify(m[1].replace(/\\(.)/g, "$1")); else if (m[2]) js += `P(${JSON.stringify(m[2])})`; else if (m[3]) js += `F.${m[3].toLowerCase()}(`; else if (m[4]) js += m[4]; else if (m[5]) js += {"=": "==", "<>": "!="}[m[5]] || m[5]; else if (m[6]) js += {and: "&&", or: "||", not: "!"}[m[6].toLowerCase()] || m[6]; else if (m[8]) throw Error("no entiendo " + m[8]);
    }
    f = new Function("P", "F", "return " + js);
  } catch (e) { console.warn("Fórmula:", texto, e.message); f = () => null; }
  Banco.formulas.set(texto, f); return f;
}
const relojDe = (s, forma) => { forma = forma.replace(/\\/g, ""); const z = (x, n) => String(x).padStart(n, "0"), k = Math.floor(s * 1000 + .5); return forma.replace(/HH/g, z(new Date().getHours(), 2)).replace(/hh?/g, Math.floor(k / 3600000)).replace(/mm/g, z(forma.includes("HH") ? new Date().getMinutes() : Math.floor(k / 60000) % 60, 2)).replace(/\bm\b/g, Math.floor(k / 60000)).replace(/ss/g, z(Math.floor(k / 1000) % 60, 2)).replace(/fff/g, z(k % 1000, 3)).replace(/\bff\b/g, z(Math.floor(k % 1000 / 10), 2)).replace(/\bf\b/g, Math.floor(k % 1000 / 100)); };
function conForma(v, forma) {
  if (/[smH]/.test(forma)) return relojDe(+v || 0, forma); const p = forma.split(";"), x = +v || 0, q = p.length > 2 && !x ? p[2] : p.length > 1 && x < 0 ? p[1] : p[0], cifras = q.match(/0(?:\.(0+))?/); if (!cifras) return String(v);
  return q.replace(/0(?:\.0+)?/, (p.length > 1 ? Math.abs(x) : x).toFixed(cifras[1]?.length || 0));
}
const banDe = p => Banco.datos?.coches[Math.round(p) - 1], banYo = () => (Banco.datos?.coches.findIndex(c => c.yo) ?? -1) + 1;
const FUNCIONES = {
  isnull: (a, b) => a === null || a === undefined || a === "" ? b : a, if: (c, a, b) => c ? a : b, max: Math.max, min: Math.min, abs: Math.abs, format: conForma, now: () => 0, blink: (_, ms, c) => !!c && Math.floor(performance.now() / ms) % 2 === 0,
  timespantoseconds: v => +v || 0, secondstotimespan: v => v, getplayerleaderboardposition: banYo, getopponentleaderboardposition_aheadbehind: n => { const p = banYo() + n; return banDe(p) ? p : 0; }, drivername: p => banDe(p)?.nombre || "", driverposition: p => banDe(p)?.puesto || 0, driverclassposition: p => banDe(p)?.puesto || 0,
  getbestlapopponentleaderboardposition: () => { const c = (Banco.datos?.coches || []).map((x, i) => [x.mejor || Infinity, i + 1]).sort((a, b) => a[0] - b[0])[0]; return c && c[0] < Infinity ? c[1] : 0; },
  driverisplayer: p => !!banDe(p)?.yo, driveriscarinpitlane: p => !!banDe(p)?.boxes, driverbestlap: p => banDe(p)?.mejor || 0, driverlastlap: p => banDe(p)?.ultima || 0, driverrelativegaptoplayer: p => banDe(p)?.hueco || 0};
const FBanco = new Proxy(FUNCIONES, {get: (o, k) => o[k] || (() => null)}), PBanco = k => { const v = Banco.datos?.props[k]; return v === undefined ? null : v; };

/** Pone en cada pieza lo que diga su fórmula. */
function refrescarBanco() {
  if (!Banco.activo || !Banco.datos || pestana !== "tablero") return;
  const color = c => c && c.length === 9 ? `#${c.slice(3)}${c.slice(1, 3)}` : c;
  for (const [e, p] of Banco.piezas) for (const [k, b] of Object.entries(p.Bindings)) {
    let v; if (b.Formula.Interpreter === 1) { if (!b.Formula.Expression.includes("$prop")) continue; try { v = (e.js ||= {})[k] ||= new Function("$prop", b.Formula.Expression); v = v(x => PBanco(x)); } catch { continue; } } else v = compilarFormula(b.Formula.Expression)(PBanco, FBanco);
    if (v === null || v === undefined) continue;
    if (k === "Visible") e.style.display = v ? e.verComo : "none"; else if (k === "Text") { const s = e.firstElementChild, t = String(v); if (s.textContent !== t) s.textContent = t; } else if (k === "TextColor") e.style.color = color(v); else if (k === "FillColor" || k === "BackgroundColor") e.style.background = color(v);
    else if (k === "Maximum") { e.tope = +v || 1; } else if (k === "Value") e.firstElementChild.style.width = `${Math.max(0, Math.min(100, 100 * v / (e.tope || p.Maximum || 100)))}%`; else if (["Left", "Top", "Width", "Height"].includes(k)) e.style[k.toLowerCase()] = v + "px"; else if (k === "Opacity") e.style.opacity = v / 100; else if (k === "Rotation") e.style.transform = `rotate(${v}deg)`;
  }
}
async function latirBanco() {
  if (!Banco.activo || Banco.pidiendo) return; Banco.pidiendo = true;
  try { while (Banco.activo && !document.hidden && pestana === "tablero") { const r = await fetch("/api/banco", {headers: {"X-Token": TOKEN}}); if (!r.ok) break; Banco.datos = await r.json(); if (!Banco.datos.props) break; refrescarBanco(); await new Promise(s => setTimeout(s, 60)); } } catch { /* se ha cerrado el programa: lo dirá la cabecera */ } finally { Banco.pidiendo = false; }
}
function pintarBanco(b) {
  const antes = Banco.activo; Banco.activo = !!b; $("bancoAviso").hidden = !b; document.body.classList.toggle("enPrueba", !!b);
  if (antes !== Banco.activo && Tablero.panel && Tablero.elegido) { if (Banco.activo && Tablero.pagina === 0) Tablero.pagina = 1; if (ultimo.tablero) pintarTablero(ultimo.tablero); verPagina(Tablero.pagina); }
  if (pestana !== "tablero") return; $("bancoMandos").hidden = !b; $("bancoEmpezar").hidden = $("bancoModo").hidden = !!b; if (!b) return; latirBanco();
  cambio("bancoSucesos", [b.sucesos, IDIOMA], s => s.replaceChildren(...Object.entries(b.sucesos).map(([k, t]) => { const o = document.createElement("option"); o.value = k; o.textContent = T(t); return o; })));
  cambio("bancoMarcha", b.marchas, s => s.replaceChildren(...["", ...b.marchas].map(k => { const o = document.createElement("option"); o.value = k; o.textContent = k || T("La del coche"); return o; })));
  if ($("bancoMarcha") !== document.activeElement) $("bancoMarcha").value = b.marcha || ""; $("bancoRpmMano").checked = b.rpm !== null; $("bancoRpm").disabled = b.rpm === null; if (b.rpm !== null && $("bancoRpm") !== document.activeElement) $("bancoRpm").value = b.rpm; $("bancoRpmValor").textContent = b.rpm === null ? T("Las del coche") : `${Math.round($("bancoRpm").value)} %`;
}
addEventListener("DOMContentLoaded", () => {
  $("bancoEmpezar").onclick = () => bancoPedir({empezar: $("bancoModo").value}); for (const b of document.querySelectorAll("[data-banco=parar]")) b.onclick = () => bancoPedir({parar: true}); $("bancoReiniciar").onclick = () => bancoPedir({reiniciar: true}); $("bancoSimular").onclick = () => bancoPedir({simular: $("bancoSucesos").value});
  $("bancoRpmMano").onchange = e => bancoPedir({rpm: e.target.checked ? +$("bancoRpm").value : null}); let espera = 0; $("bancoRpm").oninput = e => { $("bancoRpmValor").textContent = e.target.value + " %"; const n = performance.now(); if (n - espera > 60) { espera = n; bancoPedir({rpm: +e.target.value}); } }; $("bancoRpm").onchange = e => bancoPedir({rpm: +e.target.value});
  $("bancoMarcha").onchange = e => bancoPedir({marcha: e.target.value || null}); document.querySelector("nav").addEventListener("click", () => setTimeout(latirBanco, 50)); document.addEventListener("visibilitychange", latirBanco);
});
addEventListener("DOMContentLoaded", () => { $("bancoPoner").onclick = async e => {
  const b = e.target, m = $("bancoMensaje"); b.disabled = true; m.className = "nota"; try { if (Tablero.elegido.propias.some(p => p.piezas.some(z => z[0] === "nota_rally"))) await mandarSimbolos(); await mandarPaginas(); const r = await (await enviar("/api/revision", {que: "tablero", de_prueba: true, ...Tablero.elegido})).json(); m.textContent = T(r.error || "Puesto. Si no lo ves en Dash Studio, cierra SimHub y vuelve a abrirlo."); m.className = r.error ? "aviso" : "ok"; } catch (x) { m.textContent = x.message; m.className = "aviso"; } finally { b.disabled = false; } }; });
