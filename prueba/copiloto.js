// Pestaña Copiloto: su voz, cómo canta las notas, las notas de cada tramo y las reacciones.
const Copi = {elegido: "", notas: null, firma: "", espera: 0};
const copiPedir = async datos => { const r = await (await enviar("/api/revision", {que: "copiloto", ...datos})).json().catch(() => ({})); $("copiMensaje").textContent = T(r.error || ""); return r; };
/** Los mandos que se arrastran mandan muchos cambios: solo se guarda el último. */
const copiAjuste = datos => { clearTimeout(Copi.espera); Object.assign(Copi.pendiente ||= {}, datos); Copi.espera = setTimeout(() => { const d = Copi.pendiente; Copi.pendiente = null; copiPedir({ajuste: d}); }, 350); };

async function verNotas(clave) {
  Copi.elegido = clave; if (!clave) { Copi.notas = null; return pintarNotas(); }
  const [juego, nombre] = JSON.parse(clave), r = await copiPedir({ver: {juego, nombre}}); if (Copi.elegido === clave) { Copi.notas = r.notas || null; pintarNotas(); }
}
async function tocarNota(datos) { const [juego, nombre] = JSON.parse(Copi.elegido), r = await copiPedir({editar: {juego, nombre, ...datos}}); Copi.notas = r.notas || null; if (!Copi.notas) Copi.elegido = ""; pintarNotas(); }

function pintarNotas() {
  const n = Copi.notas, caja = $("copiNotas"); $("copiSinNotas").hidden = !!n; $("copiConNotas").hidden = !n; if (Copi.compartir) for (const b of Copi.compartir) b.disabled = !n; if (!n) return caja.replaceChildren();
  // El juego no dice qué signo es la derecha: lo dice el piloto una vez y vale para todos los tramos de ese juego.
  const primera = n.notas.find(x => !x.salto && !x.mia); $("copiGiro").hidden = !!n.giro || !primera; $("copiGiroCambiar").hidden = !n.giro; if (primera) poner("copiGiroDonde", `La primera curva de este tramo está a ${primera.m} metros de la salida. ¿Hacia dónde va?`);
  const dicho = d => { const esDerecha = n.lado_primera === 1; tocarGiro(n.juego, d === "derecha" === esDerecha ? 1 : -1); }; $("copiDerecha").onclick = () => dicho("derecha"); $("copiIzquierda").onclick = () => dicho("izquierda"); $("copiGiroCambiar").onclick = () => tocarGiro(n.juego, -n.giro);
  $("copiLista").classList.toggle("apagada", !n.giro); $("copiDe").hidden = !n.de; if (n.de) poner("copiDe", `Estas notas son de ${n.de}.`);
  caja.replaceChildren(...n.notas.map((x, i) => {
    const f = el("div", null, "copiNota"), km = document.createElement("span"), t = document.createElement("input"), oir = el("button", "Oír", "boton"), quitar = document.createElement("button"); km.textContent = coma(x.m / 1000, 2); t.type = "text"; t.maxLength = 80; t.value = x.texto; t.className = x.mia ? "mia" : ""; t.setAttribute("aria-label", `${T("Kilómetro")} ${km.textContent}`);
    t.onchange = () => { if (t.value.trim() !== x.texto) tocarNota({nota: i, texto: t.value}); }; oir.onclick = () => copiPedir({probar: t.value.trim(), nota: {juego: n.juego, nombre: n.nombre, i}}); quitar.className = "boton fantasma"; quitar.textContent = "×"; quitar.setAttribute("aria-label", `${T("Quitar")}: ${x.texto}`); quitar.onclick = () => tocarNota({nota: i, quitar: true}); const mas = document.createElement("button"), abierta = Copi.abierta === x.m; mas.className = "boton fantasma"; mas.textContent = abierta ? "−" : "+"; mas.title = T("Añadir o quitar cosas a esta nota"); mas.setAttribute("aria-label", `${mas.title}: ${x.texto}`); mas.setAttribute("aria-expanded", abierta); mas.style.visibility = x.mia ? "hidden" : ""; mas.onclick = () => { Copi.abierta = abierta ? null : x.m; pintarNotas(); };
    f.append(km, x.simbolo ? lienzoSimbolo(x.simbolo, x.izquierda, 28) : document.createElement("span"), t, mas, oir, quitar); if (abierta && !x.mia) f.append(rasgosDeNota(x, i)); return f; }));
}
/** Todo lo que se puede decir de una nota. Lo que ya lleva, encendido; lo que ningún juego mide, aparte. */
function rasgosDeNota(x, i) {
  const caja = el("div", null, "copiRasgos"), DE_CURVA = ["larga", "muy_larga", "corta", "sobre", "cierra", "cierra_fin", "abre", "abre_fin", "contra", "cortar", "interior", "exterior", "fondo"], grupo = (titulo, a_mano) => { const l = Object.entries(Copi.rasgos || {}).filter(([k, [, mano]]) => mano === a_mano && (x.curva || !DE_CURVA.includes(k))); if (!l.length) return; const f = el("div", null, "fila partes"); caja.append(el("span", titulo, "nota"), f);
    for (const [k, [nombre]] of l) { const si = x.rasgos.includes(k), b = document.createElement("button"); b.className = "boton" + (si ? " activo" : ""); b.textContent = nombre; b.setAttribute("aria-pressed", si); b.onclick = () => tocarNota({nota: i, rasgo: k}); f.append(b); } };
  grupo("Lo que ningún juego cuenta", true); grupo("Medido en tu pasada, o ponlo tú", false); return caja;
}
const coma = (x, n) => IDIOMA === "en" ? x.toFixed(n) : x.toFixed(n).replace(".", ",");
async function tocarGiro(juego, signo) { await copiPedir({ajuste: {giro: {...ultimo.copiloto.giro, [juego]: signo}}}); verNotas(Copi.elegido); }

