// El perfil de rally (pestaña Piloto), la academia y el pasarse notas y reglajes.
const pedirRally = datos => enviar("/api/revision", {que: "rally", ...datos}).then(r => r.json()).catch(() => ({}));
const barraDeNota = (nombre, nota, titulo, lado) => { const f = el("div", null, "faceta"), b = el("div", null, "barra"), i = el("i"); if (titulo) f.title = T(titulo); llenar(i, (nota || 0) / 100); b.append(i); f.append(el("span", nombre), b, el("b", nota ?? "–"), el("span", lado || (nota === null ? "faltan datos" : ""), "nota")); return f; };

function pintarPerfilRally(r) {
  $("rallyPerfil").hidden = !r.pasadas; if (!r.pasadas) return;
  poner("rallyNota", r.nota ?? "–"); poner("rallyResumen", `${r.pasadas} pasadas recientes, ${coma(r.kilometros, 1)} kilómetros.`);
  cambio("rallyRadar", r.facetas, e => { const x = radar(r.facetas, AHORA, null); x.style.cssText = "width:100%;height:100%;font-family:var(--num)"; e.replaceChildren(x); abrirse(x); });
  cambio("rallyFacetas", r.facetas, e => e.replaceChildren(...r.facetas.map(f => barraDeNota(f.nombre, f.nota, f.que_es))));
  const debil = r.facetas.find(f => f.id === r.debil); poner("rallyTexto", r.fuerte && debil ? `Lo mejor, ${T(r.fuerte).toLowerCase()}. Lo que más puedes mejorar, ${T(debil.nombre).toLowerCase()}.` : "La nota total sale cuando hay al menos tres. Para las curvas hace falta repetir un tramo con el mismo coche.");
  $("rallyDerrapes").hidden = !r.derrapes.length; cambio("rallyDerrapesLista", [r.derrapes, IDIOMA], e => e.replaceChildren(...r.derrapes.map(d => parDe(d.nombre, d.gana < .05 ? "Te da igual" : `${T(d.mejor)}: ${coma(d.gana, 2)} s menos por curva`))));
  cambio("rallySuperficies", r.superficies, e => e.replaceChildren(...r.superficies.map(s => barraDeNota(s.nombre, s.nota, "", `${coma(s.km, 1)} km`))));
  cambio("rallyTramos", [r.tramos, IDIOMA], e => e.replaceChildren(...r.tramos.map(t => { const f = el("div", null, "tramoSuelo"), n = document.createElement("span"), s = document.createElement("select"); n.textContent = t.tramo; s.setAttribute("aria-label", `${T("Superficie")}: ${t.tramo}`); if (!t.superficie) { const o = document.createElement("option"); o.value = ""; o.textContent = "–"; s.append(o); } Object.entries(r.todas_las_superficies).forEach(([k, v]) => { const o = document.createElement("option"); o.value = k; o.textContent = T(v) + (t.elegida || k !== t.superficie ? "" : ` (${T("supuesta")})`); s.append(o); }); s.value = t.superficie || ""; s.onchange = () => pedirRally({superficie: {juego: t.juego, tramo: t.tramo, cual: s.value}}); f.append(n, s); return f; })));
}

function pintarAcademia(a) {
  poner("academiaRango", a.rango); poner("academiaEstrellas", `${a.estrellas} de ${a.de} estrellas.` + (a.siguiente ? (a.faltan === 1 ? ` Te falta una para ${T(a.siguiente)}.` : ` Te faltan ${a.faltan} para ${T(a.siguiente)}.`) : " Las tienes todas."));
  const u = a.ultimo; $("academiaUltimo").hidden = !u; if (u) { poner("academiaUltimo", u.texto); $("academiaUltimo").className = u.estrellas ? "ok" : "nota"; }
  cambio("academiaLista", [a.ejercicios, a.activo, a.recomendado, IDIOMA], c => c.replaceChildren(...a.ejercicios.map(e => {
    const f = el("div", null, "ejercicio" + (e.id === a.activo ? " activo" : "")), t = el("div"), n = el("b", e.nombre), s = document.createElement("span"), b = el("button", e.id === a.activo ? "Dejarlo" : "Empezar", "boton" + (e.id === a.recomendado && !a.activo ? " principal" : "")), m = el("div", null, "nota"); s.className = "estrellas"; s.textContent = "★".repeat(e.estrellas) + "☆".repeat(3 - e.estrellas); s.setAttribute("aria-label", T(`${e.estrellas} de 3 estrellas`)); s.setAttribute("role", "img");
    const marca = el("span", `Para tres, ${e.metas[0]}; dos, ${e.metas[1]}; una, ${e.metas[2]}.`); m.append(marca); if (e.marca) m.append(" ", el("span", `Tu marca: ${e.marca}.`));
    t.append(n, " ", s); if (e.id === a.recomendado && e.id !== a.activo) t.append(" ", el("small", "Te lo recomiendo", "etiqueta")); t.append(el("div", e.que), m); b.onclick = () => pedirRally({ejercicio: e.id === a.activo ? "" : e.id}); f.append(t, b); return f; })));
  poner("academiaAhora", a.activo ? "En marcha. Haz un tramo entero y en la meta te digo cómo ha ido." : " ");
}

