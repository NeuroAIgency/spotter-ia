// Skins de Assetto Corsa Rally y de Le Mans Ultimate: se pintan sobre la plantilla que trae el juego, el despiece de la carrocería en plano. Cada pieza se colorea de un toque y encima van dorsales, textos y logos.
const Plantilla = (() => {
  const N = 1024, LADO = 4096, esLmu = () => !!coche && coche.startsWith("lmu:"), ACABADOS = {"": "El de la plantilla", pintura: "Pintura", carbono: "Carbono", uno: "Opción 1", dos: "Opción 2"};
  let coche = null, coches = [], d = null, lineas = null, mapa = null, islas = [], pieza = 0, elegido = null, color = null, zoom = 1, cx = .5, cy = .5, pendiente = false, ocupado = false, turno = 0, verLineas = true, gemelas = new Map(), buscando = 0;
  const lienzo = (w, h = w) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }, L = () => $("plantillaLienzo"), decir = (t, clase = "nota") => { poner("plantillaMensaje", t || " "); $("plantillaMensaje").className = clase; };
  const boton = (t, al, clase = "boton") => { const b = el("button", t, clase); b.type = "button"; b.onclick = al; return b; };
  const nuevoDiseno = () => ({nombre: "", placas: true, simetria: true, parejas: {}, base: Equipo.datos.colores[0], piezas: {}, elementos: []});
  const guardar = () => Equipo.guardarRally(coche, d), cambia = hacer => { hacer(); guardar(); cambiado = true; repintar(); };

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
  // Las de Le Mans Ultimate llegan ya limpias: en el rojo, las líneas; en el verde, dónde hay carrocería, si la plantilla lo dice (lo dice el azul).
  function trocearLmu(imagen) {
    const cuenta = L => { const c = lienzo(L), g = c.getContext("2d", {willReadFrequently: true}); g.imageSmoothingQuality = "high"; g.drawImage(imagen, 0, 0, L, L); const p = g.getImageData(0, 0, L, L).data, raya = new Uint8Array(L * L), dentro = p[2] > 127 ? new Uint8Array(L * L) : null; for (let i = 0, k = 0; i < raya.length; i++, k += 4) { raya[i] = p[k]; if (dentro) dentro[i] = p[k + 1]; } return {...Piezas.separar(raya, dentro, L, N), silueta: !!dentro}; };
    let r = cuenta(imagen.width); if (!r.silueta && (r.cuantas > 1500 || r.cuantas < 5) && imagen.width > 2048) { const s = cuenta(2048); if (r.cuantas < 5 || s.cuantas < r.cuantas) r = s; }
    mapa = r.mapa; islas = [null, ...Array.from({length: r.cuantas}, () => ({area: 0, x0: N, x1: 0, y0: N, y1: 0, sx: 0, sy: 0}))];
    for (let i = 0; i < mapa.length; i++) { const z = islas[mapa[i]]; if (!z) continue; const x = i % N, y = (i - x) / N; z.area++; z.sx += x; z.sy += y; if (x < z.x0) z.x0 = x; if (x > z.x1) z.x1 = x; if (y < z.y0) z.y0 = y; if (y > z.y1) z.y1 = y; }
    const vistas = new Set(); islas.forEach(z => { if (!z) return; z.id = `${Math.round(z.sx / z.area / 8)}_${Math.round(z.sy / z.area / 8)}`; while (vistas.has(z.id)) z.id += "b"; vistas.add(z.id); });
    const c = lienzo(N), g = c.getContext("2d", {willReadFrequently: true}); g.imageSmoothingQuality = "high"; g.drawImage(imagen, 0, 0, N, N); const b = g.getImageData(0, 0, N, N), p = b.data; for (let k = 0; k < p.length; k += 4) { p[k + 3] = Math.min(255, p[k] * 1.5); p[k] = p[k + 1] = p[k + 2] = 255; }
    lineas = lienzo(N); lineas.getContext("2d").putImageData(b, 0, 0); return r;
  }
  // --- cómo se llama cada una ---------------------------------------------------------------------------------
  const NOMBRES = {splitter: "Splitter", parachoques_del: "Parachoques delantero", morro: "Morro", capo: "Capó", aleta_del: "Aleta delantera", banda_parabrisas: "Banda del parabrisas", parabrisas: "Marco del parabrisas", superior: "Capó, techo y maletero", techo: "Techo", cabina: "Cabina", toma: "Toma de aire", puerta: "Puerta", lateral: "Lateral: puerta y aleta trasera", costado: "Costado", faldon: "Faldón", retrovisor: "Retrovisor",
    aleta_tras: "Aleta trasera", motor: "Tapa del motor", maletero: "Maletero", parachoques_tras: "Parachoques trasero", aleta_tiburon: "Aleta de tiburón", aleron: "Alerón", aleron_lado: "Placa del alerón", soporte_aleron: "Soporte del alerón"}, ORDEN = Object.keys(NOMBRES), LADOS = {d: "lado derecho", i: "lado izquierdo"};
  let guia = null, reparto = [], sobre = 0, muneco, cambiado = true;
  const nombreDe = n => { const z = islas[n]; if (!z) return ""; const l = z.nombres || []; if (!l.length) return T("Otra pieza"); const de = new Map(); l.forEach(([k, s]) => de.set(k, (de.get(k) || "") + s)); const lados = new Set([...de.values()].map(s => /d/.test(s) && /i/.test(s) ? "" : s[0] || "")), t = [...de.keys()].sort((a, b) => ORDEN.indexOf(a) - ORDEN.indexOf(b)).map(k => T(NOMBRES[k]));
    return (t.length > 3 ? `${t.slice(0, 3).join(" + ")} +${t.length - 3}` : t.join(" + ")) + (z.numero ? ` ${z.numero}` : "") + (lados.size === 1 && [...lados][0] ? `, ${T(LADOS[[...lados][0]])}` : ""); };
  function nombrar(datos) {
    guia = null; if (!datos?.piezas) return; let bien = 0; const pone = [];
    for (const [k, x, y, l] of datos.piezas) { const px = Math.round(x / 1000 * N), py = Math.round(y / 1000 * N); let n = 0; for (let r = 0; r <= 16 && !n; r += 2) for (let a = 0; a < 12 && !n; a++) n = enPieza((px + r * Math.cos(a * Math.PI / 6)) / N, (py + r * Math.sin(a * Math.PI / 6)) / N); if (n) { bien++; pone.push([n, k, l, px, py]); } }
    // Si muchos nombres caen en el fondo, el despiece no es el que conocemos: mejor ninguno que uno falso.
    if (bien < .6 * datos.piezas.length) return; pone.forEach(([n, k, l, x, y]) => { const z = islas[n]; z.nombres ||= []; if (!z.nombres.some(q => q[0] === k && q[1] === l)) z.nombres.push([k, l, x, y]); }); guia = {cuerpo: datos.cuerpo, frente: datos.frente, bien};
    const con = (k, l) => islas.map((z, n) => n).filter(n => n && islas[n].nombres?.some(q => q[0] === k && q[1] === l)).sort((a, b) => islas[b].area - islas[a].area);
    ORDEN.forEach(k => ["", "d", "i"].forEach(l => con(k, l).forEach((n, j) => { if (j) islas[n].numero = j + 1; })));   // tres costados del mismo lado: 1, 2 y 3, de mayor a menor
    ORDEN.forEach(k => { const D = con(k, "d"), I = con(k, "i"); D.forEach((a, j) => { const b = I[j]; if (!b || a === b || gemelas.get(a)?.[0] === b || (d.parejas || {})[islas[a].id] !== undefined || Math.abs(islas[a].area - islas[b].area) > .15 * islas[a].area) return; const t = datos.frente === "abajo" ? 0 : 1; gemelas.set(a, [b, t]); gemelas.set(b, [a, t]); }); });
  }
  // Si la plantilla trae varias partes en una sola pieza, a cada una le toca lo que tiene más cerca: así un dorsal en la puerta sale en la puerta.
  function trozos(z, n) {
    const l = z.nombres || [], C = l.map(() => l.length > 1 ? [N, N, 0, 0] : [z.x0, z.y0, z.x1, z.y1]);
    if (l.length > 1) for (let y = z.y0; y <= z.y1; y++) for (let x = z.x0; x <= z.x1; x++) { if (mapa[y * N + x] !== n) continue; let j = 0, cerca = Infinity; l.forEach((q, i) => { const e = (q[2] - x) ** 2 + (q[3] - y) ** 2; if (e < cerca) { cerca = e; j = i; } }); const c = C[j]; if (x < c[0]) c[0] = x; if (y < c[1]) c[1] = y; if (x > c[2]) c[2] = x; if (y > c[3]) c[3] = y; }
    return l.flatMap(([clave, lado], i) => C[i][2] < C[i][0] ? [] : [{clave, lado, n, area: z.area, caja: [C[i][0] / N, C[i][1] / N, (C[i][2] + 1) / N, (C[i][3] + 1) / N]}]);
  }
  function pintarGuia() {
    $("plantillaGuia").hidden = !guia; if (!guia) return; if (muneco === undefined) try { muneco = Muneco.montar($("munecoLienzo"), {encima: (k, ev) => encima(reparto[k] || 0, ev, $("munecoLienzo")), tocar: k => { const n = reparto[k]; if (!n) return k && decir("Esa parte no la he reconocido en la plantilla de este coche."); decir(""); elegir(n, false); }}); } catch (e) { console.error(e); muneco = null; }
    $("munecoCaja").hidden = !muneco; if (muneco) { muneco.despiece(mapa, N); reparto = Muneco.repartir(muneco, guia.cuerpo, guia.frente, islas.flatMap((z, n) => z ? trozos(z, n) : [])); }
    const lista = islas.map((z, n) => n).filter(n => n && islas[n].nombres).sort((a, b) => ORDEN.indexOf(islas[a].nombres[0][0]) - ORDEN.indexOf(islas[b].nombres[0][0]) || islas[a].nombres[0][1].localeCompare(islas[b].nombres[0][1]) || (islas[a].numero || 1) - (islas[b].numero || 1));
    $("plantillaPiezas").replaceChildren(...lista.map(n => { const b = boton("", () => elegir(pieza === n ? 0 : n, true), "piezaLmu"); b.textContent = nombreDe(n); b.dataset.n = n; b.onpointerenter = () => encima(n); b.onpointerleave = () => encima(0); return b; })); marcarGuia();
  }
  function marcarGuia() {
    if (!guia) return; document.querySelectorAll(".piezaLmu").forEach(b => b.setAttribute("aria-pressed", +b.dataset.n === pieza)); const g = gemela(pieza)?.[0];
    muneco?.marcar(reparto.flatMap((n, k) => n && (n === pieza || n === sobre) ? [[k, n === pieza ? 1 : .6]] : n && n === g ? [[k, .35]] : []));
  }
  function elegir(n, girar) { pieza = n; elegido = null; mandos(); repintar(); marcarGuia(); if (n && girar && muneco) { const k = reparto.findIndex((q, k) => q === n && Muneco.PANELES[k] === islas[n].nombres?.[0][0]), otra = k > 0 ? k : reparto.indexOf(n); if (otra > 0) muneco.mirar(otra); } }
  function encima(n, ev, donde) {
    if (n !== sobre) { sobre = n; repintar(); marcarGuia(); } const g = $("plantillaGlobo"); if (!n || !ev || !guia) { g.hidden = true; return; } const c = g.parentElement.getBoundingClientRect(); g.hidden = false; g.textContent = nombreDe(n); g.style.left = Math.min(c.width - g.offsetWidth - 6, ev.clientX - c.left + 14) + "px"; g.style.top = ev.clientY - c.top + 14 + "px";
  }
  // --- la simetría: qué pieza es la del otro lado ------------------------------------------------------------
  // Las ocho maneras de colocar una pieza sobre otra: primero las que la voltean, que es como suele venir el otro costado.
  const VUELTAS = [[-1, 0, 0, 1], [1, 0, 0, -1], [0, 1, 1, 0], [0, -1, -1, 0], [1, 0, 0, 1], [-1, 0, 0, -1], [0, -1, 1, 0], [0, 1, -1, 0]], F = 40;
  const lleva = (M, u, v) => [M[0] * (u - .5) + M[1] * (v - .5) + .5, M[2] * (u - .5) + M[3] * (v - .5) + .5];
  function silueta(n) { const i = islas[n], w = i.x1 - i.x0 + 1, h = i.y1 - i.y0 + 1, s = new Uint8Array(F * F); for (let y = 0; y < F; y++) for (let x = 0; x < F; x++) s[y * F + x] = mapa[(i.y0 + Math.floor((y + .5) * h / F)) * N + i.x0 + Math.floor((x + .5) * w / F)] === n ? 1 : 0; return s; }
  function encaja(a, b, M) { let y_ = 0, o = 0; for (let y = 0; y < F; y++) for (let x = 0; x < F; x++) { const [u, v] = lleva(M, (x + .5) / F, (y + .5) / F), p = a[y * F + x], q = b[Math.min(F - 1, Math.floor(v * F)) * F + Math.min(F - 1, Math.floor(u * F))]; y_ += p & q; o += p | q; } return o ? y_ / o : 0; }
  function emparejar() {
    gemelas = new Map(); const buenas = islas.map((i, n) => n).filter(n => n && islas[n].area > 120), s = new Map(buenas.map(n => [n, silueta(n)])), pares = [], medida = n => [islas[n].x1 - islas[n].x0 + 1, islas[n].y1 - islas[n].y0 + 1];
    const parecidas = (a, b) => Math.abs(a - b) <= Math.max(3, .06 * Math.max(a, b));
    buenas.forEach((a, k) => buenas.slice(k + 1).forEach(b => {
      if (Math.abs(islas[a].area - islas[b].area) > .07 * islas[a].area + 6) return; const [w, h] = medida(a), [W, H] = medida(b); let mejor = [0, -1];
      VUELTAS.forEach((M, t) => { if (M[0] ? parecidas(w, W) && parecidas(h, H) : parecidas(w, H) && parecidas(h, W)) { const e = encaja(s.get(a), s.get(b), M); if (e > mejor[0] + .015) mejor = [e, t]; } });
      if (mejor[0] > .9) pares.push([mejor[0], Math.hypot(islas[a].x0 - islas[b].x0, islas[a].y0 - islas[b].y0), a, b, mejor[1]]);
    }));
    // Si hay varias iguales, la que más encaja y, entre las que empatan, la más cercana.
    pares.sort((p, q) => Math.abs(p[0] - q[0]) > .02 ? q[0] - p[0] : p[1] - q[1]).forEach(([, , a, b, t]) => { if (!gemelas.has(a) && !gemelas.has(b)) { gemelas.set(a, [b, t]); gemelas.set(b, [a, inversa(t)]); } });
    // El capó o el techo no tienen pareja: su otro lado es su otra mitad, si está claro por dónde se parten.
    buenas.forEach(n => { if (gemelas.has(n)) return; const x = encaja(s.get(n), s.get(n), VUELTAS[0]), y = encaja(s.get(n), s.get(n), VUELTAS[1]); if (Math.max(x, y) > .93 && Math.abs(x - y) > .03) gemelas.set(n, [n, x > y ? 0 : 1]); });
    Object.entries(d.parejas || {}).forEach(([id, p]) => { const a = islas.indexOf(deIsla(id)), b = p && islas.indexOf(deIsla(p[0])); if (a < 1) return; const antes = gemelas.get(a); if (antes && antes[0] !== a && gemelas.get(antes[0])?.[0] === a) gemelas.delete(antes[0]); if (!p) gemelas.delete(a); else if (b > 0) gemelas.set(a, [b, p[1]]); });
  }
  const inversa = t => { const [a, b, c, e] = VUELTAS[t], k = a * e - b * c, I = [e / k, -b / k, -c / k, a / k]; return VUELTAS.findIndex(M => M.every((v, i) => Math.abs(v - I[i]) < .01)); };
  const gemela = n => d.simetria && n ? gemelas.get(n) : null, enPieza = (x, y) => mapa[Math.min(N - 1, Math.max(0, Math.floor(y * N))) * N + Math.min(N - 1, Math.max(0, Math.floor(x * N)))];
  // Lo mismo, en el otro lado. El sitio y la inclinación se voltean, pero el dibujo no: letras y números se leen igual de bien en los dos.
  function copia(x) {
    const n = enPieza(x.x, x.y), g = gemela(n); if (!g) return null; const [m, t] = g, M = VUELTAS[t], a = islas[n], b = islas[m], [u, v] = lleva(M, (x.x * N - a.x0) / (a.x1 - a.x0 + 1), (x.y * N - a.y0) / (a.y1 - a.y0 + 1)), r = x.giro * Math.PI / 180, sx = Math.sin(r), sy = -Math.cos(r), ux = M[0] * sx + M[1] * sy, uy = M[2] * sx + M[3] * sy;
    const c = {...x, x: (b.x0 + u * (b.x1 - b.x0 + 1)) / N, y: (b.y0 + v * (b.y1 - b.y0 + 1)) / N, giro: Math.round(Math.atan2(ux, -uy) * 18000 / Math.PI) / 100, espejo: x.tipo === "imagen" && x.voltea && M[0] * M[3] - M[1] * M[2] < 0 ? !x.espejo : x.espejo};
    return m === n && Math.hypot(c.x - x.x, c.y - x.y) < x.ancho * .5 ? null : c;   // en el centro del capó ya es simétrico: uno solo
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
    d.elementos.filter(x => !x.oculto).flatMap(x => [copia(x), x]).filter(Boolean).forEach(x => {
      const i = Equipo.dibujo(x); if (!i) return; const w = x.ancho * lado, h = w * i.height / i.width, pinta = (g, dx, dy) => { g.save(); g.translate(x.x * lado - dx, x.y * lado - dy); g.rotate(x.giro * Math.PI / 180); if (x.espejo) g.scale(-1, 1); g.imageSmoothingQuality = "high"; g.drawImage(i, -w / 2, -h / 2, w, h); g.restore(); };
      const n = x.suelto ? 0 : enPieza(x.x, x.y); if (!n) return pinta(g, 0, 0);
      const m = deMascara(n), t = lienzo(Math.ceil(m.w * k), Math.ceil(m.h * k)), q = t.getContext("2d"); pinta(q, m.x * k, m.y * k); q.globalCompositeOperation = "destination-in"; q.drawImage(m.c, 0, 0, t.width, t.height); g.drawImage(t, m.x * k, m.y * k);
    });
    return c;
  }
  const vista = () => { const l = L(), a = Math.min(l.width, l.height) * zoom; return {a, x: l.width / 2 - cx * a, y: l.height / 2 - cy * a}; };
  function repintar() {
    if (pendiente || !mapa || pestana !== "equipo") return; pendiente = true;
    requestAnimationFrame(() => {
      pendiente = false; if (!mapa) return; const l = L(), r = l.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1); if (!r.width) return; l.width = Math.round(r.width * k); l.height = Math.round(r.height * k); const g = l.getContext("2d"), v = vista(); g.clearRect(0, 0, l.width, l.height); g.imageSmoothingQuality = "high"; const hecho = componer(2048); g.drawImage(hecho, v.x, v.y, v.a, v.a); if (guia && muneco && cambiado) { cambiado = false; muneco.pintura(hecho, n => (n && d.piezas[islas[n].id]) || d.base); }
      if (guia) [[pieza, .34], [gemela(pieza)?.[0], .18], [sobre, .26]].forEach(([n, a]) => { if (!n) return; const m = deMascara(n), t = lienzo(m.w, m.h), q = t.getContext("2d"), z = v.a / N; q.drawImage(m.c, 0, 0); q.globalCompositeOperation = "source-in"; q.fillStyle = "#ffb000"; q.fillRect(0, 0, m.w, m.h); g.globalAlpha = a; g.drawImage(t, v.x + m.x * z, v.y + m.y * z, m.w * z, m.h * z); g.globalAlpha = 1; });
      if (verLineas) { g.globalAlpha = .38; g.globalCompositeOperation = "difference"; g.drawImage(lineas, v.x, v.y, v.a, v.a); g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; }
      g.strokeStyle = "#ffb000"; g.lineWidth = 2 * k; g.setLineDash([7 * k, 5 * k]); const x = d.elementos.find(x => x.id === elegido);
      if (x) [x, copia(x)].filter(Boolean).forEach((x, k_) => { if (k_) g.globalAlpha = .55; const i = Equipo.dibujo(x); if (i) { const w = x.ancho * v.a, h = w * i.height / i.width; g.save(); g.translate(v.x + x.x * v.a, v.y + x.y * v.a); g.rotate(x.giro * Math.PI / 180); g.strokeRect(-w / 2, -h / 2, w, h); g.restore(); } g.globalAlpha = 1; });
      else if (pieza) [pieza, gemela(pieza)?.[0]].filter((n, k, l) => n && l.indexOf(n) === k).forEach((n, k_) => { const i = islas[n], q = v.a / N; g.globalAlpha = k_ ? .55 : 1; g.strokeRect(v.x + i.x0 * q, v.y + i.y0 * q, (i.x1 - i.x0 + 1) * q, (i.y1 - i.y0 + 1) * q); g.globalAlpha = 1; });
    });
  }

  // --- los mandos --------------------------------------------------------------------------------------------------
  const campo = (nombre, c) => { const f = el("label", null, "campo"); f.append(el("span", nombre), c); return f; };
  function tira(v, min, max, al) { const i = el("input"); i.type = "range"; i.min = min; i.max = max; i.step = (max - min) / 400; i.value = v; i.oninput = () => cambia(() => al(+i.value)); return i; }
  function tinta(v, al) { const i = el("input"); i.type = "color"; i.value = v; i.oninput = () => cambia(() => al(i.value)); return i; }
  function marca(t, v, al) { const l = el("label", null, "marca"), i = el("input"); i.type = "checkbox"; i.checked = !!v; i.onchange = () => cambia(() => al(i.checked)); l.append(i, T(t)); return l; }
  function mandos() {
    const e = Equipo.datos, x = d.elementos.find(x => x.id === elegido), i = pieza && islas[pieza]; $("plantillaNombre").value = d.nombre; $("plantillaPlacas").checked = d.placas; $("plantillaSimetria").checked = !!d.simetria;
    const muestras = el("div", null, "fila"); [...new Set([...e.colores, "#ffffff", "#101418"])].forEach(c => { const b = boton("", () => { color = c; pintarPieza(); }, "tintaRally"); b.style.background = c; b.ariaLabel = T("Color") + " " + c; muestras.append(b); });
    const uno = el("input"); uno.type = "color"; uno.ariaLabel = T("Otro color"); uno.value = color || e.colores[1]; uno.oninput = () => { color = uno.value; pintarPieza(false); }; muestras.append(uno);
    const caja = [...(i && guia ? [Object.assign(el("p", null, "medio"), {textContent: nombreDe(pieza)})] : []), el("p", i ? "Elige de qué color va esa pieza." : "Toca una pieza del dibujo para darle color. Sin elegir ninguna, el color es el de todo el coche.", "nota"), muestras, boton("Reparte mis colores", repartir), ...(i && d.piezas[i.id] ? [boton("Quitarle el color", () => { cambia(() => { delete d.piezas[i.id]; const g = gemela(pieza); if (g) delete d.piezas[islas[g[0]].id]; }); mandos(); }, "boton fantasma")] : []), ...(i && d.simetria ? [dePareja(i)] : []), ...(i && esLmu() ? [campo("Acabado", deAcabado(i)), el("p", "Si es cromo, mate o vinilo, se elige en el juego para cada opción.", "nota")] : [])];
    $("plantillaColor").replaceChildren(...caja);
    $("plantillaElementos").replaceChildren(...(x ? [deElemento(x)] : [el("p", d.elementos.length ? "Toca una en el dibujo o en la lista de la derecha para cambiarla." : "Añade algo y arrástralo por el dibujo.", "nota")])); capas();
  }
  const titulo = y => y.tipo === "dorsal" ? "Dorsal" : y.tipo === "texto" ? y.texto || "Texto" : y.tipo === "marca" ? "Logo de Spotter IA" : "Imagen";
  function capas() {
    if (!d || !mapa) return $("plantillaCapas").replaceChildren(); const y = hacer => { cambia(hacer); mandos(); };
    Capas.pintar($("plantillaCapas"), d.elementos, {elegido, titulo, dibujo: Equipo.dibujo, sitio: x => d.simetria && gemela(enPieza(x.x, x.y)) ? T("los dos lados") : "", elegir: (x, seguir) => { elegido = elegido === x.id && !seguir ? null : x.id; pieza = 0; mandos(); repintar(); }, cambiar: (x, c) => y(() => Object.assign(x, c)), colocar: (x, a) => y(() => Capas.recolocar(d.elementos, x, a)),
      duplicar: x => y(() => { const n = {...x, id: Math.random().toString(36).slice(2, 8), x: Math.min(.97, x.x + .06)}; d.elementos.splice(d.elementos.indexOf(x) + 1, 0, n); elegido = n.id; }), quitar: x => y(() => { d.elementos = d.elementos.filter(z => z !== x); elegido = null; })});
  }
  function deAcabado(i) { const s = el("select"); Object.entries(ACABADOS).forEach(([k, n]) => { const o = el("option", n); o.value = k; s.append(o); }); s.value = d.acabados?.[i.id] || ""; s.onchange = () => cambia(() => { d.acabados ||= {}; const g = gemela(pieza); for (const id of [i.id, g && islas[g[0]].id]) if (id) { if (s.value) d.acabados[id] = s.value; else delete d.acabados[id]; } }); return s; }
  /** El acabado de cada pieza viaja en la transparencia de la pintura: 255, el de la plantilla; por debajo, cada uno de los elegidos. */
  function conAcabados(datos) {
    const orden = ["pintura", "carbono", "uno", "dos"], de = new Uint8Array(islas.length).fill(255); let hay = false; Object.entries(d.acabados || {}).forEach(([id, a]) => { const n = islas.indexOf(deIsla(id)); if (n > 0 && orden.includes(a)) { de[n] = 254 - orden.indexOf(a); hay = true; } });
    for (let y = 0, k = 3; y < LADO; y++) { const f = (y >> 2) * N; for (let x = 0; x < LADO; x++, k += 4) datos[k] = hay ? de[mapa[f + (x >> 2)]] : 255; } return datos;
  }
  // Por si no ha acertado con la pareja: se le enseña cuál es, o que esa pieza va sola.
  function dePareja(i) {
    const f = el("div", null, "fila"), g = gemelas.get(pieza), propia = g && g[0] === pieza, fijar = p => { (d.parejas = d.parejas || {})[i.id] = p; if (p) { const o = islas.indexOf(deIsla(p[0])); if (o !== pieza) d.parejas[p[0]] = [i.id, inversa(p[1])]; } emparejar(); guardar(); mandos(); repintar(); };
    f.append(el("p", buscando ? "Toca ahora la pieza del otro lado." : !g ? "No sé cuál es su pareja." : propia ? "Su otro lado es su otra mitad." : "También se pinta su pareja, la marcada más suave.", "nota"), boton(buscando ? "Cancelar" : "Elegir su pareja", () => { buscando = buscando ? 0 : pieza; mandos(); }));
    if (g) f.append(boton("Girar la copia", () => fijar([islas[g[0]].id, (g[1] + 1) % VUELTAS.length])), boton("Que vaya sola", () => fijar(null))); f.fijar = fijar; return f;
  }
  function deElemento(x) {
    const f = el("div", null, "dentro"); if (x.tipo === "texto") { const t = el("input"); t.type = "text"; t.maxLength = 60; t.value = x.texto; t.oninput = () => cambia(() => { x.texto = t.value; }); f.append(campo("Texto", t)); }
    if (x.tipo !== "imagen") f.append(campo("Color", tinta(x.color, v => { x.color = v; }))); else f.append(marca("Quitar el fondo liso", x.sinFondo, v => { x.sinFondo = v; }), ...(d.simetria ? [marca("Darle la vuelta en el otro lado (si no lleva letras)", x.voltea, v => { x.voltea = v; })] : []));
    f.append(campo("Tamaño", tira(x.ancho, .02, .6, v => { x.ancho = v; })), campo("Giro", tira(x.giro, -180, 180, v => { x.giro = v; })), marca("Del revés", x.espejo, v => { x.espejo = v; }), marca("Que se salga de la pieza", x.suelto, v => { x.suelto = v; }));
    const b = el("div", null, "fila"); b.append(boton("Un cuarto de vuelta", () => { cambia(() => { x.giro = (x.giro + 270) % 360 - 180; }); mandos(); }), boton("Duplicar", () => { cambia(() => { const n = {...x, id: Math.random().toString(36).slice(2, 8), x: Math.min(.97, x.x + .06)}; d.elementos.push(n); elegido = n.id; }); mandos(); }), boton("Quitar", () => { cambia(() => { d.elementos = d.elementos.filter(y => y !== x); elegido = null; }); mandos(); })); f.append(b); return f;
  }
  function pintarPieza(rehacer = true) { cambia(() => { if (pieza) { d.piezas[islas[pieza].id] = color; const g = gemela(pieza); if (g) d.piezas[islas[g[0]].id] = color; } else d.base = color; }); if (rehacer) mandos(); }
  function repartir() { // las piezas grandes, del color principal; las demás, por turnos
    const c = Equipo.datos.colores, orden = islas.slice(1).filter(i => i.area > 250).sort((a, b) => b.area - a.area); cambia(() => { d.base = c[0]; d.piezas = {}; const hechas = new Set(); let k = 0; orden.forEach(i => { const n = islas.indexOf(i); if (hechas.has(n)) return; const o = gemela(n)?.[0] || n; hechas.add(n).add(o); if (k > (o === n ? 1 : 0)) [n, o].forEach(m => { d.piezas[islas[m].id] = [c[1], c[0], c[0], c[2]][k % 4]; }); k++; }); }); mandos();
  }
  function anadir(x) { const libre = pieza ? islas[pieza] : islas.slice(1).sort((a, b) => b.area - a.area)[0], n = {id: Math.random().toString(36).slice(2, 8), x: libre ? (libre.x0 + libre.x1) / 2 / N : .5, y: libre ? (libre.y0 + libre.y1) / 2 / N : .5, ancho: libre ? Math.max(.03, Math.min(.3, (libre.x1 - libre.x0) / N * .5, (libre.y1 - libre.y0) / N * (x.tipo === "dorsal" ? .8 : 2.5))) : .15, giro: 0, letra: "Condensada", color: "#ffffff", color2: "#ffb000", placa: "no", colorPlaca: "#ffffff", ...x}; cambia(() => { d.elementos.push(n); elegido = n.id; pieza = 0; }); mandos(); }

  // --- abrir un coche ---------------------------------------------------------------------------------------------------
  async function abrir(c) {
    const mio = ++turno; coche = c; mapa = null; guia = null; sobre = 0; $("plantillaGuia").hidden = true; mascaras.clear(); pieza = 0; elegido = null; zoom = 1; cx = cy = .5; d = {...nuevoDiseno(), ...(Equipo.deRally(c) ? {simetria: false, ...Equipo.deRally(c)} : {})}; buscando = 0; decir(esLmu() ? "Abriendo la plantilla. La primera vez de cada coche tarda unos segundos..." : "Abriendo la plantilla..."); $("plantillaPlacasTexto").textContent = T(esLmu() ? "Conservar el carbono y las placas de la plantilla" : "Que el juego añada sus placas y dorsales"); $("plantillaCrear").disabled = true;
    try {
      const r = await fetch("/api/plantilla?c=" + encodeURIComponent(c), {headers: {"X-Token": TOKEN}}); if (r.status === 404) throw Error("No encuentro la plantilla de este coche en el juego. Las bajadas sí se las puedo poner."); if (!r.ok) throw Error((await r.json()).error); const i = await createImageBitmap(await r.blob(), {premultiplyAlpha: "none"}); if (mio !== turno) return;
      const partes = esLmu() ? trocearLmu(i) : trocear(i); if (islas.length < 2) throw Error("No entiendo la plantilla de este coche."); emparejar(); decir(""); guia = null;
      if (partes) { const p = await (await fetch("/api/piezas?c=" + encodeURIComponent(c), {headers: {"X-Token": TOKEN}})).json().catch(() => ({})); if (mio !== turno) return; nombrar(p); if (!guia) decir("Aún no conozco los nombres de las piezas de este coche. Puedes pintarlas igual."); fetch(`/api/piezas?c=${encodeURIComponent(c)}&v=${partes.cuantas}&b=${guia ? guia.bien : 0}&s=${partes.silueta ? 1 : 0}`, {headers: {"X-Token": TOKEN}}).catch(() => {}); }
      cambiado = true; pintarGuia(); $("plantillaCrear").disabled = false; mandos(); repintar();
    } catch (e) { if (mio === turno) { mapa = null; decir(e.message, "aviso"); L().getContext("2d").clearRect(0, 0, 9999, 9999); $("plantillaColor").replaceChildren(); $("plantillaElementos").replaceChildren(); capas(); } }
  }
  async function crear() {
    if (ocupado || !mapa) return; if (!d.nombre.trim()) { decir("Ponle un nombre a la skin.", "aviso"); return $("plantillaNombre").focus(); } ocupado = true; $("plantillaCrear").disabled = true; decir("Creando la skin...");
    try {
      await Equipo.fotosListas(d.elementos); const c = componer(LADO), i = lienzo(48), g = i.getContext("2d"), e = Equipo.datos; g.fillStyle = d.base; g.fillRect(0, 0, 48, 48); g.fillStyle = Object.values(d.piezas)[0] || e.colores[1]; g.beginPath(); g.moveTo(48, 0); g.lineTo(48, 48); g.lineTo(0, 48); g.fill(); g.font = `700 24px ${LETRAS.Condensada}`; g.textAlign = "center"; g.textBaseline = "middle"; g.lineWidth = 4; g.strokeStyle = "#101418"; g.strokeText(e.dorsal || "", 24, 25); g.fillStyle = "#fff"; g.fillText(e.dorsal || "", 24, 25);
      const q = new URLSearchParams({c: coche, n: d.nombre.trim(), l: LADO, p: d.placas ? 1 : 0}), r = await (await fetch("/api/pinturarally?" + q, {method: "POST", headers: {"X-Token": TOKEN, "X-Icono": i.toDataURL("image/png")}, body: esLmu() ? conAcabados(c.getContext("2d").getImageData(0, 0, LADO, LADO).data) : c.getContext("2d").getImageData(0, 0, LADO, LADO).data})).json(); if (r.error) throw Error(r.error);
      decir(esLmu() ? "Creada. En Le Mans Ultimate, entra en el showroom con este coche y pulsa Reload. Solo hay un hueco: la próxima que crees ocupa el sitio de esta." : "Creada. Reinicia Assetto Corsa Rally y elígela en el menú del coche. Si solo la has retocado, basta con elegir otra y volver a ella.", "ok");
    } catch (e) { decir("No he podido crearla: " + e.message, "alerta"); } finally { ocupado = false; $("plantillaCrear").disabled = false; }
  }

  // --- con el ratón -------------------------------------------------------------------------------------------------------------
  function raton() {
    const l = L(), en = ev => { const r = l.getBoundingClientRect(), k = l.width / r.width, v = vista(); return [((ev.clientX - r.left) * k - v.x) / v.a, ((ev.clientY - r.top) * k - v.y) / v.a]; }; let lleva_ = null, mueve = null, movido = false;
    const toca = ([x, y], e) => { const i = Equipo.dibujo(e); if (!i) return false; const g = -e.giro * Math.PI / 180, a = x - e.x, b = y - e.y, w = e.ancho / 2, h = w * i.height / i.width; return Math.abs(a * Math.cos(g) - b * Math.sin(g)) < w && Math.abs(a * Math.sin(g) + b * Math.cos(g)) < h; };
    // Si coge la copia, pasa a ser ella la que manda: así se puede retocar desde cualquiera de los dos lados.
    const debajo = p => { for (const e of d.elementos.filter(e => !e.oculto && !e.fijo).reverse()) { if (toca(p, e)) return e; const c = copia(e); if (c && toca(p, c)) return Object.assign(e, {x: c.x, y: c.y, giro: c.giro, espejo: c.espejo}); } };
    l.onpointerdown = ev => { if (!mapa) return; l.setPointerCapture(ev.pointerId); movido = false; const p = en(ev), e = debajo(p); if (e) { lleva_ = [e, e.x - p[0], e.y - p[1]]; if (elegido !== e.id) { elegido = e.id; pieza = 0; mandos(); repintar(); } } else mueve = [ev.clientX, ev.clientY, cx, cy, p]; };
    l.onpointerleave = () => encima(0); l.onpointermove = ev => { if (!mapa) return; if (!lleva_ && !mueve && guia) { const [x, y] = en(ev); encima(x >= 0 && y >= 0 && x < 1 && y < 1 ? enPieza(x, y) : 0, ev); } if (lleva_) { const p = en(ev); movido = true; lleva_[0].x = Math.max(0, Math.min(1, p[0] + lleva_[1])); lleva_[0].y = Math.max(0, Math.min(1, p[1] + lleva_[2])); cambiado = true; repintar(); } else if (mueve) { const dx = ev.clientX - mueve[0], dy = ev.clientY - mueve[1]; movido = movido || Math.hypot(dx, dy) > 4; if (movido) { const k = l.width / l.getBoundingClientRect().width / vista().a; cx = Math.max(0, Math.min(1, mueve[2] - dx * k)); cy = Math.max(0, Math.min(1, mueve[3] - dy * k)); repintar(); } } };
    l.onpointerup = l.onpointercancel = () => { if (lleva_ && movido) guardar(); if (mueve && !movido) { const [x, y] = mueve[4], n = x >= 0 && y >= 0 && x < 1 && y < 1 ? mapa[Math.floor(y * N) * N + Math.floor(x * N)] : 0; if (buscando && n) { const de = buscando; buscando = 0; pieza = de; if (n !== de) { const a = silueta(de), b = silueta(n); let t = [0, 0]; VUELTAS.forEach((M, k) => { const e = encaja(a, b, M); if (e > t[0] + .015) t = [e, k]; }); dePareja(islas[de]).fijar([islas[n].id, t[1]]); } else { mandos(); repintar(); } lleva_ = mueve = null; return; } elegir(n === pieza ? 0 : n, true); } lleva_ = mueve = null; };
    l.addEventListener("wheel", ev => { if (!mapa) return; ev.preventDefault(); const a = en(ev); zoom = Math.max(1, Math.min(8, zoom * Math.exp(-ev.deltaY * .0015))); const b = en(ev); cx = Math.max(0, Math.min(1, cx + a[0] - b[0])); cy = Math.max(0, Math.min(1, cy + a[1] - b[1])); repintar(); }, {passive: false}); addEventListener("resize", repintar);
  }

  function pintar(lista) { // cada medio segundo, con los coches que ha encontrado
    $("plantillaCaja").hidden = !lista || !lista.length; if (!lista || !lista.length || !Equipo.datos) return;
    cambio("plantillaCoche", lista, s => { coches = lista; const grupos = {}; lista.forEach(c => { const g = c.juego === "lmu" ? `Le Mans Ultimate · ${T(c.clase)}` : "Assetto Corsa Rally", o = document.createElement("option"); o.textContent = c.nombre.replace(" · AC Rally", ""); o.value = c.id; (grupos[g] ||= []).push(o); }); s.replaceChildren(...Object.entries(grupos).map(([n, l]) => { const g = document.createElement("optgroup"); g.label = n; g.append(...l); return g; })); if (coche && coches.some(c => c.id === coche)) s.value = coche; });
    if (!coche) { $("plantillaCoche").value = coches[0].id; abrir(coches[0].id); }
  }
  addEventListener("DOMContentLoaded", () => {
    $("plantillaCoche").onchange = ev => abrir(ev.target.value); $("plantillaNombre").oninput = ev => { d.nombre = ev.target.value; guardar(); }; $("plantillaPlacas").onchange = ev => { d.placas = ev.target.checked; guardar(); }; $("plantillaSimetria").onchange = ev => { d.simetria = ev.target.checked; guardar(); mandos(); repintar(); }; $("plantillaLineas").onchange = ev => { verLineas = ev.target.checked; repintar(); }; $("plantillaCrear").onclick = crear;
    $("plantillaDorsal").onclick = () => mapa && anadir({tipo: "dorsal", placa: "redonda", color: "#14171c", colorPlaca: "#ffffff"}); $("plantillaTexto").onclick = () => mapa && anadir({tipo: "texto", texto: "Texto"}); $("plantillaMarca").onclick = () => mapa && anadir({tipo: "marca", forma: "completo"}); $("plantillaImagen").onclick = () => mapa && Equipo.pedirImagen((id, nombre) => anadir({tipo: "imagen", img: id, ...(nombre ? {nombre: nombre.slice(0, 30)} : {})})); raton();
  });
  return {pintar, repintar, capas, get mapa() { return mapa; }, get islas() { return islas; }, get gemelas() { return gemelas; }, copia, componer, get datos() { return d; }, get guia() { return guia; }, nombreDe, elegir, get muneco() { return muneco; }, get reparto() { return reparto; }};
})();