function pintarCopiloto(c) {
  const ahora = c.ahora, claves = c.tramos.map(t => JSON.stringify([t.juego, t.nombre])), actual = ahora ? JSON.stringify([ahora.juego, ahora.nombre]) : "";
  for (const [id, k] of [["copiActivo", "activo"], ["copiRadio", "radio"], ["copiDistancias", "distancias"], ["copiRapidas", "rapidas"], ["copiSoloEl", "solo_el"]]) { const x = $(id); x.checked = c[k]; x.onchange = () => copiAjuste({[k]: x.checked}); }
  for (const [id, k, texto] of [["copiVelocidad", "velocidad", v => `${Math.round(v * 100)} %`], ["copiTono", "tono", v => v < .98 ? "Más grave" : v > 1.02 ? "Más agudo" : "El suyo"], ["copiAntelacion", "antelacion", v => `${coma(v, 1)} s`], ...["Expresividad", "Avisos", "Enfasis", "Pausas", "Naturalidad"].map(n => ["copi" + n, n.toLowerCase(), v => `${Math.round(v * 100)} %`])]) { const x = $(id); if (x !== document.activeElement) x.value = c[k]; poner(id + "Valor", texto(+x.value)); x.oninput = () => { poner(id + "Valor", texto(+x.value)); copiAjuste({[k]: +x.value}); }; }
  cambio("copiVoz", [c.voces, IDIOMA], s => s.replaceChildren(...[["", "Automática, distinta de la del ingeniero"], ...c.voces.map(v => [v, v])].map(([v, n]) => { const o = document.createElement("option"); o.value = v; o.textContent = T(n); return o; })));
  for (const [id, k] of [["copiVoz", "voz"], ["copiOrden", "orden"], ["copiNumeros", "numeros"], ["copiDetalle", "detalle"]]) { const x = $(id); if (x !== document.activeElement) x.value = c[k]; x.onchange = () => { copiAjuste({[k]: k === "detalle" ? +x.value : x.value}); if (Copi.elegido) setTimeout(() => verNotas(Copi.elegido), 700); }; }
  cambio("copiPalabras", [c.palabras, c.serie, IDIOMA], x => x.replaceChildren(...Object.entries(c.serie).map(([k, v]) => { const l = el("label", null, "campo"), n = document.createElement("span"), i = document.createElement("input"); n.textContent = v; i.type = "text"; i.maxLength = 24; i.placeholder = v; i.value = c.palabras[k] || ""; i.onchange = () => { const p = {...ultimo.copiloto.palabras}; if (i.value.trim()) p[k] = i.value.trim(); else delete p[k]; copiAjuste({palabras: p}); if (Copi.elegido) setTimeout(() => verNotas(Copi.elegido), 700); }; l.append(n, i); return l; })));
  Copi.rasgos = c.rasgos; elegirUno("copiEstilo", c.estilos, c.estilo, k => copiAjuste({estilo: k}));
  $("copiDeSerie").onclick = () => copiPedir({ajuste: {estilo: "profesional", expresividad: 1, avisos: 1, enfasis: 1, velocidad: 1.15, pausas: 1, naturalidad: .6, antelacion: 2.5}});
  poner("copiEstado", !c.activo ? "Apagado." : !ahora ? "Entra en un tramo y verás aquí si tengo sus notas." : !ahora.notas ? "De este tramo aún no tengo notas. Hazlo una vez hasta la meta y las saco de tu pasada." : !ahora.giro ? "Tengo las notas de este tramo, pero antes dime abajo hacia dónde va la primera curva." : ahora.hechas < ahora.todas ? `Preparando la voz: ${ahora.hechas} de ${ahora.todas}.` : "Listo. Te canto este tramo.");
  if (actual && claves.includes(actual) && Copi.ultimo !== actual) { Copi.ultimo = actual; verNotas(actual); } else if (!Copi.elegido && claves.length && !Copi.notas) verNotas(claves[0]);
  cambio("copiTramo", [c.tramos, Copi.elegido, IDIOMA], s => { s.replaceChildren(...c.tramos.map((t, i) => { const o = document.createElement("option"); o.value = claves[i]; o.textContent = `${t.nombre} · ${t.juego}`; return o; })); s.value = Copi.elegido; }); $("copiTramo").onchange = e => verNotas(e.target.value);
  const suyo = c.reacciones, texto = $("copiPersonalidad"); elegirUno("copiPersonajes", Object.fromEntries(Object.keys(c.personajes).map(k => [k, k])), suyo.texto ? "" : suyo.personaje, k => { Copi.escribe = false; texto.value = T(c.personajes[k]); copiPedir({reacciones: {personaje: k}}); });
  if (!Copi.escribe) texto.value = suyo.texto || T(c.personajes[suyo.personaje]); texto.oninput = () => { Copi.escribe = true; }; $("copiAplicar").onclick = () => { Copi.escribe = false; copiPedir({reacciones: {texto: texto.value}}); }; $("copiPresentarse").onclick = () => copiPedir({presentarse: true});
  pintarRasgos("rasgosCopiloto", ultimo.ajustes.nombres_rasgos, suyo.rasgos, rasgos => copiPedir({reacciones: {rasgos}}));
  for (const [id, k] of [["reaCuanto", "cuanto"], ["reaHumor", "humor"]]) { const x = $(id); if (x !== document.activeElement) x.value = c.reacciones[k]; x.onchange = () => copiPedir({reacciones: {[k]: x.value}}); }
  simbolosNuevos(c.simbolos, c.de_serie); pintarSimbolos();
  for (const [id, k] of [["copiSalida", "salida"], ["copiFallos", "fallos"], ["copiCompeticion", "competicion"]]) { const x = $(id); if (x !== document.activeElement) x.checked = c[k]; x.onchange = () => copiAjuste({[k]: x.checked}); } $("copiFallos").disabled = c.competicion;
  cambio("copiEpoca", [c.epocas, IDIOMA], s => s.replaceChildren(...Object.entries(c.epocas).map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = T(t); return o; }))); if ($("copiEpoca") !== document.activeElement) $("copiEpoca").value = c.epoca; $("copiEpoca").onchange = e => mesaPedir({ajuste: {epoca: e.target.value}});
  poner_($("copiDictar"), c.dictando ? "Terminar" : "Empezar a dictar"); $("copiDictar").classList.toggle("principal", c.dictando); $("copiDictando").hidden = !c.dictando;
  $("vozCalidad").checked = c.calidad === "alta"; $("vozCalidad").onchange = e => copiPedir({calidad: e.target.checked ? "alta" : "normal"});
}

addEventListener("DOMContentLoaded", () => {
  $("copiProbar").onclick = () => copiPedir({probar: ""}); $("copiBorrar").onclick = () => tocarNota({borrar_todas: true}); $("reaOir").onclick = () => copiPedir({probar_reaccion: true});
  $("copiAnadir").onclick = () => { const m = parseFloat($("copiKm").value.replace(",", ".")) * 1000, t = $("copiTexto").value.trim(); if (!t || !(m >= 0)) { $("copiMensaje").textContent = T("Escribe el kilómetro y la nota."); return; } tocarNota({m, texto: t}); $("copiKm").value = $("copiTexto").value = ""; };
});
