// Pestaña Equipo: se diseña una vez, se ve en 3D sobre el coche de verdad y se crea dentro de Assetto Corsa. Pinta pintor.js.
const LETRAS = {"Condensada": '"Bahnschrift Condensed","Bahnschrift","DIN Condensed","Arial Narrow",sans-serif', "Gruesa": '"Arial Black","Helvetica Neue",sans-serif', "Cartel": 'Impact,Haettenschweiler,"Arial Narrow Bold",sans-serif',
  "Digital": 'Consolas,Menlo,monospace', "A mano": '"Segoe Script","Brush Script MT",cursive', "Clásica": 'Georgia,"Times New Roman",serif'};
const PALETAS = [["#d7263d", "#f4f1ea", "#14171c", "#ffb000"], ["#0b5fff", "#ffffff", "#ff5a1f", "#0a1f44"], ["#101418", "#ffb000", "#f4f1ea", "#3a424c"], ["#0f7b5f", "#f2e8cf", "#e4572e", "#0a3d30"], ["#f4f1ea", "#1d2a6b", "#e3122b", "#b9c2d0"], ["#5b2a86", "#19d3c5", "#ffffff", "#2a1240"], ["#ff7a00", "#0c2340", "#7fd4ff", "#ffffff"], ["#8bd3e6", "#ff6a13", "#0c2340", "#ffffff"]];
const DE_SERIE = () => ({nombre: "", piloto: "", dorsal: "7", colores: [...PALETAS[0]], diseno: "diagonal", pos: .58, incl: .55, tam: .3, trama: "ninguna", zona: 0, fino: .45, fuerza: .5, sombras: true, simetria: true, foto: null, fotoTrama: null, calidad: 4096, coches: {},
  elementos: [{id: "a", tipo: "dorsal", lado: "costado", ancla: "puerta", x: 0, y: .48, z: .4, ancho: .165, giro: 0, letra: "Condensada", color: "#14171c", placa: "redonda", colorPlaca: "#ffffff"},
    {id: "b", tipo: "dorsal", lado: "arriba", ancla: "techo", x: .5, y: 1, z: .5, ancho: .2, giro: 0, letra: "Condensada", color: "#14171c", placa: "redonda", colorPlaca: "#ffffff"},
    {id: "c", tipo: "texto", texto: "{equipo}", lado: "arriba", ancla: "capo", x: .5, y: .6, z: .5, ancho: .3, giro: 0, letra: "Condensada", color: "#ffffff", placa: "no", colorPlaca: "#000000"},
    {id: "d", tipo: "texto", texto: "{equipo}", lado: "costado", ancla: "puerta", x: 0, y: .18, z: .45, ancho: .42, giro: 0, letra: "Condensada", color: "#ffffff", placa: "no", colorPlaca: "#000000"}]});

