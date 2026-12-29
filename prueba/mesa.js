// Pestaña Radio: la voz, el volumen, el lado y el aparato de cada uno, cómo suena la emisora y los pequeños detalles.
const Mesa = {pendiente: null, espera: 0};
const mesaPedir = datos => enviar("/api/revision", {que: "radio", ...datos}).then(r => r.json()).then(r => { $("mesaMensaje").textContent = T(r.error || ""); return r; }).catch(() => ({}));
const mesaMezcla = (k, papel, v) => { clearTimeout(Mesa.espera); const p = Mesa.pendiente ||= {}; (p[k] ||= {})[papel] = v; Mesa.espera = setTimeout(() => { const d = Mesa.pendiente; Mesa.pendiente = null; mesaPedir({ajuste: d}); }, 300); };
const mesaLado = v => v === 0 ? "Centro" : `${Math.abs(v)} % ${v < 0 ? "izquierda" : "derecha"}`;

const chatPedir = datos => enviar("/api/revision", {que: "chat", ...datos});
function pintarChat(c) {
  cambio("chatLengua", [c.lenguas, IDIOMA], s => s.replaceChildren(...Object.entries(c.lenguas).map(([v, t]) => { const o = document.createElement("option"); o.value = v; t = T(t); o.textContent = t[0].toUpperCase() + t.slice(1); return o; })));
  for (const [id, k] of [["chatLengua", "lengua"], ["chatLeer", "leer"]]) { const x = $(id); if (x !== document.activeElement) x.value = c[k]; x.onchange = () => chatPedir({ajuste: {[k]: x.value}}); }
  const a = $("chatActivo"); a.checked = c.activo; a.onchange = () => chatPedir({ajuste: {activo: a.checked}}); document.querySelectorAll("[data-chat]").forEach(b => { b.disabled = !c.puede || !c.activo; b.onclick = () => chatPedir({rapido: b.dataset.chat}); });
  poner("chatPuede", !c.jugando ? "Funciona en iRacing y en Assetto Corsa. En iRacing solo escribe: el juego no deja leer lo que contestan." : !c.puede ? "En este juego no puedo escribir en el chat." : c.lee ? "En este juego escribo y también te leo lo que te digan." : "En este juego escribo, pero no puedo leer lo que te contesten.");
  cambio("chatLista", [c.historia, IDIOMA], l => l.replaceChildren(...(c.historia.length ? c.historia.map(h => { const g = el("div", null, "globo" + (h.yo ? " yo" : "")), q = document.createElement("small"), t = document.createElement("div"); q.textContent = h.yo ? `${T("Tú")} → ${h.numero ? "#" + h.numero + " " : ""}${h.quien || T("todos")}` : h.quien; t.textContent = h.texto; g.append(q, t); if (h.dicho && h.dicho !== h.texto) { const d = document.createElement("small"); d.textContent = h.dicho; g.append(d); } return g; }) : [el("p", "Aquí saldrá lo que mandes y lo que te escriban.", "nota")])));
}

