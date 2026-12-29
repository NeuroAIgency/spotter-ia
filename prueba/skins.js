// Skins bajadas de internet: se suelta el archivo, se ve qué trae y se pone en su coche.
const Skins = {pedido: 0, abiertas: null};
const skinsPedir = async datos => { const r = await (await enviar("/api/skins", datos)).json(); if (r.error) throw Error(r.error); return r; };
const skinsDecir = (t, clase = "nota") => { poner("skinsMensaje", t || " "); $("skinsMensaje").className = clase; };
const megas = b => b > 1e6 ? `${Math.round(b / 1e6)} MB` : `${Math.max(1, Math.round(b / 1e3))} KB`;

async function skinsAlDia() {
  Skins.pedido = Date.now(); let r; try { r = await skinsPedir({que: "estado"}); } catch (e) { return; }
  const lista = (caja, titulo, filas) => $(caja).replaceChildren(...(filas.length ? [el("h3", titulo), ...filas] : []));
  lista("skinsBajadas", "En tu carpeta Descargas", r.bajadas.map(b => { const f = el("div", null, "cajaFila"), n = document.createElement("div"), x = el("button", "Mirar qué trae", "boton"); n.textContent = b.nombre; const s = el("div", null, "nota"); s.textContent = `${fecha(b.hora)} · ${megas(b.pesa)}`; n.append(s); x.onclick = () => skinsAbrir(() => skinsPedir({que: "bajada", nombre: b.nombre})); f.append(n, x); return f; }));
  lista("skinsPuestas", "Las que he puesto", r.puestas.map(p => { const f = el("div", null, "cajaFila"), n = document.createElement("div"), x = el("button", "Quitar", "boton fantasma"); n.textContent = p.nombre; const s = el("div", null, "nota"); s.textContent = `${p.de} · ${fecha(p.hora)}`; n.append(s);
    x.onclick = async () => { if (!x.dataset.seguro) { x.dataset.seguro = 1; x.textContent = T("¿Seguro? Pulsa otra vez"); return; } try { await skinsPedir({que: "quitar", coche: p.coche, skin: p.skin}); skinsDecir("Quitada."); } catch (e) { skinsDecir(e.message, "aviso"); } skinsAlDia(); }; f.append(n, x); return f; }));
}

async function skinsAbrir(como) {
  $("skinsSuelta").classList.add("ocupada"); skinsDecir("Mirando qué trae...");
  try { const r = await como(); if (r.error) throw Error(r.error); skinsVer(r); skinsDecir(r.skins.length === 1 ? "He encontrado una skin." : `He encontrado ${r.skins.length} skins.`, "ok"); }
  catch (e) { skinsDecir(e.message, "aviso"); }
  $("skinsSuelta").classList.remove("ocupada");
}

