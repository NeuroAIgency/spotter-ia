// Skins de Assetto Corsa Rally: se pintan sobre la plantilla que trae el juego, el despiece de la carrocería en plano. Cada pieza se colorea de un toque y encima van dorsales, textos y logos.
const Plantilla = (() => {
  const N = 1024, LADO = 4096;
  let coche = null, coches = [], d = null, lineas = null, mapa = null, islas = [], pieza = 0, elegido = null, color = null, zoom = 1, cx = .5, cy = .5, pendiente = false, ocupado = false, turno = 0, verLineas = true;
  const lienzo = (w, h = w) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }, L = () => $("plantillaLienzo"), decir = (t, clase = "nota") => { poner("plantillaMensaje", t || " "); $("plantillaMensaje").className = clase; };
  const boton = (t, al, clase = "boton") => { const b = el("button", t, clase); b.type = "button"; b.onclick = al; return b; };
  const nuevoDiseno = () => ({nombre: "", placas: true, base: Equipo.datos.colores[0], piezas: {}, elementos: []});
  const guardar = () => Equipo.guardarRally(coche, d), cambia = hacer => { hacer(); guardar(); repintar(); };

  // --- las piezas: todo lo que no es fondo, junto por donde se toca -------------------------------------------
  function trocear(imagen) {
    const c = lienzo(N), g = c.getContext("2d", {willReadFrequently: true}); g.imageSmoothingQuality = "high"; g.drawImage(imagen, 0, 0, N, N); const b = g.getImageData(0, 0, N, N), p = b.data, total = N * N, raya = new Uint8Array(total);
    // El fondo puede ser negro, blanco o transparente: es lo que hay en la esquina.
    const [r0, g0, b0, a0] = p, luz = new Uint8ClampedArray(total * 4);
    for (let i = 0; i < total; i++) { const k = i * 4, dif = Math.max(Math.abs(p[k + 3] - a0), a0 > 8 || p[k + 3] > 8 ? Math.max(Math.abs(p[k] - r0), Math.abs(p[k + 1] - g0), Math.abs(p[k + 2] - b0)) * p[k + 3] / 255 : 0); raya[i] = dif > 22 ? 1 : 0; luz[k] = luz[k + 1] = luz[k + 2] = 255; luz[k + 3] = Math.min(255, dif * 1.6); }
    // Desde los bordes hacia dentro: donde llega sin cruzar una línea, es fondo. Las líneas se engordan un punto para que no se cuele por una rendija.
    const muro = new Uint8Array(total); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) if (raya[y * N + x]) for (let j = Math.max(0, y - 1); j <= Math.min(N - 1, y + 1); j++) for (let i = Math.max(0, x - 1); i <= Math.min(N - 1, x + 1); i++) muro[j * N + i] = 1;
    const fuera = new Uint8Array(total), cola = new Int32Array(total); let n = 0; const mete = i => { if (!muro[i] && !fuera[i]) { fuera[i] = 1; cola[n++] = i; } };
    for (let i = 0; i < N; i++) { mete(i); mete((N - 1) * N + i); mete(i * N); mete(i * N + N - 1); }
    for (let k = 0; k < n; k++) { const i = cola[k], x = i % N; if (x) mete(i - 1); if (x < N - 1) mete(i + 1); if (i >= N) mete(i - N); if (i < total - N) mete(i + N); }
    mapa = new Uint16Array(total); islas = [null];
    for (let s = 0; s < total; s++) {
      if (fuera[s] || mapa[s]) continue; const id = islas.length; if (id > 60000) break; n = 0; cola[n++] = s; mapa[s] = id; let x0 = N, x1 = 0, y0 = N, y1 = 0, sx = 0, sy = 0;
      const junta = i => { if (!fuera[i] && !mapa[i]) { mapa[i] = id; cola[n++] = i; } };
      for (let k = 0; k < n; k++) { const i = cola[k], x = i % N, y = (i - x) / N; sx += x; sy += y; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (x) junta(i - 1); if (x < N - 1) junta(i + 1); if (y) junta(i - N); if (y < N - 1) junta(i + N); }
      islas.push({area: n, x0, x1, y0, y1, id: `${Math.round(sx / n / 8)}_${Math.round(sy / n / 8)}`});
    }
    lineas = lienzo(N); lineas.getContext("2d").putImageData(new ImageData(luz, N, N), 0, 0);
  }
  const deIsla = id => islas.find(i => i && i.id === id);
  function mascara(numero) { // esa pieza, con un poco de margen
    const i = islas[numero], m = 3, x0 = Math.max(0, i.x0 - m), y0 = Math.max(0, i.y0 - m), w = Math.min(N, i.x1 + m + 1) - x0, h = Math.min(N, i.y1 + m + 1) - y0, c = lienzo(w, h), g = c.getContext("2d"), b = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (mapa[(y + y0) * N + x + x0] === numero) for (let j = Math.max(0, y - 2); j <= Math.min(h - 1, y + 2); j++) for (let k = Math.max(0, x - 2); k <= Math.min(w - 1, x + 2); k++) { const q = mapa[(j + y0) * N + k + x0]; if (!q || q === numero) b.data[(j * w + k) * 4 + 3] = 255; }
    g.putImageData(b, 0, 0); return {c, x: x0, y: y0, w, h};
  }
  const mascaras = new Map(), deMascara = n => { if (!mascaras.has(n)) mascaras.set(n, mascara(n)); return mascaras.get(n); };

  // --- dibujarla -----------------------------------------------------------------------------------------------
  function componer(lado) {
    const c = lienzo(lado), g = c.getContext("2d", {willReadFrequently: lado === LADO}), k = lado / N; g.fillStyle = d.base; g.fillRect(0, 0, lado, lado);
    Object.entries(d.piezas).forEach(([id, col]) => { const n = islas.indexOf(deIsla(id)); if (n < 1) return; const m = deMascara(n), t = lienzo(m.w, m.h), q = t.getContext("2d"); q.fillStyle = col; q.fillRect(0, 0, m.w, m.h); q.globalCompositeOperation = "destination-in"; q.drawImage(m.c, 0, 0); g.drawImage(t, m.x * k, m.y * k, m.w * k, m.h * k); });
    d.elementos.forEach(x => {
      const i = Equipo.dibujo(x); if (!i) return; const w = x.ancho * lado, h = w * i.height / i.width, pinta = (g, dx, dy) => { g.save(); g.translate(x.x * lado - dx, x.y * lado - dy); g.rotate(x.giro * Math.PI / 180); if (x.espejo) g.scale(-1, 1); g.imageSmoothingQuality = "high"; g.drawImage(i, -w / 2, -h / 2, w, h); g.restore(); };
      const n = x.suelto ? 0 : mapa[Math.min(N - 1, Math.max(0, Math.floor(x.y * N))) * N + Math.min(N - 1, Math.max(0, Math.floor(x.x * N)))]; if (!n) return pinta(g, 0, 0);
      const m = deMascara(n), t = lienzo(Math.ceil(m.w * k), Math.ceil(m.h * k)), q = t.getContext("2d"); pinta(q, m.x * k, m.y * k); q.globalCompositeOperation = "destination-in"; q.drawImage(m.c, 0, 0, t.width, t.height); g.drawImage(t, m.x * k, m.y * k);
    });
    return c;
  }
  const vista = () => { const l = L(), a = Math.min(l.width, l.height) * zoom; return {a, x: l.width / 2 - cx * a, y: l.height / 2 - cy * a}; };
  function repintar() {
    if (pendiente || !mapa || pestana !== "equipo") return; pendiente = true;
    requestAnimationFrame(() => {
      pendiente = false; if (!mapa) return; const l = L(), r = l.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1); if (!r.width) return; l.width = Math.round(r.width * k); l.height = Math.round(r.height * k); const g = l.getContext("2d"), v = vista(); g.clearRect(0, 0, l.width, l.height); g.imageSmoothingQuality = "high"; g.drawImage(componer(2048), v.x, v.y, v.a, v.a);
      if (verLineas) { g.globalAlpha = .38; g.globalCompositeOperation = "difference"; g.drawImage(lineas, v.x, v.y, v.a, v.a); g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; }
      g.strokeStyle = "#ffb000"; g.lineWidth = 2 * k; g.setLineDash([7 * k, 5 * k]); const x = d.elementos.find(x => x.id === elegido);
      if (x) { const i = Equipo.dibujo(x); if (i) { const w = x.ancho * v.a, h = w * i.height / i.width; g.save(); g.translate(v.x + x.x * v.a, v.y + x.y * v.a); g.rotate(x.giro * Math.PI / 180); g.strokeRect(-w / 2, -h / 2, w, h); g.restore(); } }
      else if (pieza) { const i = islas[pieza], q = v.a / N; g.strokeRect(v.x + i.x0 * q, v.y + i.y0 * q, (i.x1 - i.x0 + 1) * q, (i.y1 - i.y0 + 1) * q); }
    });
  }

  // --- los mandos --------------------------------------------------------------------------------------------------
  const campo = (nombre, c) => { const f = el("label", null, "campo"); f.append(el("span", nombre), c); return f; };
  function tira(v, min, max, al) { const i = el("input"); i.type = "range"; i.min = min; i.max = max; i.step = (max - min) / 400; i.value = v; i.oninput = () => cambia(() => al(+i.value)); return i; }
  function tinta(v, al) { const i = el("input"); i.type = "color"; i.value = v; i.oninput = () => cambia(() => al(i.value)); return i; }
  function marca(t, v, al) { const l = el("label", null, "marca"), i = el("input"); i.type = "checkbox"; i.checked = !!v; i.onchange = () => cambia(() => al(i.checked)); l.append(i, T(t)); return l; }
  function mandos() {
    const e = Equipo.datos, x = d.elementos.find(x => x.id === elegido), i = pieza && islas[pieza]; $("plantillaNombre").value = d.nombre; $("plantillaPlacas").checked = d.placas;
    const muestras = el("div", null, "fila"); [...new Set([...e.colores, "#ffffff", "#101418"])].forEach(c => { const b = boton("", () => { color = c; pintarPieza(); }, "tintaRally"); b.style.background = c; b.ariaLabel = T("Color") + " " + c; muestras.append(b); });
    const uno = el("input"); uno.type = "color"; uno.ariaLabel = T("Otro color"); uno.value = color || e.colores[1]; uno.oninput = () => { color = uno.value; pintarPieza(false); }; muestras.append(uno);
    const caja = [el("p", i ? "Elige de qué color va esa pieza." : "Toca una pieza del dibujo para darle color. Sin elegir ninguna, el color es el de todo el coche.", "nota"), muestras, boton("Reparte mis colores", repartir), ...(i && d.piezas[i.id] ? [boton("Quitarle el color", () => { cambia(() => { delete d.piezas[i.id]; }); mandos(); }, "boton fantasma")] : [])];
    $("plantillaColor").replaceChildren(...caja);
    $("plantillaElementos").replaceChildren(...d.elementos.map(y => { const b = boton("", () => { elegido = y.id === elegido ? null : y.id; pieza = 0; mandos(); repintar(); }, "cabeza"); b.append(el("b", y.tipo === "dorsal" ? "Dorsal" : y.tipo === "texto" ? "Texto" : y.tipo === "marca" ? "Logo de Spotter IA" : "Imagen")); b.setAttribute("aria-expanded", y === x); const f = el("div", null, "elemento"); f.append(b); if (y === x) f.append(deElemento(x)); return f; }));
  }
  function deElemento(x) {
    const f = el("div", null, "dentro"); if (x.tipo === "texto") { const t = el("input"); t.type = "text"; t.maxLength = 60; t.value = x.texto; t.oninput = () => cambia(() => { x.texto = t.value; }); f.append(campo("Texto", t)); }
    if (x.tipo !== "imagen") f.append(campo("Color", tinta(x.color, v => { x.color = v; }))); else f.append(marca("Quitar el fondo liso", x.sinFondo, v => { x.sinFondo = v; }));
    f.append(campo("Tamaño", tira(x.ancho, .02, .6, v => { x.ancho = v; })), campo("Giro", tira(x.giro, -180, 180, v => { x.giro = v; })), marca("Del revés", x.espejo, v => { x.espejo = v; }), marca("Que se salga de la pieza", x.suelto, v => { x.suelto = v; }));
    const b = el("div", null, "fila"); b.append(boton("Un cuarto de vuelta", () => { cambia(() => { x.giro = (x.giro + 270) % 360 - 180; }); mandos(); }), boton("Duplicar", () => { cambia(() => { const n = {...x, id: Math.random().toString(36).slice(2, 8), x: Math.min(.97, x.x + .06)}; d.elementos.push(n); elegido = n.id; }); mandos(); }), boton("Quitar", () => { cambia(() => { d.elementos = d.elementos.filter(y => y !== x); elegido = null; }); mandos(); })); f.append(b); return f;
  }
  function pintarPieza(rehacer = true) { cambia(() => { if (pieza) d.piezas[islas[pieza].id] = color; else d.base = color; }); if (rehacer) mandos(); }
  function repartir() { // las piezas grandes, del color principal; las demás, por turnos
    const c = Equipo.datos.colores, orden = islas.slice(1).filter(i => i.area > 250).sort((a, b) => b.area - a.area); cambia(() => { d.base = c[0]; d.piezas = {}; orden.forEach((i, k) => { if (k > 1) d.piezas[i.id] = [c[1], c[0], c[0], c[2]][k % 4]; }); }); mandos();
  }
  function anadir(x) { const libre = pieza ? islas[pieza] : islas.slice(1).sort((a, b) => b.area - a.area)[0], n = {id: Math.random().toString(36).slice(2, 8), x: libre ? (libre.x0 + libre.x1) / 2 / N : .5, y: libre ? (libre.y0 + libre.y1) / 2 / N : .5, ancho: libre ? Math.max(.03, Math.min(.3, (libre.x1 - libre.x0) / N * .5, (libre.y1 - libre.y0) / N * (x.tipo === "dorsal" ? .8 : 2.5))) : .15, giro: 0, letra: "Condensada", color: "#ffffff", color2: "#ffb000", placa: "no", colorPlaca: "#ffffff", ...x}; cambia(() => { d.elementos.push(n); elegido = n.id; pieza = 0; }); mandos(); }

  // --- abrir un coche ---------------------------------------------------------------------------------------------------
  async function abrir(c) {
    const mio = ++turno; coche = c; mapa = null; mascaras.clear(); pieza = 0; elegido = null; zoom = 1; cx = cy = .5; d = {...nuevoDiseno(), ...(Equipo.deRally(c) || {})}; decir("Abriendo la plantilla..."); $("plantillaCrear").disabled = true;
    try {
      const r = await fetch("/api/plantilla?c=" + encodeURIComponent(c), {headers: {"X-Token": TOKEN}}); if (r.status === 404) throw Error("No encuentro la plantilla de este coche en el juego. Las bajadas sí se las puedo poner."); if (!r.ok) throw Error((await r.json()).error); const i = await createImageBitmap(await r.blob(), {premultiplyAlpha: "none"}); if (mio !== turno) return;
      trocear(i); if (islas.length < 2) throw Error("No entiendo la plantilla de este coche."); decir(""); $("plantillaCrear").disabled = false; mandos(); repintar();
    } catch (e) { if (mio === turno) { mapa = null; decir(e.message, "aviso"); L().getContext("2d").clearRect(0, 0, 9999, 9999); $("plantillaColor").replaceChildren(); $("plantillaElementos").replaceChildren(); } }
  }
  async function crear() {
    if (ocupado || !mapa) return; if (!d.nombre.trim()) { decir("Ponle un nombre a la skin.", "aviso"); return $("plantillaNombre").focus(); } ocupado = true; $("plantillaCrear").disabled = true; decir("Creando la skin...");
    try {
      await Equipo.fotosListas(d.elementos); const c = componer(LADO), i = lienzo(48), g = i.getContext("2d"), e = Equipo.datos; g.fillStyle = d.base; g.fillRect(0, 0, 48, 48); g.fillStyle = Object.values(d.piezas)[0] || e.colores[1]; g.beginPath(); g.moveTo(48, 0); g.lineTo(48, 48); g.lineTo(0, 48); g.fill(); g.font = `700 24px ${LETRAS.Condensada}`; g.textAlign = "center"; g.textBaseline = "middle"; g.lineWidth = 4; g.strokeStyle = "#101418"; g.strokeText(e.dorsal || "", 24, 25); g.fillStyle = "#fff"; g.fillText(e.dorsal || "", 24, 25);
      const q = new URLSearchParams({c: coche, n: d.nombre.trim(), l: LADO, p: d.placas ? 1 : 0}), r = await (await fetch("/api/pinturarally?" + q, {method: "POST", headers: {"X-Token": TOKEN, "X-Icono": i.toDataURL("image/png")}, body: c.getContext("2d").getImageData(0, 0, LADO, LADO).data})).json(); if (r.error) throw Error(r.error);
      decir("Creada. Reinicia Assetto Corsa Rally y elígela en el menú del coche. Si solo la has retocado, basta con elegir otra y volver a ella.", "ok");
    } catch (e) { decir("No he podido crearla: " + e.message, "alerta"); } finally { ocupado = false; $("plantillaCrear").disabled = false; }
  }

  // --- con el ratón -------------------------------------------------------------------------------------------------------------
  function raton() {
    const l = L(), en = ev => { const r = l.getBoundingClientRect(), k = l.width / r.width, v = vista(); return [((ev.clientX - r.left) * k - v.x) / v.a, ((ev.clientY - r.top) * k - v.y) / v.a]; }; let lleva = null, mueve = null, movido = false;
    const debajo = ([x, y]) => [...d.elementos].reverse().find(e => { const i = Equipo.dibujo(e); if (!i) return false; const g = -e.giro * Math.PI / 180, a = x - e.x, b = y - e.y, w = e.ancho / 2, h = w * i.height / i.width; return Math.abs(a * Math.cos(g) - b * Math.sin(g)) < w && Math.abs(a * Math.sin(g) + b * Math.cos(g)) < h; });
    l.onpointerdown = ev => { if (!mapa) return; l.setPointerCapture(ev.pointerId); movido = false; const p = en(ev), e = debajo(p); if (e) { lleva = [e, e.x - p[0], e.y - p[1]]; if (elegido !== e.id) { elegido = e.id; pieza = 0; mandos(); repintar(); } } else mueve = [ev.clientX, ev.clientY, cx, cy, p]; };
    l.onpointermove = ev => { if (!mapa) return; if (lleva) { const p = en(ev); movido = true; lleva[0].x = Math.max(0, Math.min(1, p[0] + lleva[1])); lleva[0].y = Math.max(0, Math.min(1, p[1] + lleva[2])); repintar(); } else if (mueve) { const dx = ev.clientX - mueve[0], dy = ev.clientY - mueve[1]; movido = movido || Math.hypot(dx, dy) > 4; if (movido) { const k = l.width / l.getBoundingClientRect().width / vista().a; cx = Math.max(0, Math.min(1, mueve[2] - dx * k)); cy = Math.max(0, Math.min(1, mueve[3] - dy * k)); repintar(); } } };
    l.onpointerup = l.onpointercancel = () => { if (lleva && movido) guardar(); if (mueve && !movido) { const [x, y] = mueve[4], n = x >= 0 && y >= 0 && x < 1 && y < 1 ? mapa[Math.floor(y * N) * N + Math.floor(x * N)] : 0; pieza = n === pieza ? 0 : n; elegido = null; mandos(); repintar(); } lleva = mueve = null; };
    l.addEventListener("wheel", ev => { if (!mapa) return; ev.preventDefault(); const a = en(ev); zoom = Math.max(1, Math.min(8, zoom * Math.exp(-ev.deltaY * .0015))); const b = en(ev); cx = Math.max(0, Math.min(1, cx + a[0] - b[0])); cy = Math.max(0, Math.min(1, cy + a[1] - b[1])); repintar(); }, {passive: false}); addEventListener("resize", repintar);
  }

  function pintar(lista) { // cada medio segundo, con los coches que ha encontrado
    $("plantillaCaja").hidden = !lista || !lista.length; if (!lista || !lista.length || !Equipo.datos) return;
    cambio("plantillaCoche", lista, s => { coches = lista; s.replaceChildren(...lista.map(c => { const o = el("option"); o.textContent = c.nombre.replace(" · AC Rally", ""); o.value = c.id; return o; })); if (coche && coches.some(c => c.id === coche)) s.value = coche; });
    if (!coche) { $("plantillaCoche").value = coches[0].id; abrir(coches[0].id); }
  }
  addEventListener("DOMContentLoaded", () => {
    $("plantillaCoche").onchange = ev => abrir(ev.target.value); $("plantillaNombre").oninput = ev => { d.nombre = ev.target.value; guardar(); }; $("plantillaPlacas").onchange = ev => { d.placas = ev.target.checked; guardar(); }; $("plantillaLineas").onchange = ev => { verLineas = ev.target.checked; repintar(); }; $("plantillaCrear").onclick = crear;
    $("plantillaDorsal").onclick = () => mapa && anadir({tipo: "dorsal", placa: "redonda", color: "#14171c", colorPlaca: "#ffffff"}); $("plantillaTexto").onclick = () => mapa && anadir({tipo: "texto", texto: "Texto"}); $("plantillaMarca").onclick = () => mapa && anadir({tipo: "marca", forma: "completo"}); $("plantillaImagen").onclick = () => mapa && Equipo.pedirImagen(id => anadir({tipo: "imagen", img: id})); raton();
  });
  return {pintar, repintar, get mapa() { return mapa; }, get islas() { return islas; }, get datos() { return d; }};
})();