/** Lo que llega de otra persona se enseña antes de usarlo. */
function montarCompartir(caja, tipo, dame) {
  const guardar = el("button", tipo === "notas" ? "Compartir estas notas" : "Compartir mi reglaje", "boton"), enArchivo = el("button", "Guardarlo en un archivo", "boton fantasma"), tengo = document.createElement("input"), traer = el("button", "Traer", "boton"), codigo = el("div", null, "recibido"), abrir = el("button", "Abrir un archivo", "boton fantasma"), archivo = document.createElement("input"), dicho = el("p", null, "nota"), vista = document.createElement("div"); archivo.type = "file"; archivo.accept = ".spotter"; archivo.hidden = true; vista.className = "recibido"; vista.hidden = true; dicho.setAttribute("role", "status");
  const pide = async d => { const r = await enviar("/api/revision", {que: "compartir", ...d}).then(x => x.json()).catch(() => ({error: "No puedo abrir ese archivo."})); dicho.textContent = T(r.error || r.dicho || ""); dicho.className = r.error ? "aviso" : "ok"; return r; };
  tengo.type = "text"; tengo.maxLength = 12; tengo.placeholder = T("Tengo un código"); tengo.setAttribute("aria-label", T("Tengo un código")); tengo.style.cssText = "width:170px;text-transform:uppercase"; codigo.hidden = true;
  guardar.onclick = async () => { guardar.disabled = true; codigo.hidden = true; const r = await pide({guardar: tipo, con_codigo: true, ...dame()}); guardar.disabled = false; if (!r.codigo) return;
    const n = document.createElement("span"), copiar = el("button", "Copiar", "boton"), f = el("div", null, "fila"); n.className = "codigo"; n.textContent = r.codigo; copiar.onclick = () => navigator.clipboard.writeText(r.codigo).then(() => { copiar.textContent = T("Copiado"); }).catch(() => getSelection().selectAllChildren(n)); f.style.margin = 0; f.append(n, copiar); codigo.replaceChildren(f, el("p", "Pásale este código a quien quieras. Solo lo ve quien lo tenga, y lleva tu nombre.", "nota")); codigo.hidden = false; };
  enArchivo.onclick = () => pide({guardar: tipo, ...dame()}); traer.onclick = async () => { if (tengo.value.trim()) ensenar(await pide({codigo: tengo.value})); }; tengo.onkeydown = e => { if (e.key === "Enter") traer.onclick(); }; abrir.onclick = () => archivo.click();
  archivo.onchange = async () => {
    const f = archivo.files[0]; archivo.value = ""; if (!f) return; if (f.size > 60000) { dicho.textContent = T("Ese archivo no es de Spotter IA."); dicho.className = "aviso"; return; } ensenar(await pide({abrir: await f.text()}));
  };
  const ensenar = r => {
    vista.hidden = !r.trae; if (!r.trae) return;
    const usar = el("button", r.trae.tipo === "notas" ? "Usar estas notas" : "Ver los cambios", "boton principal"), no = el("button", "Cancelar", "boton fantasma"), que = document.createElement("b"), fila = el("div", null, "fila"); que.textContent = r.trae.titulo; usar.onclick = async () => { const x = await pide({usar: true}); if (!x.error) { vista.hidden = true; if (x.notas) verNotas(JSON.stringify(x.notas)); else document.querySelector("nav [data-t=coche]").click(); } }; no.onclick = () => { vista.hidden = true; dicho.textContent = ""; }; fila.append(usar, no);
    vista.replaceChildren(que, el("p", r.trae.detalle), ...(r.trae.aviso ? [el("p", r.trae.aviso, "aviso")] : []), fila);
  };
  const f = el("div", null, "fila"); f.append(guardar, tengo, traer, enArchivo, abrir, archivo); caja.replaceChildren(f, codigo, dicho, vista); return [guardar, enArchivo];
}
addEventListener("DOMContentLoaded", () => { Copi.compartir = montarCompartir($("copiCompartir"), "notas", () => { const [juego, nombre] = JSON.parse(Copi.elegido || '["",""]'); return {juego, nombre}; }); montarCompartir($("cocheCompartir"), "reglaje", () => ({})); });