function skinsVer(r) {
  if (Skins.abiertas && Skins.abiertas !== r.id) enviar("/api/skins", {que: "cerrar", id: Skins.abiertas}); Skins.abiertas = r.id;
  const nombre = Object.fromEntries(r.coches.map(c => [c.id, c.nombre]));
  const filas = r.skins.map(s => {
    const f = el("div", null, "skinNueva"), si = document.createElement("input"), foto = s.foto ? document.createElement("img") : el("div", "Sin foto", "sinFoto"), que = el("div"), coche = document.createElement("select"), t = document.createElement("b");
    si.type = "checkbox"; si.checked = !!s.coche && !s.falta; si.setAttribute("aria-label", s.nombre); t.textContent = s.nombre;
    if (s.foto) { foto.alt = ""; fetch(`/api/skinfoto?id=${r.id}&n=${s.n}`, {headers: {"X-Token": TOKEN}}).then(x => x.blob()).then(b => { foto.src = URL.createObjectURL(b); }); }
    que.append(t, el("div", s.falta ? `Es para el coche ${s.falta}, y no lo tienes instalado.` : s.lmu ? "El juego la enseña en el coche que tengas abierto en el showroom." : s.seguro ? "Sé cuál es su coche." : s.coche ? "El archivo no dice para qué coche es. Por sus texturas, parece este: compruébalo." : "El archivo no dice para qué coche es. Elígelo tú.", s.seguro ? "nota" : "aviso"), el("div", `${s.texturas} texturas · ${megas(s.pesa)}`, "nota"));
    const grupo = (titulo, ids) => { if (!ids.length) return; const g = document.createElement("optgroup"); g.label = T(titulo); ids.forEach(i => { const o = document.createElement("option"); o.value = i; o.textContent = nombre[i] || i; g.append(o); }); coche.append(g); };
    const vacio = el("option", "Elige el coche"); vacio.value = ""; coche.append(vacio); const parecen = [...new Set([s.coche, ...s.candidatos].filter(Boolean))]; grupo("Los que más se parecen", parecen); grupo("Todos tus coches", r.coches.map(c => c.id).filter(i => !parecen.includes(i) && i.startsWith("acr:") === !!s.rally && i.startsWith("lmu:") === !!s.lmu)); coche.value = s.falta ? "" : s.coche; coche.setAttribute("aria-label", T("Coche"));
    coche.onchange = () => { si.checked = !!coche.value; }; f.append(si, foto, que, coche); f.leer = () => si.checked ? {n: s.n, coche: coche.value} : null; return f;
  });
  const poner_ = el("button", r.skins.length === 1 ? "Ponerla en el juego" : "Poner las marcadas", "boton principal"), no = el("button", "Cancelar", "boton fantasma"), pie = el("div", null, "fila"); pie.append(poner_, no);
  no.onclick = () => { enviar("/api/skins", {que: "cerrar", id: r.id}); Skins.abiertas = null; $("skinsVistas").replaceChildren(); skinsDecir(""); };
  poner_.onclick = async () => {
    const elegidas = filas.map(f => f.leer()).filter(Boolean); if (!elegidas.length) return skinsDecir("Marca alguna skin.", "aviso"); if (elegidas.some(x => !x.coche)) return skinsDecir("Falta elegir el coche de alguna.", "aviso");
    poner_.disabled = true; skinsDecir("Copiando...");
    try { const x = await skinsPedir({que: "instalar", id: r.id, elegidas}), nuevas = x.puestas.filter(p => !p.ya).length; Skins.abiertas = null; $("skinsVistas").replaceChildren(); skinsDecir(!nuevas ? "Ya la tenías puesta." : elegidas.some(e => e.coche.startsWith("lmu:")) ? "Puesta. En Le Mans Ultimate, entra en el showroom y pulsa Reload." : elegidas.some(e => e.coche.startsWith("acr:")) ? "Puesta. Reinicia Assetto Corsa Rally y elígela en el menú del coche." : nuevas === 1 ? "Puesta. Elígela en Assetto Corsa, en el menú del coche." : `${nuevas} skins puestas. Elígelas en Assetto Corsa, en el menú del coche.`, "ok"); skinsAlDia(); }
    catch (e) { skinsDecir(e.message, "aviso"); poner_.disabled = false; }
  };
  $("skinsVistas").replaceChildren(...filas, pie); enCascada(filas); $("skinsVistas").scrollIntoView({behavior: "smooth", block: "nearest"});
}

addEventListener("DOMContentLoaded", () => {
  const caja = $("skinsSuelta"), subir = f => f && skinsAbrir(async () => (await fetch("/api/skin?n=" + encodeURIComponent(f.name), {method: "POST", headers: {"X-Token": TOKEN}, body: f})).json());
  $("skinsArchivo").onchange = e => { subir(e.target.files[0]); e.target.value = ""; };
  ["dragenter", "dragover"].forEach(q => caja.addEventListener(q, e => { e.preventDefault(); caja.classList.add("encima"); })); ["dragleave", "drop"].forEach(q => caja.addEventListener(q, () => caja.classList.remove("encima")));
  caja.addEventListener("drop", e => { e.preventDefault(); subir(e.dataTransfer.files[0]); });
  // Si cae fuera de la caja, el navegador abriría el archivo y se perdería la ventana.
  ["dragover", "drop"].forEach(q => addEventListener(q, e => e.preventDefault()));
  $("skinsWeb").onclick = () => enviar("/api/accion", {que: "enlace", cual: "skins"});
  // Al volver de la web con algo bajado, sale solo.
  const mirar = () => { if (pestana === "equipo" && Date.now() - Skins.pedido > 1500) skinsAlDia(); };
  addEventListener("focus", mirar); document.querySelector("nav [data-t=equipo]").addEventListener("click", () => setTimeout(mirar, 100));
});