function pintarMesa(m) {
  pintarChat(m.chat);
  cambio("mesaFilas", [m.papeles, m.voces, m.aparatos, IDIOMA], c => c.replaceChildren(...Object.entries(m.papeles).map(([k, nombre]) => {
    const f = el("div", null, "canal"), n = el("b", nombre), voz = document.createElement("select"), vol = document.createElement("input"), lado = document.createElement("input"), sale = document.createElement("select"), oir = el("button", "Oír", "boton"), v1 = document.createElement("b"), v2 = document.createElement("b"), campo = (t, x, v) => { const l = el("label", null, "canalCampo"), s = el("span", t); l.append(s, x); if (v) l.append(v); return l; };
    f.dataset.papel = k; const opciones_ = (s, l) => s.replaceChildren(...l.map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = T(t); return o; }));
    if (k === "ingeniero" || k === "copiloto") { opciones_(voz, [["", "Se elige en su pestaña"]]); voz.disabled = true; } else opciones_(voz, [["", k === "equipo" ? "Varias, a la vez" : "Automática"], ...(k === "equipo" ? [] : [["ingeniero", "La del ingeniero"], ...m.voces.map(v => [v, v])])]); if (k === "equipo") voz.disabled = true; voz.dataset.que = "voz"; voz.onchange = () => mesaPedir({ajuste: {voz: {[k]: voz.value}}});
    vol.type = lado.type = "range"; vol.min = 0; vol.max = 150; vol.step = 5; lado.min = -100; lado.max = 100; lado.step = 10; vol.dataset.que = "volumen"; lado.dataset.que = "lado"; v1.dataset.v = "volumen"; v2.dataset.v = "lado"; vol.oninput = () => { v1.textContent = vol.value + " %"; mesaMezcla("volumen", k, +vol.value); }; lado.oninput = () => { v2.textContent = T(mesaLado(+lado.value)); mesaMezcla("lado", k, +lado.value); };
    opciones_(sale, [["", "La de siempre"], ...m.aparatos.map(a => [a, a])]); sale.dataset.que = "aparato"; sale.onchange = () => mesaPedir({ajuste: {aparato: {[k]: sale.value}}}); oir.onclick = () => mesaPedir({oir: k});
    f.append(n, campo("Voz", voz), campo("Volumen", vol, v1), campo("Lado", lado, v2), campo("Sale por", sale), oir); return f; })));
  document.querySelectorAll("#mesaFilas .canal").forEach(f => { const k = f.dataset.papel; f.querySelectorAll("[data-que]").forEach(x => { if (x !== document.activeElement) x.value = m[x.dataset.que]?.[k] ?? ""; }); f.querySelector("[data-v=volumen]").textContent = f.querySelector("[data-que=volumen]").value + " %"; f.querySelector("[data-v=lado]").textContent = T(mesaLado(+f.querySelector("[data-que=lado]").value)); });
  cambio("mesaEmisora", [m.emisoras, IDIOMA], s => s.replaceChildren(...[["auto", "Automática, según el coche"], ...Object.entries(m.emisoras)].map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = T(t); return o; })));
  cambio("mesaCaracter", [m.caracteres, IDIOMA], s => s.replaceChildren(...Object.entries(m.caracteres).map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = T(t); return o; })));
  for (const [id, k] of [["mesaEmisora", "emisora"], ["mesaInterferencias", "interferencias"], ["mesaCaracter", "caracter"]]) { const x = $(id); if (x !== document.activeElement) x.value = m[k]; x.onchange = () => mesaPedir({ajuste: {[k]: x.value}}); }
  for (const [id, k] of [["mesaClic", "clic"], ["mesaMono", "mono"], ["mesaComisario", "comisario"], ["mesaDetalles", "detalles"], ["mesaCelebrar", "celebrar"]]) { const x = $(id); x.checked = m[k]; x.onchange = () => mesaPedir({ajuste: {[k]: x.checked}}); }
  const e = $("mesaEfectos"); if (e !== document.activeElement) e.value = m.efectos; $("mesaEfectosValor").textContent = e.value + " %"; e.oninput = () => { $("mesaEfectosValor").textContent = e.value + " %"; clearTimeout(Mesa.efectos); Mesa.efectos = setTimeout(() => mesaPedir({ajuste: {efectos: +e.value}}), 300); };
  const [dia, mes] = (m.cumple || "-").split("-"), D = $("mesaDia"), M = $("mesaMes"); if (![D, M].includes(document.activeElement)) { D.value = dia; M.value = mes; } D.onchange = M.onchange = () => { if (!!D.value === !!M.value) mesaPedir({ajuste: {cumple: D.value ? `${D.value}-${M.value}` : ""}}); };
  $("mesaSinRadio").hidden = m.con_radio;
}
addEventListener("DOMContentLoaded", () => {
  const nada = () => { const o = document.createElement("option"); o.value = ""; o.textContent = "–"; return o; }, opcion = (v, t) => { const o = document.createElement("option"); o.value = String(v).padStart(2, "0"); o.textContent = t; return o; };
  $("mesaDia").append(nada(), ...Array.from({length: 31}, (_, i) => opcion(i + 1, i + 1))); $("mesaMes").append(nada(), ...Array.from({length: 12}, (_, i) => opcion(i + 1, new Date(2024, i, 1).toLocaleDateString(LOCAL, {month: "long"}))));
  $("mesaSancion").onclick = () => mesaPedir({sancion: true}); $("mesaFiesta").onclick = () => mesaPedir({fiesta: true});
});
