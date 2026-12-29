// El carácter del ingeniero (pestaña Ingeniero), lo que sabe del piloto (pestaña Piloto) y qué datos da cada juego (pestaña Revisión).
const caracterPedir = datos => enviar("/api/revision", {que: "caracter", ...datos}).then(r => r.json()).catch(() => ({}));
const CARACTER = {animo: "carAnimo", rectas: "carRectas", calmar: "carCalmar", discutir: "carDiscutir", inmersion: "carInmersion"};
function pintarCaracter(c) { for (const [k, id] of Object.entries(CARACTER)) { const x = $(id); if (x !== document.activeElement) x.checked = c[k]; } }

/** Cuatro deslizadores de «nada» a «mucho», para el ingeniero o para el copiloto. */
const CUANTO_TIENE = ["Nada", "Poco", "Lo suyo", "Bastante", "Mucho"];
function pintarRasgos(id, nombres, valores, al) {
  cambio(id, [IDIOMA], c => c.replaceChildren(...Object.entries(nombres).map(([k, n]) => { const l = el("label", null, "campo"), d = el("span", null, "deslizar"), i = document.createElement("input"), b = el("b", ""); i.type = "range"; i.min = 0; i.max = 4; i.dataset.k = k; b.style.minWidth = "76px"; d.append(i, b); l.append(el("span", n), d); return l; })));
  for (const i of $(id).querySelectorAll("input")) { if (i !== document.activeElement) i.value = valores[i.dataset.k]; const b = i.nextSibling, dice = () => { b.textContent = T(CUANTO_TIENE[+i.value]); }; dice(); i.oninput = dice; i.onchange = () => { i.blur(); al({[i.dataset.k]: +i.value}); }; }
}

const SIENTE = {tension: "Tensión", alegria: "Alegría", frustracion: "Fastidio", preocupacion: "Preocupación"};
function pintarRelacion(r) {
  $("relacion").hidden = !r.relacion.vueltas; if (!r.relacion.vueltas) return;
  poner("relacionNombre", r.relacion.nombre); llenar($("relacionBarra"), r.relacion.avance);
  poner("relacionDatos", [`${r.relacion.vueltas} vueltas y ${r.relacion.carreras} carreras juntos`, r.relacion.desde && `desde el ${new Date(r.relacion.desde * 1000).toLocaleDateString(LOCAL, {day: "numeric", month: "long", year: "numeric"})}`].filter(Boolean).map(T).join(" · "));
  $("relacionAnimo").hidden = !r.animo; if (r.animo) poner("relacionEsta", r.esta_nombre);
  cambio("relacionSiente", r.siente, e => e.replaceChildren(...Object.entries(SIENTE).map(([k, t]) => { const f = el("div", null, "siente"), b = el("div", null, "barra"), i = el("i"); llenar(i, r.siente[k]); b.append(i); f.append(el("span", t), b); return f; })));
  const lista = (id, l, falta) => cambio(id, [l, IDIOMA], e => e.replaceChildren(...(l.length ? l : [el("p", falta, "nota")])));
  const de = (a, b) => { const f = el("div", null, "manera"); f.append(el("b", a), el("span", b, "nota")); return f; };
  lista("relacionManeras", r.maneras.map(m => de(m.que, m.cuanto)), "Todavía no veo una costumbre clara. Hacen falta unas cuantas vueltas en varios circuitos.");
  lista("relacionFuertes", r.fuertes.map(f => de(f, "Por encima de 75")), "Aún no hay ninguna nota por encima de 75.");
  lista("relacionUltimos", r.ultimos.map(u => { const f = parDe(u.circuito, `${u.puesto}.º`); f.firstElementChild.title = u.coche || ""; return f; }), "Aquí saldrán tus últimas carreras acabadas.");
}

const FIABLE = {bien: ["Llega", "ok"], mirando: ["Mirando", "nota"], no: ["No llega", "nota"], quieto: ["No se mueve", "alerta"], tirones: ["No es de fiar", "aviso"]};
const FIABLE_POR = {quieto: "Llega, pero siempre igual: o está quitado en las opciones de la partida, o el juego no lo da de verdad. No saco conclusiones de él.", tirones: "Me llegan valores imposibles. He dejado de usarlo en esta sesión."};
function pintarFiable(f) {
  poner("fiableJuego", f.juego ? `Ahora mismo, en ${f.juego}` : "Entra en un juego y rueda un minuto para ver qué datos manda.");
  cambio("fiableDatos", [f.datos, IDIOMA], e => e.replaceChildren(...f.datos.map(d => { const c = el("div", null, "fiable"), [t, clase] = FIABLE[d.estado]; c.append(el("b", d.nombre), el("span", t, clase)); if (d.estado === "no") c.append(el("p", d.sin_el, "nota")); else if (FIABLE_POR[d.estado]) c.append(el("p", FIABLE_POR[d.estado], "nota")); return c; })));
  $("fiableOtros").hidden = !f.juegos.length;
  cambio("fiableTabla", [f.juegos, IDIOMA], e => e.replaceChildren(...f.juegos.map(j => { const tr = el("tr"), b = document.createElement("td"); b.textContent = j.juego; tr.append(b, el("td", j.llega.map(T).join(", ")), el("td", j.falta.map(T).join(", ") || "Nada")); return tr; })));
}
addEventListener("DOMContentLoaded", () => {
  for (const [k, id] of Object.entries(CARACTER)) $(id).onchange = e => caracterPedir({ajuste: {[k]: e.target.checked}});
  document.querySelectorAll("[data-pedir]").forEach(b => { b.onclick = () => caracterPedir({pedir: b.dataset.pedir}); });
});
