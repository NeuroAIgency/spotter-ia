// Los dos editores de skins: la lista de lo que lleva puesto el coche, y tus fotos guardadas en este PC.
const Capas = (() => {
  const DIBUJOS = {ver: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z", oculta: "M4 4l16 16M6.7 6.9C3.7 8.7 2 12 2 12s3.6 7 10 7c1.8 0 3.4-.5 4.7-1.3M10 5.2c.6-.1 1.300-.2 2-.2 6.400 0 10 7 10 7s-.9 1.700-2.600 3.500", fija: "M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3", suelta: "M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 6.800-1.200", sube: "M12 19V5M6 11l6-6 6 6", baja: "M12 5v14M6 13l6 6 6-6", copia: "M9 9h11v11H9zM5 15H4V4h11v1", quita: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"};
  const icono = k => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", DIBUJOS[k]); s.append(p); return s; };
  const mando = (k, nombre, al, puesto) => { const b = document.createElement("button"); b.type = "button"; b.className = "capaMando" + (puesto ? " puesto" : ""); b.title = T(nombre); b.setAttribute("aria-label", T(nombre)); if (puesto !== undefined) b.setAttribute("aria-pressed", !!puesto); b.append(icono(k)); b.onclick = ev => { ev.stopPropagation(); al(); }; return b; };
  let lleva = null;
  /** De arriba abajo, como se ven: la primera tapa a las demás. o: {elegido, titulo, sitio, dibujo, elegir, cambiar, colocar, duplicar, quitar} */
  function pintar(caja, elementos, o) {
    const n = elementos.length; caja.replaceChildren(...elementos.map((x, i) => {
      const f = document.createElement("div"), cual = document.createElement("button"), mini = document.createElement("canvas"), t = document.createElement("span"), mandos = document.createElement("div"), activa = x.id === o.elegido; f.className = "capa" + (activa ? " activa" : "") + (x.oculto ? " apagada" : ""); f.draggable = true; f.dataset.id = x.id;
      mini.width = 72; mini.height = 48; const d = o.dibujo(x); if (d) { const g = mini.getContext("2d"), k = Math.min(66 / d.width, 42 / d.height); g.imageSmoothingQuality = "high"; g.drawImage(d, (72 - d.width * k) / 2, (48 - d.height * k) / 2, d.width * k, d.height * k); }
      cual.type = "button"; cual.className = "capaCual"; cual.setAttribute("aria-pressed", activa); const nombre = document.createElement("b"), donde = document.createElement("small"); nombre.textContent = x.nombre || T(o.titulo(x)); donde.textContent = o.sitio(x); t.append(nombre, donde); cual.append(mini, t); // El primer clic vuelve a dibujar la lista: el doble se reconoce por la cuenta de clics, no con su propio suceso.
      cual.onclick = ev => ev.detail === 2 ? renombrar() : o.elegir(x);
      const renombrar = () => { const c = document.createElement("input"); c.type = "text"; c.maxLength = 30; c.value = x.nombre || T(o.titulo(x)); c.setAttribute("aria-label", T("Nombre de la capa")); const fin = guarda => { c.onblur = null; if (guarda) o.cambiar(x, {nombre: c.value.trim() === T(o.titulo(x)) ? "" : c.value.trim()}); else o.elegir(x, true); }; c.onkeydown = ev => { ev.stopPropagation(); if (ev.key === "Enter") fin(true); if (ev.key === "Escape") fin(false); }; c.onblur = () => fin(true); f.replaceChildren(c); c.focus(); c.select(); };
      mandos.className = "capaMandos"; mandos.append(mando(x.oculto ? "oculta" : "ver", x.oculto ? "Enseñar" : "Esconder", () => o.cambiar(x, {oculto: !x.oculto}), !!x.oculto), mando(x.fijo ? "fija" : "suelta", x.fijo ? "Soltar" : "Fijar, para no moverla sin querer", () => o.cambiar(x, {fijo: !x.fijo}), !!x.fijo));
      if (activa) { const mas = document.createElement("div"), arriba = mando("sube", "Poner por encima", () => o.colocar(x, i + 1)), abajo = mando("baja", "Poner por debajo", () => o.colocar(x, i - 1)); arriba.disabled = i === n - 1; abajo.disabled = !i; mas.className = "capaMandos mas"; mas.append(arriba, abajo, mando("copia", "Duplicar", () => o.duplicar(x)), mando("quita", "Quitar", () => o.quitar(x))); f.append(cual, mandos, mas); } else f.append(cual, mandos);
      f.ondragstart = ev => { lleva = {caja, x}; ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", x.id); f.classList.add("enMano"); }; f.ondragend = () => { lleva = null; caja.querySelectorAll(".capa").forEach(c => c.classList.remove("enMano", "aqui")); };
      f.ondragover = ev => { if (lleva?.caja !== caja || lleva.x === x) return; ev.preventDefault(); f.classList.add("aqui"); }; f.ondragleave = () => f.classList.remove("aqui"); f.ondrop = ev => { if (lleva?.caja !== caja) return; ev.preventDefault(); ev.stopPropagation(); o.colocar(lleva.x, i); }; return f;
    }).reverse());
  }
  /** Cambia de sitio dentro de la lista. */
  const recolocar = (l, x, a) => { const de = l.indexOf(x); if (de < 0) return; l.splice(de, 1); l.splice(Math.max(0, Math.min(l.length, a)), 0, x); };
  return {pintar, recolocar, icono};
})();

const MisFotos = (() => {
  let lista = null, al = null; const cab = {headers: {"X-Token": TOKEN}}, vistas = new Map();
  const pedir = async datos => { const r = await (await enviar("/api/equipo", datos)).json(); if (r.error) throw Error(r.error); return r; };
  const vista = async id => { if (!vistas.has(id)) vistas.set(id, fetch("/api/imagen?id=" + id, cab).then(r => r.ok ? r.blob() : null).then(b => b && URL.createObjectURL(b))); return vistas.get(id); };
  function pintar() {
    $("fotosVacio").hidden = !!lista.length; poner("fotosCuantas", lista.length ? `${lista.length} guardadas en este PC` : " ");
    $("fotosLista").replaceChildren(...lista.map(f => {
      const c = document.createElement("div"), b = document.createElement("button"), i = document.createElement("img"), n = document.createElement("span"), q = document.createElement("button"); c.className = "miFoto"; b.type = q.type = "button"; b.className = "miFotoPoner"; i.alt = ""; vista(f.id).then(u => { if (u) i.src = u; }); n.textContent = f.nombre || T("Sin nombre"); b.append(i, n); b.onclick = () => { $("fotos").close(); al?.(f.id, f.nombre); };
      q.className = "miFotoQuitar"; q.textContent = "×"; q.title = T("Quitar de mis fotos"); q.setAttribute("aria-label", `${T("Quitar de mis fotos")}: ${n.textContent}`); q.onclick = async () => { lista = (await pedir({olvidar_foto: f.id})).fotos; pintar(); }; c.append(b, q); return c; }));
  }
  /** Se elige una guardada o se añaden más. Con una sola nueva, se pone ya. */
  async function abrir(hacer) { al = hacer; $("fotosMensaje").textContent = ""; $("fotos").showModal(); try { lista = (await pedir({fotos: true})).fotos; pintar(); } catch (e) { poner("fotosMensaje", e.message); } }
  async function anadir(archivos) {
    const nuevas = []; for (const a of [...archivos].slice(0, 40)) { poner("fotosMensaje", `Guardando ${nuevas.length + 1} de ${Math.min(40, archivos.length)}...`); const id = await Equipo.importar(a, true); if (id) nuevas.push(id); }
    poner("fotosMensaje", nuevas.length < Math.min(40, archivos.length) ? "Alguna no la he podido abrir. Prueba con un PNG o un JPG." : " "); lista = (await pedir({fotos: true})).fotos; pintar(); if (nuevas.length === 1 && archivos.length === 1) { $("fotos").close(); al?.(nuevas[0], lista.find(f => f.id === nuevas[0])?.nombre); }
  }
  addEventListener("DOMContentLoaded", () => {
    const d = $("fotos"), i = $("fotosArchivo"); $("fotosAnadir").onclick = () => i.click(); i.onchange = async () => { await anadir(i.files); i.value = ""; }; $("fotosCerrar").onclick = () => d.close(); d.onclick = ev => { if (ev.target === d) d.close(); };
    d.ondragover = ev => { if ([...ev.dataTransfer.types].includes("Files")) ev.preventDefault(); }; d.ondrop = ev => { ev.preventDefault(); if (ev.dataTransfer.files.length) anadir(ev.dataTransfer.files); };
  });
  return {abrir};
})();