const Equipo = (() => {
  let e = null, todo = null, info = null, coche = null, pintor = null, elegido = null, ocupado = false, cargando = 0, cargado = null, guardarLuego = 0, repintarLuego = 0, historia = [], ultimaFoto = 0, sobra = 0, sitioRayo = new Map(), pendiente = false;
  const fotos = new Map(), cab = {headers: {"X-Token": TOKEN}}, api = async (ruta, datos) => { const r = await (await enviar(ruta, datos)).json(); if (r.error) throw Error(r.error); return r; };
  const traer = async ruta => { const r = await fetch(ruta, cab); if (r.status === 404) return null; if (!r.ok) throw Error((await r.json().catch(() => ({}))).error || "no llega"); return r.arrayBuffer(); }, codigo = encodeURIComponent;
  const leerDe = c => (textura, skin) => traer(`/api/textura?c=${codigo(c)}&n=${codigo(textura)}&s=${codigo(skin)}`), decir = (t, clase) => { poner("equipoMensaje", t || " "); $("equipoMensaje").className = clase || "nota"; };
  const delCoche = c => e.coches[c] || (e.coches[c] = {piezas: {}, sitios: {}});

  // --- imágenes, textos y dorsales ------------------------------------------------------------
  function foto(id) {
    // Devuelve la imagen si ya está; si no, la pide y se vuelve a pintar al llegar.
    if (!id) return null; let f = fotos.get(id); if (f) return f.lista ? f.imagen : null; f = {lista: false}; fotos.set(id, f);
    f.promesa = traer("/api/imagen?id=" + id).then(b => b && createImageBitmap(new Blob([b]))).then(i => { f.imagen = i; f.lista = !!i; if (i) { repintar(); Plantilla.repintar(); if (pestana === "equipo" && e) { capas(); Plantilla.capas(); } } }).catch(() => fotos.delete(id)); return null;
  }
  const lienzo = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
  const palabras = t => (t || "").replaceAll("{equipo}", e.nombre || T("TU EQUIPO")).replaceAll("{piloto}", e.piloto || T("PILOTO")).replaceAll("{dorsal}", e.dorsal || "7");
  function dibujo(x) {
    let c;
    if (x.tipo === "imagen") {
      const i = foto(x.img); if (!i) return null; c = lienzo(i.width, i.height); const g = c.getContext("2d", {willReadFrequently: true}); g.drawImage(i, 0, 0);
      if (x.sinFondo) {
        // Se quita el color de las esquinas, pero solo lo que toca el borde: el blanco de dentro del logo se queda.
        const d = g.getImageData(0, 0, c.width, c.height), b = d.data, w = c.width, h = c.height, ref = [b[0], b[1], b[2]], visto = new Uint8Array(w * h), cola = []; const lejos = k => Math.abs(b[k * 4] - ref[0]) + Math.abs(b[k * 4 + 1] - ref[1]) + Math.abs(b[k * 4 + 2] - ref[2]);
        const mete = k => { if (!visto[k] && lejos(k) < 90) { visto[k] = 1; cola.push(k); } }; for (let i = 0; i < w; i++) { mete(i); mete((h - 1) * w + i); } for (let i = 0; i < h; i++) { mete(i * w); mete(i * w + w - 1); }
        while (cola.length) { const k = cola.pop(), px = k % w; b[k * 4 + 3] = 0; if (px) mete(k - 1); if (px < w - 1) mete(k + 1); if (k >= w) mete(k - w); if (k < w * (h - 1)) mete(k + w); } g.putImageData(d, 0, 0);
      }
      if (x.tinte) { g.globalCompositeOperation = "source-in"; g.fillStyle = x.tinte; g.fillRect(0, 0, c.width, c.height); }
    } else if (x.tipo === "qr") {
      const m = codigoQR(palabras(x.texto) || " "); if (!m) return null; const k = 16, L = m.length + 8; c = lienzo(L * k, L * k); const g = c.getContext("2d"); g.fillStyle = x.colorPlaca; g.beginPath(); g.roundRect(0, 0, L * k, L * k, k * 1.6); g.fill(); g.fillStyle = x.color; m.forEach((f, i) => f.forEach((v, j) => v && g.fillRect((j + 4) * k, (i + 4) * k, k, k)));
    } else if (x.tipo === "marca") {
      const S = x.forma !== "letras", T = x.forma !== "simbolo", k = 3.2, borde = x.borde ? 5 : 0, W = (S ? (T ? MARCA.separa : MARCA.ancho) : -4) + (T ? MARCA.letras.ancho : 0), y0 = S ? 0 : 14, H = S ? MARCA.alto : 72, margen = borde + ((x.placa || "no") !== "no" ? 26 : 0); c = lienzo((W + margen * 2) * k, (H + margen * 2) * k); const g = c.getContext("2d"); if (margen > borde) { g.fillStyle = x.colorPlaca; g.beginPath(); g.roundRect(0, 0, c.width, c.height, x.placa === "redonda" ? c.height / 2 : 26); g.fill(); } g.scale(k, k); g.translate(margen, margen - y0);
      const trazos = []; if (S) trazos.push([MARCA.pista, x.color, 0], [MARCA.bola, x.color2, 0]); if (T) trazos.push([MARCA.letras.spotter, x.color, S ? MARCA.separa : -4], [MARCA.letras.ia, x.color2, S ? MARCA.separa : -4]);
      [borde, 0].forEach(b => trazos.forEach(([d, color, mover]) => { const p = new Path2D(); p.addPath(new Path2D(d), new DOMMatrix([1, 0, 0, 1, mover, 0])); if (b) { g.lineWidth = b * 2; g.lineJoin = "round"; g.strokeStyle = x.borde; g.stroke(p); } else { g.fillStyle = color; g.fill(p); } }));
    } else {
      const t = x.tipo === "dorsal" ? String(e.dorsal || "7") : palabras(x.texto) || " ", px = 260, letra = `700 ${px}px ${LETRAS[x.letra] || LETRAS.Condensada}`; let g = lienzo(8, 8).getContext("2d"); g.font = letra; const m = g.measureText(t), sube = m.actualBoundingBoxAscent, baja = m.actualBoundingBoxDescent, w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight, h = sube + baja;
      const placa = x.placa !== "no", margen = placa ? .24 * px : 14, W = w + margen * 2, H = h + margen * 2, S = x.tipo === "dorsal" && placa ? Math.max(W, H) * (x.placa === "redonda" ? 1.12 : 1) : 0; c = lienzo(S || W, S || H); g = c.getContext("2d");
      if (placa) { g.fillStyle = x.colorPlaca; g.beginPath(); if (x.placa === "redonda" && S) g.arc(S / 2, S / 2, S / 2 - 2, 0, 7); else g.roundRect(2, 2, c.width - 4, c.height - 4, x.placa === "redonda" ? c.height / 2 : px * .08); g.fill(); if (x.aro) { g.lineWidth = px * .05; g.strokeStyle = x.aro; g.beginPath(); g.arc(S / 2, S / 2, S / 2 - px * .06, 0, 7); g.stroke(); } }
      g.font = letra; g.fillStyle = x.color; g.fillText(t, (c.width - w) / 2 + m.actualBoundingBoxLeft, (c.height - h) / 2 + sube); if (x.borde) { g.lineWidth = 12; g.lineJoin = "round"; g.strokeStyle = x.borde; g.globalCompositeOperation = "destination-over"; g.strokeText(t, (c.width - w) / 2 + m.actualBoundingBoxLeft, (c.height - h) / 2 + sube); }
    }
    return c;
  }
  const conMarca = c => { if (!c) return null; const n = lienzo(c.width, c.height), g = n.getContext("2d"), a = Math.max(3, Math.min(n.width, n.height) * .03); g.drawImage(c, 0, 0); g.strokeStyle = "#ffb000"; g.lineWidth = a; g.setLineDash([a * 4, a * 3]); g.strokeRect(a / 2, a / 2, n.width - a, n.height - a); return n; };

  // --- del diseño a lo que entiende el pintor ----------------------------------------------------
  const EJES = {derecha: [[1, 0, 0], [0, 0, -1], [0, 1, 0]], izquierda: [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], arriba: [[0, 1, 0], [-1, 0, 0], [0, 0, 1]], delante: [[0, 0, -1], [-1, 0, 0], [0, 1, 0]], detras: [[0, 0, 1], [1, 0, 0], [0, 1, 0]]};
  const batalla = p => { const r = p.ficha.ruedas; return r.LF && r.LR ? Math.abs(r.LR[2] - r.LF[2]) : (p.caja[1][2] - p.caja[0][2]) * .58; };
  function donde(x, c) { return {...x, ...((e.coches[c] || {sitios: {}}).sitios[x.id] || {})}; }
  function pegatinas(p, c, marca) {
    const [a, b] = p.caja, larga = batalla(p), salida = [];
    e.elementos.filter(x => !x.oculto).forEach(x => {
      const s = donde(x, c), ident = JSON.stringify([{...x, nombre: 0, fijo: 0}, x.tipo === "dorsal" ? e.dorsal : ["texto", "qr"].includes(x.tipo) ? palabras(x.texto) : 0, marca === x.id]), im = p.imagen(ident, () => marca === x.id ? conMarca(dibujo(x)) : dibujo(x)); if (!im) return;
      // Con ancla, el sitio y el tamaño salen de la puerta, el capó o el techo de este coche; al arrastrarlo se queda donde lo dejes.
      const zona = s.ancla && p.zonas()[s.ancla]; if (s.ancla && !zona) return; const cabe = zona && zona.z1 - zona.z0; let ancho = s.ancho * larga; if (zona) ancho = s.ancla === "puerta" ? Math.min(s.ancho * larga, cabe * (s.maximo || .96)) : Math.min(s.ancho * larga, cabe * .86 * im.forma, (b[0] - a[0]) * .62);
      // Con simetría, lo de un costado va en los dos, y lo que no está en el centro del capó o del techo se repite al otro lado. Nunca del revés, salvo que sea un dibujo y se pida.
      const lateral = ["costado", "izquierda", "derecha"].includes(s.lado), sitios = lateral ? (s.lado === "costado" || e.simetria ? [["izquierda", s.x], ["derecha", s.x]] : [[s.lado, s.x]]) : e.simetria && Math.abs(s.x - .5) * (b[0] - a[0]) * 2 > ancho * .5 ? [[s.lado, s.x], [s.lado, 1 - s.x, true]] : [[s.lado, s.x]];
      sitios.forEach(([lado, sx, otro]) => {
        const voltear = e.simetria && x.tipo === "imagen" && x.voltea && (lateral ? lado !== (s.cara || "izquierda") : otro);
        const [eje, der, arr] = EJES[lado] || EJES.arriba, punto = [sx, s.y, s.z].map((v, k) => a[k] + v * (b[k] - a[k])); if (zona) { const m = s.ancla === "puerta" ? Math.min(.5, ancho / 2 / cabe) : .5; punto[2] = zona.z0 + cabe * Math.max(m, Math.min(1 - m, s.z)); } const k = eje.findIndex(v => v), clave = [c, lado, ...punto.map(v => v.toFixed(3)), p.piezas.length].join();
        if (!sitioRayo.has(clave)) { let r = null; // si ahí hay cristal o un hueco, la chapa más cercana hacia delante o hacia atrás
          for (const paso of lado === "arriba" ? [0, -.04, .04, -.08, .08, -.12, .12, -.17, .17, -.22, .22, .3] : [0]) { const o = [...punto]; o[k] = eje[k] * 9; o[2] += paso * (b[2] - a[2]); r = p.rayo(o, eje.map(v => -v)); if (r) { if (paso) { const mas = p.rayo([o[0], o[1], o[2] + Math.sign(paso) * .12], eje.map(v => -v)); r = mas || r; } break; } }
          sitioRayo.set(clave, r && [r.p[k], r.p[2]]); if (sitioRayo.size > 900) sitioRayo = new Map(); }
        const toca = sitioRayo.get(clave), g = (s.giro || 0) * Math.PI / 180 * (lado === "derecha" || otro ? -1 : 1), cs = Math.cos(g), sn = Math.sin(g); if (toca) { punto[2] = toca[1]; punto[k] = toca[0]; }
        salida.push({id: x.id, t: im.t, centro: punto, eje, derecha: der.map((v, i) => (v * cs + arr[i] * sn) * (voltear ? -1 : 1)), arriba: arr.map((v, i) => v * cs - der[i] * sn), ancho, alto: ancho / im.forma, limpia: x.tipo === "qr", hondo: toca === null ? 3 : .45});
      });
    });
    return salida;
  }
  function orden(p, c, marca) {
    const propios = {}; Object.entries((e.coches[c] || {piezas: {}}).piezas).forEach(([n, v]) => { if (v[0] === "#") propios[n] = v; });
    const deImagen = (id, repetir) => { const i = foto(id); return i ? p.imagen("foto" + id + repetir, () => { const n = lienzo(Math.min(2048, i.width), Math.min(2048, i.height)); n.getContext("2d").drawImage(i, 0, 0, n.width, n.height); return n; }, repetir) : null; };
    return {...e, propios, foto: e.diseno === "foto" ? deImagen(e.foto, false) : null, fotoTrama: e.trama === "foto" ? deImagen(e.fotoTrama, true) : null, pegatinas: pegatinas(p, c, marca)};
  }
  const elegidas = (p, c) => { const suyas = (e.coches[c] || {piezas: {}}).piezas; return new Set(p.ficha.materiales.filter(m => m.pintable && (suyas[m.nombre] ? suyas[m.nombre] !== "no" : m.pintar)).map(m => m.nombre)); };

  // --- pintar en pantalla -----------------------------------------------------------------------------
  function medida() { const l = $("equipoLienzo"), r = l.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1), w = Math.round(r.width * k), h = Math.round(r.height * k); if (w && h && (l.width !== w || l.height !== h)) { l.width = w; l.height = h; } }
  function repintar(rapido) {
    if (!pintor || !cargado || pestana !== "equipo" || pendiente) return; pendiente = true;
    requestAnimationFrame(() => { pendiente = false; if (!cargado) return; medida(); pintor.pintar(orden(pintor, cargado, elegido), rapido ? 1024 : 2048); pintor.ver(); clearTimeout(repintarLuego); if (rapido) repintarLuego = setTimeout(() => repintar(), 220); });
  }
  const girar = () => requestAnimationFrame(() => { if (cargado) { medida(); pintor.ver(); } });

  async function abrir(p, c) {
    const bloque = await traer("/api/coche?c=" + codigo(c)); p.cargar(bloque); await p.elegir(elegidas(p, c), leerDe(c));
    // Una pieza elegida de oficio que resulta usar una textura genérica (plásticos, tornillos) se deja como estaba, si hay carrocería de verdad.
    const suyas = (e.coches[c] || {piezas: {}}).piezas, sobran = p.piezas.filter(x => x.sinPlantilla && x.materiales.every(m => !suyas[m.nombre] && m.banda)); if (sobran.length && sobran.length < p.piezas.length) { sobran.forEach(x => x.materiales.forEach(m => { m.pintar = false; })); await p.elegir(elegidas(p, c), leerDe(c)); }
    if (!p.piezas.length) throw Error("No encuentro qué pieza de este coche es la carrocería. Elígela tú en «Piezas del coche».");
  }
  let turno = Promise.resolve();
  function elegirCoche(c) { coche = c; cargado = null; decir("Abriendo el coche..."); $("equipoCrear").disabled = true; const mio = ++cargando; turno = turno.then(() => mio === cargando && ponerCoche(c, mio)); }  // de uno en uno: comparten el lienzo
  async function ponerCoche(c, mio) {
    try {
      if (!pintor) { pintor = new Pintor($("equipoLienzo")); $("equipoLienzo").addEventListener("webglcontextlost", ev => { ev.preventDefault(); pintor = cargado = null; decir("La tarjeta gráfica ha soltado el dibujo. Vuelve a elegir el coche."); }); }
      let aviso = ""; try { await abrir(pintor, c); } catch (err) { if (!pintor.vao) throw err; aviso = err.message; }
      if (mio !== cargando) return; cargado = c; const p = pintor.piezas; decir(aviso || avisos(p), aviso || avisos(p) ? "aviso" : "nota"); piezas(); repintar(); $("equipoCrear").disabled = !p.length;
    } catch (err) { if (mio === cargando) { decir("No puedo con este coche: " + err.message, "alerta"); piezas(); if (pintor) { pintor.soltar(); pintor.ver(); } } }
  }
  function avisos(p) {
    if (p.length && p.every(x => x.sinPlantilla)) return "Este coche no trae plantilla para skins: solo se le puede cambiar el color.";
    if (p.some(x => x.espejo > .5)) return "Este coche usa el mismo trozo de textura en los dos costados. Ahí no se pueden poner textos ni imágenes: en uno saldrían del revés.";
    return p.some(x => !x.limpia && x.base) ? "Este coche no trae una base sin dibujos: se pinta liso, sin sus líneas y juntas." : "";
  }

  // --- guardar ---------------------------------------------------------------------------------------
  const guardar = () => { clearTimeout(guardarLuego); guardarLuego = 0; todo.disenos[todo.actual] = e; return api("/api/equipo", {equipo: todo}); };
  // Lo guardado: {actual, automatica, disenos: {id: diseño}}. Sin nada guardado, un equipo en blanco.
  const completo = g => ({...DE_SERIE(), simetria: false, ...g});   // a los de antes no se les cambia el dibujo
  function abrirTodo(g) { todo = g && g.disenos ? g : {actual: "mio", automatica: false, disenos: {mio: DE_SERIE()}}; e = todo.disenos[todo.actual] = completo(todo.disenos[todo.actual]); }
  function usar(id) { if (guardarLuego) guardar(); todo.actual = id; e = todo.disenos[id] = completo(todo.disenos[id]); elegido = null; historia = []; $("equipoDeshacer").disabled = true; formulario(); guardar().catch(err => decir(err.message, "alerta")); if (cargado) pintor.elegir(elegidas(pintor, coche), leerDe(coche)).then(() => repintar()); }
  function nuevo(estilo) {
    const id = Math.random().toString(36).slice(2, 8), datos = e; todo.disenos[id] = estilo ? {...DE_SERIE(), ...structuredClone(estilo.d), nombre: "Spotter IA " + T(estilo.nombre), piloto: datos.piloto, dorsal: datos.dorsal, elementos: structuredClone(estilo.elementos)} : {...DE_SERIE(), piloto: datos.piloto, dorsal: datos.dorsal}; usar(id); $("equipoEstilos").hidden = true;
  }
  // Las muestras se pintan sobre el coche que haya abierto.
  function muestras() {
    const caja = $("equipoEstilos"); caja.hidden = !caja.hidden; if (caja.hidden) return; const uno = (nombre, foto, al) => { const b = boton("", al, "muestra"); if (foto) { const i = el("img"); i.src = foto; i.alt = ""; b.append(i); } else b.append(el("i")); b.append(el("span", nombre)); return b; };
    const antes = e, l = pintor && pintor.lienzo, m = l && [l.width, l.height, pintor.giro, pintor.alto, pintor.lejos], fotos = ESTILOS.map(s => {
      if (!cargado) return null; e = {...DE_SERIE(), ...s.d, dorsal: antes.dorsal, coches: {}, elementos: s.elementos}; pintor.pintar(orden(pintor, cargado, null), 1024); l.width = 440; l.height = 230; Object.assign(pintor, {giro: -.95, alto: .2, lejos: .74}); pintor.ver(); return l.toDataURL("image/png"); }); e = antes; if (l) { [l.width, l.height, pintor.giro, pintor.alto, pintor.lejos] = m; repintar(); }
    caja.replaceChildren(uno("En blanco", null, () => nuevo(null)), ...ESTILOS.map((s, i) => uno(s.nombre, fotos[i], () => nuevo(s))));
  }
  function cambia(hacer, op = {}) {
    if (Date.now() - ultimaFoto > 700) { historia.push(JSON.stringify(e)); historia = historia.slice(-40); $("equipoDeshacer").disabled = false; } ultimaFoto = Date.now();
    hacer(); clearTimeout(guardarLuego); guardarLuego = setTimeout(() => guardar().catch(err => decir("No he podido guardar: " + err.message, "alerta")), 600); if (op.lista) lista(); if (op.todo) formulario(); repintar(op.rapido);
  }

  // --- crear la skin en el juego -------------------------------------------------------------------------
  async function crear(p, c) {
    if (guardarLuego) await guardar(); await api("/api/equipo", {que: "empezar", coche: c}); p.pintar(orden(p, c, null), e.calidad);
    for (const x of p.piezas) {
      const r = await (await fetch(`/api/pintura?c=${codigo(c)}&n=${codigo(x.textura)}&l=${x.hoja.lado}&a=${x.alfa ? 1 : 0}`, {method: "POST", headers: {"X-Token": TOKEN}, body: p.sacar(x)})).json(); if (r.error) throw Error(r.error);
    }
    const l = p.lienzo, antes = [l.width, l.height, p.giro, p.alto, p.lejos]; l.width = 1022; l.height = 575; p.giro = -.7; p.alto = .22; p.lejos = .8; p.ver();
    const n = lienzo(1022, 575), g = n.getContext("2d"), f = g.createLinearGradient(0, 0, 0, 575); f.addColorStop(0, "#39424d"); f.addColorStop(1, "#12161b"); g.fillStyle = f; g.fillRect(0, 0, 1022, 575); g.drawImage(l, 0, 0); [l.width, l.height, p.giro, p.alto, p.lejos] = antes;
    const i = lienzo(64, 64), h = i.getContext("2d"); h.fillStyle = e.colores[0]; h.fillRect(0, 0, 64, 64); h.fillStyle = e.colores[1]; h.beginPath(); h.moveTo(64, 0); h.lineTo(64, 64); h.lineTo(0, 64); h.fill(); h.font = `700 30px ${LETRAS.Condensada}`; h.textAlign = "center"; h.textBaseline = "middle"; h.lineWidth = 6; h.strokeStyle = e.colores[2]; h.strokeText(e.dorsal || "", 32, 33); h.fillStyle = "#fff"; h.fillText(e.dorsal || "", 32, 33);
    return api("/api/equipo", {que: "terminar", coche: c, foto: n.toDataURL("image/jpeg", .9), icono: i.toDataURL("image/png")});
  }
  async function pulsarCrear() {
    if (ocupado || !cargado) return; if (!e.nombre.trim()) { decir("Ponle un nombre al equipo.", "aviso"); $("equipoNombre").focus(); return; }
    ocupado = true; $("equipoCrear").disabled = true; decir("Creando la skin...");
    try { const r = await crear(pintor, cargado); hecha = r; decir(r.en_marcha ? "Creada. Poniéndosela al coche en el juego..." : "Creada. La tienes entre las skins de este coche en Content Manager.", "ok"); }
    catch (err) { decir("No he podido crearla: " + err.message, "alerta"); } finally { ocupado = false; $("equipoCrear").disabled = false; repintar(); }
  }
  let hecha = null, parar = false;
  async function todos() {
    const b = $("equipoTodos"); if (b.dataset.va) { parar = true; b.textContent = T("Parando..."); return; } if (ocupado || !info || !info.coches) return; if (!e.nombre.trim()) return decir("Ponle un nombre al equipo.", "aviso");
    if (!b.dataset.seguro) { b.dataset.seguro = 1; const n = info.coches.length; b.textContent = T(`Sí, en los ${n}`); decir(`Se va a crear en ${n} coches. Ocupa unos ${n < 170 ? n * 6 + " MB" : (n * .006).toFixed(1).replace(".", ",") + " GB"} y tarda unos segundos por coche. Mejor con el juego cerrado.`, "aviso"); setTimeout(() => { if (!b.dataset.va) { b.dataset.seguro = ""; b.textContent = T("Crear en todos mis coches"); } }, 8000); return; }
    b.dataset.va = 1; ocupado = true; parar = false; b.textContent = T("Parar"); const p = new Pintor(lienzo(1022, 575)), mal = []; let bien = 0; const antes = e.calidad;
    try {
      if (guardarLuego) await guardar(); e.calidad = 2048;
      for (const [k, c] of info.coches.entries()) { if (parar) break; decir(`${k + 1} de ${info.coches.length}: ${c.nombre}`); try { await abrir(p, c.id); await crear(p, c.id); bien++; } catch (err) { mal.push(c.nombre); } sitioRayo = new Map(); }
    } finally { e.calidad = antes; p.soltar(); p.gl.getExtension("WEBGL_lose_context")?.loseContext(); ocupado = false; delete b.dataset.va; b.dataset.seguro = ""; b.textContent = T("Crear en todos mis coches"); }
    decir(`${parar ? "Parado. " : ""}Creada en ${bien} coches.` + (mal.length ? ` No he podido en ${mal.length}: ${mal.slice(0, 6).join(", ")}${mal.length > 6 ? "..." : ""}.` : ""), mal.length ? "aviso" : "ok");
  }
  async function quitar() {
    const b = $("equipoQuitar"); if (!b.dataset.seguro) { b.dataset.seguro = 1; b.textContent = T("¿Seguro? Quitarla"); setTimeout(() => { b.dataset.seguro = ""; b.textContent = T("Quitar esta skin de todos los coches"); }, 4000); return; }
    try { const r = await api("/api/equipo", {que: "quitar"}); decir(r.quitadas ? `Quitada de ${r.quitadas} coches.` : "No estaba en ningún coche.", "ok"); } catch (err) { decir("No he podido quitarla: " + err.message, "alerta"); }
  }
  // El coche que lleva y aún no tiene la skin del equipo: se le hace sin tener que abrir esta pestaña.
  async function sola(c) {
    if (ocupado) return; ocupado = true; let p = null;
    try { if (!e) abrirTodo((await (await fetch("/api/estado?p=equipo", cab)).json()).equipo.equipo); p = new Pintor(lienzo(1022, 575)); await abrir(p, c); await Promise.all([e.foto, e.fotoTrama, ...e.elementos.map(x => x.img)].filter(Boolean).map(id => { foto(id); return fotos.get(id).promesa; })); await crear(p, c); }
    catch (err) { enviar("/api/equipo", {que: "no_se_puede", coche: c}); if (pestana === "equipo") decir("No he podido pintar solo este coche: " + err.message, "aviso"); }
    finally { if (p) { p.soltar(); p.gl.getExtension("WEBGL_lose_context")?.loseContext(); } ocupado = false; }
  }

  // --- el formulario ---------------------------------------------------------------------------------------
  const fila = (nombre, ...c) => { const f = el("label", null, "campo"); f.append(el("span", nombre), ...c); return f; };
  const entrada = (tipo, valor, al, mas = {}) => { const i = el("input"); i.type = tipo; Object.assign(i, mas); if (tipo === "checkbox") { i.checked = !!valor; i.onchange = () => al(i.checked); } else { i.value = valor ?? ""; i.oninput = () => al(["range", "number"].includes(tipo) ? +i.value : i.value); } return i; };
  const tira = (valor, min, max, al) => entrada("range", valor, al, {min, max, step: (max - min) / 200}), elige = (opciones, valor, al) => { const s = el("select"); opciones.forEach(([v, t]) => { const o = el("option", t); o.value = v; s.append(o); }); s.value = valor; s.onchange = () => al(s.value); return s; };
  const marca = (texto, valor, al) => { const l = el("label", null, "marca"); l.append(entrada("checkbox", valor, al), T(texto)); return l; }, boton = (t, al, clase = "boton") => { const b = el("button", t, clase); b.type = "button"; b.onclick = al; return b; };
  async function importar(archivo, callado) {
    if (!archivo) return null; const url = URL.createObjectURL(archivo);
    try {
      const i = new Image(); i.src = url; await i.decode(); const w = i.naturalWidth || 512, h = i.naturalHeight || 512, k = Math.min(1, 1024 / Math.max(w, h)); let c = lienzo(w * k, h * k); c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); let d = c.toDataURL("image/png");
      if (d.length > 5e6) { const n = lienzo(c.width / 2, c.height / 2); n.getContext("2d").drawImage(c, 0, 0, n.width, n.height); d = n.toDataURL("image/png"); } return (await api("/api/equipo", {imagen: d, nombre: archivo.name.replace(/\.[^.]+$/, "")})).imagen;
    } catch (err) { if (callado) return null; decir("No he podido abrir esa imagen: " + (err.message || "formato desconocido"), "alerta"); return null; } finally { URL.revokeObjectURL(url); }
  }
  const pedirImagen = al => MisFotos.abrir(al);
  function anadir(x) { const id = Math.random().toString(36).slice(2, 8); cambia(() => { e.elementos.push({id, lado: "costado", x: 0, y: .45, z: .75, ancho: .2, giro: 0, letra: "Condensada", color: "#ffffff", placa: "no", colorPlaca: "#000000", ...x}); elegido = id; }, {lista: true}); }

  function formulario() {
    $("equipoNombre").value = e.nombre; $("equipoPiloto").value = e.piloto; $("equipoDorsal").value = e.dorsal; $("equipoSola").checked = todo.automatica; $("equipoSimetria").checked = !!e.simetria; $("equipoDiseno").replaceChildren(...Object.entries(todo.disenos).map(([k, d]) => { const o = el("option", d.nombre || "Sin nombre"); o.value = k; return o; })); $("equipoDiseno").value = todo.actual; $("equipoBorrar").disabled = Object.keys(todo.disenos).length < 2; $("equipoCalidad").value = e.calidad;
    $("equipoColores").replaceChildren(...["Principal", "Segundo", "Detalle", "Trama"].map((n, i) => { const c = el("label", null, "tinta"); c.append(entrada("color", e.colores[i], v => cambia(() => { e.colores[i] = v; }, {rapido: true})), el("span", n)); return c; }));
    $("equipoPaletas").replaceChildren(...PALETAS.map((p, i) => { const b = boton("", () => cambia(() => { e.colores = [...p]; }, {todo: true}), "paleta"); b.title = b.ariaLabel = T("Colores " + (i + 1)); b.append(...p.slice(0, 3).map(c => { const s = el("i"); s.style.background = c; return s; })); return b; }));
    const t = $("equipoDibujo"), dd = [fila("Dibujo", elige(Object.entries(DISENOS), e.diseno, v => cambia(() => { e.diseno = v; }, {todo: true})))]; const rr = (n, k, a, b) => fila(n, tira(e[k], a, b, v => cambia(() => { e[k] = v; }, {rapido: true})));
    if (e.diseno === "foto") dd.push(boton(e.foto ? "Cambiar la imagen" : "Elegir la imagen", () => pedirImagen(id => cambia(() => { e.foto = id; }, {todo: true}))));
    if (e.diseno !== "liso") { dd.push(rr("Posición", "pos", 0, 1), rr("Tamaño", "tam", 0, 1)); if (!["franjas", "foto"].includes(e.diseno)) dd.push(rr("Inclinación", "incl", -1.5, 1.5)); }
    dd.push(fila("Trama", elige(Object.entries(TRAMAS), e.trama, v => cambia(() => { e.trama = v; }, {todo: true}))));
    if (e.trama === "foto") dd.push(boton(e.fotoTrama ? "Cambiar la imagen" : "Elegir la imagen", () => pedirImagen(id => cambia(() => { e.fotoTrama = id; }, {todo: true}))));
    if (e.trama !== "ninguna") dd.push(fila("Dónde", elige([[0, "En todo"], [1, "En el color principal"], [2, "En el segundo color"]], e.zona, v => cambia(() => { e.zona = +v; }))), rr("Grosor", "fino", .1, 1), rr("Intensidad", "fuerza", 0, 1));
    dd.push(marca("Conservar las líneas y sombras del coche", e.sombras !== false, v => cambia(() => { e.sombras = v; }))); t.replaceChildren(...dd); lista(); piezas();
  }
  const titulo = x => x.tipo === "dorsal" ? `Dorsal ${e.dorsal}` : x.tipo === "texto" ? palabras(x.texto) || "Texto" : x.tipo === "qr" ? "Código QR" : x.tipo === "marca" ? "Logo de Spotter IA" : "Imagen", SITIO = {costado: "los dos costados", izquierda: "costado izquierdo", derecha: "costado derecho", arriba: "arriba", delante: "delante", detras: "detrás"};
  function mover(x, datos) { // vale para este coche y, mientras no lo cambies en otro, también para los demás
    Object.assign(x, datos); if (coche) delCoche(coche).sitios[x.id] = {...(delCoche(coche).sitios[x.id] || {}), ...datos};
  }
  // A la derecha, todas las capas; a la izquierda, los ajustes de la que esté elegida.
  function capas() {
    const conTodo = {lista: true}; Capas.pintar($("equipoCapas"), e.elementos, {elegido, titulo, dibujo, sitio: x => T(SITIO[donde(x, coche).lado]), elegir: (x, seguir) => { elegido = elegido === x.id && !seguir ? null : x.id; lista(); repintar(); }, cambiar: (x, c) => cambia(() => Object.assign(x, c), conTodo), colocar: (x, a) => cambia(() => Capas.recolocar(e.elementos, x, a), conTodo),
      duplicar: x => cambia(() => { const s = donde(x, coche), n = {...x, ...s, id: Math.random().toString(36).slice(2, 8), z: Math.min(1, s.z + .08)}; e.elementos.splice(e.elementos.indexOf(x) + 1, 0, n); elegido = n.id; }, conTodo), quitar: x => cambia(() => { e.elementos = e.elementos.filter(y => y !== x); elegido = null; }, conTodo)});
  }
  function lista() {
    capas(); $("equipoElementos").replaceChildren(...e.elementos.map((x, i) => {
      const abierto = x.id === elegido, s = donde(x, coche); if (!abierto) return null; const d = el("div", null, "elemento abierto"), cab2 = el("div", null, "cabeza"); cab2.append(el("b", x.nombre || titulo(x)), el("span", SITIO[s.lado], "nota")); d.append(cab2);
      const pon = (k, op) => v => cambia(() => { x[k] = v; }, op), caja = el("div", null, "dentro");
      if (x.tipo === "texto") { const t = entrada("text", x.texto, v => { cambia(() => { x.texto = v; }); poner_(cab2.firstChild, x.nombre || titulo(x)); capas(); }, {maxLength: 60}); caja.append(fila("Texto", t), el("p", "{equipo}, {piloto} y {dorsal} se cambian solos por los tuyos.", "nota")); }
      if (x.tipo === "imagen") { caja.append(...(e.simetria ? [marca("Darle la vuelta en el otro lado (si no lleva letras)", x.voltea, pon("voltea"))] : []), marca("Quitar el fondo liso", x.sinFondo, pon("sinFondo")), marca("De un solo color", !!x.tinte, v => cambia(() => { x.tinte = v ? "#ffffff" : null; }, {lista: true}))); if (x.tinte) caja.append(fila("Color", entrada("color", x.tinte, pon("tinte", {rapido: true})))); }
      else if (x.tipo === "qr") { const t = entrada("text", x.texto, pon("texto"), {maxLength: 120, placeholder: "https://..."}); caja.append(fila("Dirección", t), el("p", "Cuanto más corta, más grandes los cuadros y mejor se lee.", "nota"), fila("Color", entrada("color", x.color, pon("color", {rapido: true}))), fila("Fondo", entrada("color", x.colorPlaca, pon("colorPlaca", {rapido: true})))); }
      else if (x.tipo === "marca") caja.append(fila("Forma", elige([["completo", "Símbolo y nombre"], ["simbolo", "Solo el símbolo"], ["letras", "Solo el nombre"]], x.forma, pon("forma"))), fila("Color", entrada("color", x.color, pon("color", {rapido: true}))), fila("Segundo color", entrada("color", x.color2, pon("color2", {rapido: true}))), marca("Con borde", !!x.borde, v => cambia(() => { x.borde = v ? "#000000" : null; })));
      else { caja.append(fila("Letra", elige(Object.keys(LETRAS).map(l => [l, l]), x.letra, pon("letra"))), fila("Color", entrada("color", x.color, pon("color", {rapido: true}))), fila("Placa", elige([["no", "Sin placa"], ["redonda", "Redonda"], ["cuadrada", "Cuadrada"]], x.placa, pon("placa", {lista: true}))));
        if (x.placa !== "no") caja.append(fila("Color de la placa", entrada("color", x.colorPlaca, pon("colorPlaca", {rapido: true})))); caja.append(marca("Con borde", !!x.borde, v => cambia(() => { x.borde = v ? "#000000" : null; }, {lista: true}))); if (x.borde) caja.append(fila("Color del borde", entrada("color", x.borde, pon("borde", {rapido: true})))); }
      const m = k => v => cambia(() => mover(x, {[k]: v}), {rapido: true}); const sueltaAncho = v => cambia(() => mover(x, {ancho: v, maximo: 9}), {rapido: true}); caja.append(fila("Tamaño", tira(s.ancho, .04, 1.4, s.ancla ? sueltaAncho : m("ancho"))), fila("Giro", tira(s.giro, -180, 180, m("giro"))), fila("Sitio", elige(Object.entries(SITIO).map(([k, v]) => [k, T(v)[0].toUpperCase() + T(v).slice(1)]), s.lado, v => cambia(() => mover(x, {lado: v, ancla: null}), {lista: true}))));
      const b = el("div", null, "fila"); b.append(boton("Duplicar", () => cambia(() => { const n = {...x, ...s, id: Math.random().toString(36).slice(2, 8), z: Math.min(1, s.z + .08)}; e.elementos.splice(i + 1, 0, n); elegido = n.id; }, {lista: true})), boton("Subir encima", () => cambia(() => { e.elementos.splice(i, 1); e.elementos.push(x); }, {lista: true})), boton("Quitar", () => cambia(() => { e.elementos.splice(i, 1); elegido = null; }, {lista: true}))); caja.append(b); d.append(caja); return d;
    }).filter(Boolean)); $("equipoSinElementos").hidden = !!elegido; poner("equipoSinElementos", e.elementos.length ? "Toca una en el coche o en la lista de la derecha para cambiarla." : "Añade algo y arrástralo por el coche.");
  }
  function piezas() {
    const caja = $("equipoPiezas"); if (!pintor || !pintor.vao || !cargado) return caja.replaceChildren(el("p", "Elige un coche para ver sus piezas.", "nota"));
    const suyas = (e.coches[coche] || {piezas: {}}).piezas, van = elegidas(pintor, coche), aplicar = async () => { try { await pintor.elegir(elegidas(pintor, coche), leerDe(coche)); $("equipoCrear").disabled = !pintor.piezas.length; decir(avisos(pintor.piezas), "aviso"); repintar(); } catch (err) { decir(err.message, "alerta"); } };
    caja.replaceChildren(...pintor.ficha.materiales.filter(m => m.pintable).sort((a, b) => b.pintar - a.pintar || b.area - a.area).slice(0, 24).map(m => {
      const v = suyas[m.nombre], modo = v && v[0] === "#" ? "color" : van.has(m.nombre) ? "diseno" : "no", f = el("div", null, "pieza"), col = entrada("color", modo === "color" ? v : "#222222", c => cambia(() => { delCoche(coche).piezas[m.nombre] = c; }, {rapido: true})); col.hidden = modo !== "color"; col.ariaLabel = T("Color de " + m.nombre);
      f.append(el("span", m.nombre.replace(/_/g, " ")), elige([["diseno", "Con el diseño"], ["color", "De un color"], ["no", "Como venía"]], modo, x => { cambia(() => { delCoche(coche).piezas[m.nombre] = x === "color" ? col.value : x; }); col.hidden = x !== "color"; aplicar(); }), col); return f;
    }));
  }

  // --- con el ratón: girar el coche y arrastrar lo que lleva puesto ------------------------------------------
  function alcance(ev) { const r = $("equipoLienzo").getBoundingClientRect(); return pintor.tocar((ev.clientX - r.left) / r.width * 2 - 1, 1 - (ev.clientY - r.top) / r.height * 2); }
  function debajo(t) {
    if (!t) return null; const pt = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const g = pegatinas(pintor, cargado, elegido).reverse().find(g => { const q = t.p.map((v, k) => v - g.centro[k]); return pt(t.n, g.eje) > .3 && Math.abs(pt(q, g.derecha)) < g.ancho / 2 && Math.abs(pt(q, g.arriba)) < g.alto / 2 && Math.abs(pt(q, g.eje)) < g.hondo; }); return g ? e.elementos.find(x => x.id === g.id && !x.fijo) || null : null;
  }
  function llevar(x, t) {
    const [a, b] = pintor.caja, n = t.p.map((v, k) => Math.round((v - a[k]) / (b[k] - a[k]) * 1e4) / 1e4), k = t.n.map(Math.abs), s = donde(x, coche); let lado = k[0] > k[1] * .8 && k[0] > k[2] ? (t.p[0] > 0 ? "derecha" : "izquierda") : k[1] > k[2] ? "arriba" : t.n[2] > 0 ? "detras" : "delante";
    const cara = ["izquierda", "derecha"].includes(lado) ? lado : s.cara; if (["izquierda", "derecha"].includes(lado) && (e.simetria || !["izquierda", "derecha"].includes(s.lado))) lado = "costado"; const suelta = s.ancla ? pegatinas(pintor, cargado, null).find(g => g.id === x.id) : null; mover(x, {lado, cara, x: n[0], y: n[1], z: n[2], ancla: null, ...(suelta ? {ancho: suelta.ancho / batalla(pintor)} : {})});
  }
  function raton() {
    const l = $("equipoLienzo"); let arrastra = null, gira = null, movido = false;
    l.onpointerdown = ev => { if (!cargado) return; l.setPointerCapture(ev.pointerId); movido = false; const x = debajo(alcance(ev)); if (x) { arrastra = x; if (elegido !== x.id) { elegido = x.id; lista(); repintar(); } } else gira = [ev.clientX, ev.clientY, pintor.giro, pintor.alto]; l.style.cursor = "grabbing"; };
    l.onpointermove = ev => {
      if (!cargado) return; if (gira) { movido = movido || Math.hypot(ev.clientX - gira[0], ev.clientY - gira[1]) > 4; pintor.giro = gira[2] + (ev.clientX - gira[0]) * .008; pintor.alto = Math.max(-.1, Math.min(1.45, gira[3] + (ev.clientY - gira[1]) * .006)); return girar(); }
      if (arrastra) { const t = alcance(ev); if (t) { movido = true; cambia(() => llevar(arrastra, t), {rapido: true}); } }
    };
    l.onpointerup = l.onpointercancel = () => { if (arrastra && movido) lista(); if (gira && !movido && elegido) { elegido = null; lista(); repintar(); } arrastra = gira = null; l.style.cursor = "grab"; };
    l.addEventListener("wheel", ev => { ev.preventDefault(); if (cargado) { pintor.lejos = Math.max(.3, Math.min(1.5, pintor.lejos * Math.exp(ev.deltaY * .001))); girar(); } }, {passive: false});
    l.ondragover = ev => ev.preventDefault(); l.ondrop = async ev => { ev.preventDefault(); if (!cargado) return; const t = alcance(ev), id = await importar(ev.dataTransfer.files[0]); if (id) { anadir({tipo: "imagen", img: id}); if (t) cambia(() => llevar(e.elementos.at(-1), t), {lista: true}); } };
    addEventListener("resize", girar);
  }

  // --- cada medio segundo, con lo que cuenta el programa -----------------------------------------------------
  function pintar(i) {
    if (i.falta && !ocupado) sola(i.falta);
    if (pestana !== "equipo") { if (cargado && !sobra) sobra = setTimeout(() => { pintor.soltar(); cargado = null; coche = null; }, 60000); return; } // lejos de la pestaña, que no ocupe memoria de vídeo
    clearTimeout(sobra); sobra = 0; info = i; if (!i.coches) return; if (!e) { abrirTodo(i.equipo); formulario(); } Plantilla.pintar(i.rally); $("equipoSinJuego").hidden = i.hay_juego || !!(i.rally && i.rally.length); $("equipoTaller").hidden = !i.hay_juego; if (!i.hay_juego) return;
    cambio("equipoCoche", [i.coches, i.coche, i.jugando], s => { const uno = i.coches.find(c => c.id === i.coche), op = c => { const o = el("option", c.nombre); o.value = c.id; return o; }, g = (n, l) => { const x = document.createElement("optgroup"); x.label = T(n); x.append(...l.map(op)); return x; }; const antes = s.value; s.replaceChildren(...(uno ? [g(i.jugando ? "El que llevas ahora" : "El último que has usado", [uno])] : []), g("Todos", i.coches.filter(c => c !== uno))); if (antes && i.coches.some(c => c.id === antes)) s.value = antes; });
    if (coche === null && i.coches.length) { const c = i.coches.some(x => x.id === i.coche) ? i.coche : i.coches[0].id; $("equipoCoche").value = c; elegirCoche(c); }
    if (hecha && hecha.en_marcha && i.vestido) { decir(i.vestido === "bien" ? "Creada y puesta. Mira el coche en el juego." : `Creada, pero no he podido ponérsela en marcha (${i.vestido}). Elígela en Content Manager la próxima vez que entres.`, i.vestido === "bien" ? "ok" : "aviso"); hecha = null; }
  }
  addEventListener("DOMContentLoaded", () => {
    const texto = (id, k) => $(id).oninput = ev => cambia(() => { e[k] = ev.target.value; }, {lista: true}); texto("equipoNombre", "nombre"); texto("equipoPiloto", "piloto"); $("equipoDorsal").oninput = ev => { ev.target.value = ev.target.value.replace(/[^\dA-Za-z]/g, "").slice(0, 3); cambia(() => { e.dorsal = ev.target.value; }, {lista: true}); };
    $("equipoCoche").onchange = ev => { elegirCoche(ev.target.value); lista(); }; $("equipoCrear").onclick = pulsarCrear; $("equipoSimetria").onchange = ev => cambia(() => { e.simetria = ev.target.checked; }, {lista: true}); $("equipoSola").onchange = ev => cambia(() => { todo.automatica = ev.target.checked; });
    $("equipoDiseno").onchange = ev => usar(ev.target.value); $("equipoNuevo").onclick = muestras; $("equipoBorrar").onclick = () => { const id = todo.actual, otro = Object.keys(todo.disenos).find(k => k !== id); if (!otro) return; const b = $("equipoBorrar"); if (b.dataset.seguro !== id) { b.dataset.seguro = id; b.textContent = T("¿Seguro?"); setTimeout(() => { b.dataset.seguro = ""; b.textContent = T("Borrar"); }, 3000); return; } b.dataset.seguro = ""; b.textContent = T("Borrar"); clearTimeout(guardarLuego); guardarLuego = 0; usar(otro); delete todo.disenos[id]; formulario(); guardar(); };
    $("equipoQr").onclick = () => anadir({tipo: "qr", texto: WEB, color: "#0b0d10", colorPlaca: "#ffffff", ancho: .16}); $("equipoMarca").onclick = () => anadir({tipo: "marca", forma: "completo", color: "#ffffff", color2: "#ffb000", ancho: .4}); $("equipoTodos").onclick = todos; $("equipoQuitar").onclick = quitar; $("equipoCalidad").onchange = ev => cambia(() => { e.calidad = +ev.target.value; });
    $("equipoImagen").onclick = () => pedirImagen((id, nombre) => anadir({tipo: "imagen", img: id, ...(nombre ? {nombre: nombre.slice(0, 30)} : {})})); $("equipoTexto").onclick = () => anadir({tipo: "texto", texto: "Texto"}); $("equipoNumero").onclick = () => anadir({tipo: "dorsal", placa: "redonda", color: "#14171c", colorPlaca: "#ffffff"});
    $("equipoDeshacer").onclick = () => { const h = historia.pop(); if (!h) return; e = todo.disenos[todo.actual] = JSON.parse(h); ultimaFoto = 0; $("equipoDeshacer").disabled = !historia.length; if (!e.elementos.some(x => x.id === elegido)) elegido = null; formulario(); if (cargado) pintor.elegir(elegidas(pintor, coche), leerDe(coche)).then(() => repintar()); guardar(); };
    document.querySelectorAll("[data-mirar]").forEach(b => b.onclick = () => { if (cargado) { [pintor.giro, pintor.alto] = {lado: [-1.57, .1], otro: [1.57, .1], arriba: [0, 1.4], delante: [0, .2], detras: [3.14, .2]}[b.dataset.mirar]; pintor.lejos = 1; girar(); } });
    raton();
  });
  // Lo que comparte con las skins de Assetto Corsa Rally (plantilla.js): los mismos dibujos, y se guardan juntas.
  const deRally = c => (todo.rally || {})[c], guardarRally = (c, d) => { (todo.rally = todo.rally || {})[c] = d; clearTimeout(guardarLuego); guardarLuego = setTimeout(() => guardar().catch(err => decir("No he podido guardar: " + err.message, "alerta")), 600); };
  const fotosListas = lista => Promise.all(lista.filter(x => x.img).map(x => { foto(x.img); return fotos.get(x.img).promesa; }));
  return {pintar, dibujo, pedirImagen, importar, deRally, guardarRally, fotosListas, get pintor() { return pintor; }, get cargado() { return cargado; }, get datos() { return e; }};
})();
