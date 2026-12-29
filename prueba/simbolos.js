// Los símbolos de las notas de rally: se ven en la lista de notas y en el dashboard, y cada uno se puede volver a dibujar.
const Simbolos = {serie: null, suyos: {}, elegido: "c3", trazo: null};
const simboloDe = k => Simbolos.suyos[k] || Simbolos.serie?.[k];
function simbolosNuevos(suyos, serie) { Simbolos.serie = serie; if (!Simbolos.sucio) Simbolos.suyos = structuredClone(suyos); }

/** Dibuja uno en un lienzo, en espejo si va hacia la izquierda. */
function dibujarSimbolo(l, k, izquierda, datos = simboloDe(k)) {
  const g = l.getContext("2d"), t = l.width / 100; g.clearRect(0, 0, l.width, l.height); if (!datos) return l; g.save(); if (izquierda) { g.translate(l.width, 0); g.scale(-1, 1); }
  g.lineJoin = g.lineCap = "round"; const traza = () => { for (const p of datos.trazos) { g.beginPath(); p.forEach(([x, y], i) => i ? g.lineTo(x * t, y * t) : g.moveTo(x * t, y * t)); g.stroke(); } };
  g.lineWidth = 12 * t; g.strokeStyle = "rgba(6,9,14,.75)"; traza(); g.lineWidth = 7.5 * t; g.strokeStyle = datos.color; traza(); g.restore(); return l;
}
function lienzoSimbolo(k, izquierda, lado) { const l = document.createElement("canvas"), d = Math.min(3, devicePixelRatio || 1); l.width = l.height = Math.round(lado * d); l.style.cssText = `width:${lado}px;height:${lado}px`; l.setAttribute("aria-hidden", "true"); return dibujarSimbolo(l, k, izquierda); }

/** Los que necesita el dashboard, como imágenes: SimHub no sabe dibujarlos. */
async function mandarSimbolos() {
  for (const k in Simbolos.serie) for (const izq of /^(horquilla|c\d)$/.test(k) ? [false, true] : [false]) {
    const l = document.createElement("canvas"); l.width = l.height = 160; dibujarSimbolo(l, k, izq); await subirPieza(`sim_${k}${izq ? "i" : ""}.png`, await new Promise(r => l.toBlob(r, "image/png")));
  }
}

function pintarSimbolos() {
  if (!Simbolos.serie) return; const k = Simbolos.elegido, s = simboloDe(k);
  cambio("simLista", [Simbolos.suyos, k, IDIOMA], c => c.replaceChildren(...Object.entries(Simbolos.serie).map(([id, x]) => { const b = document.createElement("button"); b.className = "simbolo" + (id === k ? " activo" : "") + (Simbolos.suyos[id] ? " mio" : ""); b.title = T(x.nombre); b.setAttribute("aria-label", T(x.nombre)); b.setAttribute("aria-pressed", id === k); b.append(lienzoSimbolo(id, false, 40)); b.onclick = () => { Simbolos.elegido = id; pintarSimbolos(); }; return b; })));
  poner("simNombre", Simbolos.serie[k].nombre); if ($("simColor") !== document.activeElement) $("simColor").value = s.color; $("simSerie").disabled = !Simbolos.suyos[k]; $("simDeshacer").disabled = !s.trazos.length; dibujarSimbolo($("simHoja"), k, false);
}
function tocarSimbolo(hacer) {
  const k = Simbolos.elegido, s = structuredClone(simboloDe(k)), x = {color: s.color, trazos: s.trazos}; hacer(x); Simbolos.sucio = true;
  Simbolos.suyos[k] = x; if (!x.trazos.length && x.vaciar !== true) delete Simbolos.suyos[k]; delete x.vaciar; pintarSimbolos();
  clearTimeout(Simbolos.espera); Simbolos.espera = setTimeout(async () => { if (Object.values(Simbolos.suyos).some(s => !s.trazos.length)) return;   /* la hoja está en blanco: aún va a dibujar */ await copiPedir({simbolos: Simbolos.suyos}); Simbolos.sucio = false; if (Copi.notas) pintarNotas(); }, 500);
}
addEventListener("DOMContentLoaded", () => {
  const h = $("simHoja"), donde = e => { const r = h.getBoundingClientRect(), v = (a, b) => Math.max(0, Math.min(100, Math.round(100 * a / b))); return [v(e.clientX - r.left, r.width), v(e.clientY - r.top, r.height)]; };
  h.onpointerdown = e => { h.setPointerCapture(e.pointerId); Simbolos.trazo = [donde(e)]; e.preventDefault(); };
  h.onpointermove = e => { const t = Simbolos.trazo; if (!t) return; const p = donde(e), u = t.at(-1); if (Math.hypot(p[0] - u[0], p[1] - u[1]) < 3 || t.length >= 78) return; t.push(p); const s = simboloDe(Simbolos.elegido); dibujarSimbolo(h, "", false, {color: s.color, trazos: [...s.trazos, t]}); };
  h.onpointerup = h.onpointercancel = () => { const t = Simbolos.trazo; Simbolos.trazo = null; if (!t) return; if (t.length === 1) t.push([t[0][0], Math.min(100, t[0][1] + 1)]); tocarSimbolo(x => { if (x.trazos.length < 14) x.trazos.push(t); }); };
  $("simLimpiar").onclick = () => tocarSimbolo(x => { x.trazos = []; x.vaciar = true; }); $("simDeshacer").onclick = () => tocarSimbolo(x => { x.trazos.pop(); x.vaciar = true; }); $("simSerie").onclick = () => tocarSimbolo(x => { x.trazos = []; });
  $("simColor").oninput = e => tocarSimbolo(x => { x.color = e.target.value; });
  $("copiCuenta").onclick = () => copiPedir({cuenta: true}); $("copiDictar").onclick = () => copiPedir({dictar: !ultimo.copiloto.dictando});
});
