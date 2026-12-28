// El dorsal y el nombre de la pantalla de espera: letra, textura por dentro, estilo y movimiento. Se dibujan en un lienzo y van dentro del vídeo.
const Dorsales = (() => {
  const W = 800, H = 480, TAU = Math.PI * 2, lienzo = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };
  const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), mezcla = (a, b, k) => { const x = rgb(a), y = rgb(b); return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join(""); }, luz = c => { const [r, g, b] = rgb(c).map(v => (v / 255) ** 2.2); return .2126 * r + .7152 * g + .0722 * b; };
  const azar = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

  // --- lo que lleva por dentro. Cada textura pinta un rectángulo del tamaño del dorsal ----------------------------------
  const degradado = (g, w, h, paradas, recto) => { const d = recto ? g.createLinearGradient(0, 0, 0, h) : g.createLinearGradient(0, 0, w, h); paradas.forEach(([p, c]) => d.addColorStop(p, c)); g.fillStyle = d; g.fillRect(0, 0, w, h); };
  const TEXTURAS = {
    blanco: ["Blanco", (g, w, h) => { g.fillStyle = "#eef2f6"; g.fillRect(0, 0, w, h); }],
    uno: ["Color 1", (g, w, h, a) => { g.fillStyle = a; g.fillRect(0, 0, w, h); }],
    dos: ["Color 2", (g, w, h, a, b) => { g.fillStyle = b; g.fillRect(0, 0, w, h); }],
    fundido: ["Fundido", (g, w, h, a, b) => degradado(g, w, h, [[0, a], [.5, mezcla(a, b, .5)], [1, b]])],
    cromo: ["Cromo", (g, w, h) => degradado(g, w, h, [[0, "#f8fbff"], [.18, "#b9c6d4"], [.42, "#eef4fa"], [.50, "#39434f"], [.56, "#7b8896"], [.78, "#dfe8f1"], [1, "#8794a3"]], true)],
    oro: ["Oro", (g, w, h) => degradado(g, w, h, [[0, "#fff3b8"], [.22, "#e7b53a"], [.44, "#fff0a8"], [.52, "#8a5a10"], [.62, "#d79a24"], [.84, "#ffe48a"], [1, "#a8701a"]], true)],
    cepillado: ["Aluminio", (g, w, h) => { degradado(g, w, h, [[0, "#cfd6dd"], [.5, "#8d969f"], [1, "#d9dfe5"]]); for (let i = 0; i < h * 1.6; i++) { g.fillStyle = `rgba(${azar(i) > .5 ? "255,255,255" : "20,26,34"},${.05 + .11 * azar(i + 9)})`; g.fillRect(azar(i + 3) * w * .4 - 40, azar(i + 5) * h, w * (.5 + azar(i + 7)), 1); } }],
    carbono: ["Carbono", (g, w, h) => { g.fillStyle = "#1a1d22"; g.fillRect(0, 0, w, h); const s = 11; for (let y = 0; y < h / s; y++) for (let x = 0; x < w / s; x++) { const v = (x + y) % 4 < 2, d = v ? g.createLinearGradient(x * s, 0, x * s + s, 0) : g.createLinearGradient(0, y * s, 0, y * s + s); d.addColorStop(0, "#23272e"); d.addColorStop(.5, v ? "#6b7480" : "#4b535e"); d.addColorStop(1, "#1d2127"); g.fillStyle = d; g.fillRect(x * s, y * s, s - .6, s - .6); } }],
    fuego: ["Fuego", (g, w, h) => ruidoDe(g, w, h, (x, y, n) => { const t = Math.min(1, Math.max(0, y * 1.25 - .28 + (n - .5) * 1.25)); return t < .33 ? [70 * t * 3 + 18, 4, 4] : t < .66 ? [88 + 167 * (t - .33) * 3, 100 * (t - .33) * 3, 6] : [255, 100 + 145 * (t - .66) * 3, 10 + 150 * (t - .66) * 3]; }, 5.5, 3)],
    hielo: ["Hielo", (g, w, h) => ruidoDe(g, w, h, (x, y, n) => { const v = Math.pow(1 - Math.abs(n - .5) * 2, 7), k = .5 + .5 * n; return [120 * k + 175 * v, 190 * k + 90 * v, 225 * k + 60 * v]; }, 6, 6)],
    marmol: ["Mármol", (g, w, h, a) => { const c = rgb(a); ruidoDe(g, w, h, (x, y, n) => { const v = Math.pow(1 - Math.abs(Math.sin((x * 5 + y * 3 + n * 7) * 1.6)), 5); return [236 - v * (236 - c[0]), 238 - v * (238 - c[1]), 242 - v * (242 - c[2])]; }, 3.2, 3.2); }],
    camuflaje: ["Camuflaje", (g, w, h, a, b) => { const T = [mezcla(a, "#0b0e12", .62), mezcla(a, "#0b0e12", .25), mezcla(b, "#0b0e12", .45), "#15191f"].map(rgb); ruidoDe(g, w, h, (x, y, n, m) => T[n > .56 ? 0 : m > .55 ? 1 : n < .40 ? 2 : 3], 4.4, 3); }],
    cuadros: ["Cuadros", (g, w, h) => { const s = 30; for (let y = 0; y < h / s; y++) for (let x = 0; x < w / s; x++) { g.fillStyle = (x + y) % 2 ? "#eef2f6" : "#14181e"; g.fillRect(x * s, y * s, s, s); } }],
    rayas: ["Rayas", (g, w, h, a, b) => { g.fillStyle = "#eef2f6"; g.fillRect(0, 0, w, h); g.save(); g.transform(1, 0, -.45, 1, h * .45, 0); for (let x = -h, i = 0; x < w + h; x += 34, i++) { g.fillStyle = i % 2 ? a : b; g.fillRect(x, 0, 21, h); } g.restore(); }],
    panal: ["Panal", (g, w, h, a, b) => { degradado(g, w, h, [[0, a], [1, b]]); g.strokeStyle = "rgba(8,10,14,.62)"; g.lineWidth = 3; const r = 15; for (let y = 0, i = 0; y < h + r * 2; y += r * 1.5, i++) for (let x = i % 2 ? r * .87 : 0; x < w + r * 2; x += r * 1.732) { g.beginPath(); for (let k = 0; k < 6; k++) g.lineTo(x + r * Math.sin(k * TAU / 6), y + r * Math.cos(k * TAU / 6)); g.closePath(); g.stroke(); } }],
    trama: ["Trama", (g, w, h, a, b) => { g.fillStyle = a; g.fillRect(0, 0, w, h); g.fillStyle = b; const s = 14; for (let y = 0, i = 0; y < h + s; y += s * .87, i++) for (let x = i % 2 ? s / 2 : 0; x < w + s; x += s) { g.beginPath(); g.arc(x, y, s * .72 * Math.pow(y / h, .8), 0, TAU); g.fill(); } }],
    pintura: ["Salpicaduras", (g, w, h, a, b) => { g.fillStyle = "#eef2f6"; g.fillRect(0, 0, w, h); for (let i = 0; i < 150; i++) { g.fillStyle = [a, b, mezcla(a, "#0b0e12", .4)][i % 3]; const r = 3 + 26 * azar(i) ** 3, x = azar(i + 20) * w, y = azar(i + 40) * h; g.beginPath(); for (let k = 0; k <= 14; k++) { const q = r * (.75 + .55 * azar(i * 15 + k % 14)); g.lineTo(x + q * Math.cos(k * TAU / 14), y + q * Math.sin(k * TAU / 14)); } g.fill(); if (r > 12) { g.fillRect(x - r * .12, y, r * .24, r * (1 + 2 * azar(i + 60))); } } }],
    espacio: ["Galaxia", (g, w, h, a, b) => { const A = rgb(a), B = rgb(b); ruidoDe(g, w, h, (x, y, n, m) => { const p = Math.max(0, n - .38) * 2.1, q = Math.max(0, m - .42) * 2; return [10 + A[0] * p + B[0] * q, 10 + A[1] * p + B[1] * q, 20 + A[2] * p + B[2] * q]; }, 3, 2.4); for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(255,255,255,${.3 + .7 * azar(i)})`; const r = .5 + 1.5 * azar(i + 7) ** 4; g.beginPath(); g.arc(azar(i + 100) * w, azar(i + 200) * h, r, 0, TAU); g.fill(); } }],
    irisado: ["Irisado", (g, w, h) => { const d = g.createLinearGradient(0, 0, w, h * .7); for (let i = 0; i <= 12; i++) d.addColorStop(i / 12, `hsl(${(i * 67 + 180) % 360} 78% ${i % 2 ? 78 : 66}%)`); g.fillStyle = d; g.fillRect(0, 0, w, h); }],
    foto: ["Tu imagen", (g, w, h, a, b, f) => { if (!f) { TEXTURAS.fundido[1](g, w, h, a, b); return; } const k = Math.max(w / f.width, h / f.height); g.drawImage(f, (w - f.width * k) / 2, (h - f.height * k) / 2, f.width * k, f.height * k); }]
  };
  /** Pinta punto a punto con ruido suave, a media resolución: no se nota y tarda cuatro veces menos. */
  function ruidoDe(g, w, h, color, fx, fy) {
    const W2 = Math.ceil(w / 2), H2 = Math.ceil(h / 2), c = lienzo(W2, H2), q = c.getContext("2d"), d = q.createImageData(W2, H2), R = (x, y) => azar(x * 57.3 + y * 113.7), v = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let a = x - i, b = y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); return (R(i, j) * (1 - a) + R(i + 1, j) * a) * (1 - b) + (R(i, j + 1) * (1 - a) + R(i + 1, j + 1) * a) * b; }, n = (x, y) => v(x, y) * .5 + v(x * 2 + 7, y * 2) * .28 + v(x * 4, y * 4 + 3) * .15 + v(x * 8, y * 8) * .07;
    for (let y = 0, i = 0; y < H2; y++) for (let x = 0; x < W2; x++, i += 4) { const X = x / W2, Y = y / H2, m = n(X * fx + 31, Y * fy + 17), p = color(X, Y, n(X * fx + m * 1.4, Y * fy + m), m); d.data[i] = p[0]; d.data[i + 1] = p[1]; d.data[i + 2] = p[2]; d.data[i + 3] = 255; } q.putImageData(d, 0, 0); g.imageSmoothingEnabled = true; g.drawImage(c, 0, 0, w, h);
  }

  const ESTILOS = {real: "3D real", bloque: "3D macizo", bisel: "3D pulido", sombra: "Sombra", contorno: "Contorno", doble: "Doble contorno", relieve: "Relieve", neon: "Neón", hueco: "Hueco", pegatina: "Pegatina", placa: "Placa", limpio: "Limpio"};
  const MOVIMIENTOS = {brillo: "Brillo que pasa", giro: "Se balancea", latido: "Late", flota: "Flota", motor: "Vibra como un motor", fallo: "Interferencias", quieto: "Quieto"};

  const medidas = {};
  /** El texto, del tamaño que quepa y centrado por lo que se ve, no por su caja. */
  function silueta(texto, letra, ancho, alto, margen) {
    const g = lienzo(4, 4).getContext("2d"), clave = texto + letra; g.font = `200px letra_${letra}`; const m = medidas[clave] = g.measureText(texto), w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight || 1, h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent || 1, k = Math.min(ancho / w, alto / h);
    const c = lienzo(Math.ceil(w * k + margen * 2), Math.ceil(h * k + margen * 2)), q = c.getContext("2d"); q.font = `${200 * k}px letra_${letra}`; q.fillStyle = "#fff"; q.fillText(texto, margen + m.actualBoundingBoxLeft * k, margen + m.actualBoundingBoxAscent * k); c.margen = margen; c.w = w * k; c.h = h * k; return c;
  }
  const tintar = (s, color) => { const c = lienzo(s.width, s.height), g = c.getContext("2d"); g.drawImage(s, 0, 0); g.globalCompositeOperation = "source-in"; g.fillStyle = color; g.fillRect(0, 0, c.width, c.height); return c; };
  const engordar = (s, r, color, n = 28) => { const c = lienzo(s.width, s.height), g = c.getContext("2d"); for (let i = 0; i < n; i++) g.drawImage(s, r * Math.cos(i * TAU / n), r * Math.sin(i * TAU / n)); g.drawImage(s, 0, 0); g.globalCompositeOperation = "source-in"; g.fillStyle = color; g.fillRect(0, 0, c.width, c.height); return c; };
  /** La textura suelta, para envolver con ella el número en 3D. */
  function laTextura(o) { const c = lienzo(1024, 442), g = c.getContext("2d"); (TEXTURAS[o.textura] || TEXTURAS.blanco)[1](g, 1024, 442, o.color, o.color2, o.foto); return c; }
  const vivos = {};
  /** Las piezas que no cambian de un cuadro a otro, guardadas. */
  function piezas(o, ancho, alto) {
    const clave = JSON.stringify([o.dorsal, o.letra_dorsal, o.estilo, o.textura, o.color, o.color2, ancho, alto, o.textura === "foto" ? o.sello : 0]); if (vivos.clave === clave) return vivos.p; const s = silueta(o.dorsal.toUpperCase(), o.letra_dorsal, ancho, alto, 46), w = s.width, h = s.height;
    const oscuro = "#0b0e12", fuerte = [o.color, o.color2].find(c => luz(c) < .62) || oscuro, otro = [o.color2, o.color].find(c => c !== fuerte) || "#eef2f6", tex = lienzo(w, h), t = tex.getContext("2d"), M = s.margen; t.save(); t.beginPath(); t.rect(M, M, s.w, s.h); t.translate(M - 6, M - 6); (TEXTURAS[o.textura] || TEXTURAS.blanco)[1](t, Math.ceil(s.w + 12), Math.ceil(s.h + 12), o.color, o.color2, o.foto); t.restore();
    const cara = lienzo(w, h), c = cara.getContext("2d"); c.drawImage(s, 0, 0); c.globalCompositeOperation = "source-in"; c.drawImage(tex, 0, 0);
    if (["bloque", "bisel", "placa"].includes(o.estilo)) {
      // El canto: luz por arriba a la izquierda y sombra por abajo a la derecha, solo dentro de la letra.
      const g = Math.max(3, s.h * (o.estilo === "bisel" ? .038 : .020)), borde = (dx, dy, color, fuerza) => { const b = lienzo(w, h), q = b.getContext("2d"); q.filter = `blur(${g * .55}px)`; q.drawImage(s, dx, dy); q.filter = "none"; q.globalCompositeOperation = "source-out"; q.fillStyle = color; q.fillRect(0, 0, w, h); q.globalCompositeOperation = "destination-in"; q.drawImage(s, 0, 0); c.globalCompositeOperation = "source-atop"; c.globalAlpha = fuerza; c.drawImage(b, 0, 0); c.globalAlpha = 1; };
      borde(-g * .8, -g * .8, "#04060a", o.estilo === "bisel" ? .72 : .5); borde(g * .8, g * .8, "#ffffff", o.estilo === "bisel" ? .85 : .6);
      if (o.estilo === "bisel") { c.globalCompositeOperation = "source-atop"; const d = c.createLinearGradient(0, M, 0, M + s.h); d.addColorStop(0, "rgba(255,255,255,.30)"); d.addColorStop(.48, "rgba(255,255,255,.05)"); d.addColorStop(.5, "rgba(0,0,0,.16)"); d.addColorStop(1, "rgba(0,0,0,.02)"); c.fillStyle = d; c.fillRect(0, 0, w, h); }
    }
    const lado = luz(o.color) > .72 && luz(o.color2) < .72 ? o.color2 : o.color, p = {s, cara, w, h, fuerte, otro, oscuro, lado, capas: {}}, E = o.estilo;
    if (E === "bloque") p.capas.lados = Array.from({length: 10}, (_, i) => tintar(s, mezcla(mezcla(lado, "#04060a", .80), mezcla(lado, "#04060a", .22), i / 9)));
    if (E === "relieve") p.capas.lado = tintar(s, fuerte); if (E === "sombra" || E === "bisel" || E === "fallo") p.capas.sombra = tintar(s, oscuro);
    if (E === "contorno") p.capas.uno = engordar(s, s.h * .045, fuerte); if (E === "doble") { p.capas.dos = engordar(s, s.h * .085, otro); p.capas.uno = engordar(s, s.h * .042, fuerte === otro ? oscuro : fuerte); }
    if (E === "pegatina") { p.capas.dos = engordar(s, s.h * .078, "#ffffff"); p.capas.uno = engordar(s, s.h * .030, oscuro); }
    if (E === "neon" || E === "hueco") { const r = Math.max(2.5, s.h * .018), a = engordar(s, r, "#fff"), q = a.getContext("2d"); q.globalCompositeOperation = "destination-out"; q.drawImage(s, 0, 0); p.capas.tubo = a; p.capas.color = tintar(a, luz(o.color) > .02 ? o.color : o.color2); }
    // Lo oscuro se perdería contra el fondo: lleva un filo claro.
    if (["carbono", "espacio", "camuflaje", "fuego"].includes(o.textura) && ["bloque", "bisel", "sombra", "relieve", "limpio"].includes(E)) p.capas.filo = engordar(s, Math.max(1.2, s.h * .011), "#dfe6ee");
    vivos.clave = clave; return vivos.p = p;
  }

  /** El dorsal en el instante u (de 0 a 1), centrado en x, y. */
  function dorsal(g, o, x, y, ancho, alto, u) {
    if (!o.dorsal) return;
    if (o.estilo === "real" && o.dorsal.length <= 4) { if (Numero3D.dibujar(g, o, x, y, ancho * .98, alto * .97, u, laTextura)) return; o = {...o, estilo: "bloque"}; } else if (o.estilo === "real") o = {...o, estilo: "bloque"};
    const p = piezas(o, ancho, alto), E = o.estilo, V = o.animado === false ? "quieto" : o.movimiento || "quieto", poner = (c, dx = 0, dy = 0, k = 1, ch = 1) => { g.save(); g.translate(dx, dy); g.scale(k * ch, k); g.drawImage(c, -p.w / 2, -p.h / 2); g.restore(); }, sen = (n, f = 0) => Math.sin(TAU * (u * n + f));
    let ang = E === "bloque" ? -.40 : 0, cab = E === "bloque" ? .24 : 0, k = 1, dx = 0, dy = 0; if (V === "giro") { ang = .52 * sen(1); cab = .10 + .07 * sen(1, .25); } if (V === "latido") { const f = u * 4 % 1; k = 1 + .045 * (Math.exp(-((f - .12) ** 2) * 380) + .65 * Math.exp(-((f - .32) ** 2) * 380)); } if (V === "flota") { dy = 7 * sen(1); dx = 4 * sen(1, .25); ang += .06 * sen(1, .1); } if (V === "motor") { dx = 1.5 * sen(37) + .9 * sen(53); dy = 1.6 * sen(41, .3) + .7 * sen(67); }
    g.save(); g.translate(x + dx, y + dy); g.scale(k, k); const ch = Math.cos(ang), H_ = p.s.h;
    if (E === "placa") { const w = p.s.w + H_ * .42, h = H_ * 1.22, r = H_ * .13; g.save(); g.transform(ch, 0, -.10, 1, 0, 0); g.shadowColor = "rgba(0,0,0,.6)"; g.shadowBlur = 26; g.shadowOffsetY = 10; const d = g.createLinearGradient(0, -h / 2, 0, h / 2); d.addColorStop(0, mezcla(p.lado, "#ffffff", .12)); d.addColorStop(1, mezcla(p.lado, "#04060a", .42)); g.fillStyle = d; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, r); g.fill(); g.shadowColor = "transparent"; g.lineWidth = H_ * .022; g.strokeStyle = "#eef2f6"; g.beginPath(); g.roundRect(-w / 2 + H_ * .045, -h / 2 + H_ * .045, w - H_ * .09, h - H_ * .09, r * .72); g.stroke(); g.restore(); }
    if (E === "bloque" || V === "giro" && !["neon", "hueco"].includes(E)) {
      // Macizo: la misma silueta muchas veces hacia el fondo, cada vez más oscura. Con el giro se ve un costado o el otro.
      const N = Math.round(H_ * (E === "bloque" ? .27 : .09)), L = p.capas.lados || (p.capas.lados = Array.from({length: 10}, (_, i) => tintar(p.s, mezcla(mezcla(p.lado, "#04060a", .80), mezcla(p.lado, "#04060a", .22), i / 9))));
      g.save(); g.filter = "blur(9px)"; g.globalAlpha = .5; poner(L[0], -Math.sin(ang) * N * 1.1 + 6, Math.sin(cab) * N + 16, 1, ch); g.restore(); for (let z = N; z > 0; z--) poner(L[Math.min(9, Math.floor((1 - z / N) * 10))], Math.sin(-ang) * z, Math.sin(cab) * z, 1 - z * .0009, ch);
    }
    if (p.capas.sombra) { g.save(); if (E === "bisel") { g.filter = "blur(7px)"; g.globalAlpha = .8; } poner(p.capas.sombra, H_ * .04, H_ * .035, 1, ch); g.restore(); } if (p.capas.lado) for (let z = 9; z > 0; z--) poner(p.capas.lado, z * H_ * .014, z * H_ * .014, 1, ch);
    if (E === "pegatina") { g.save(); g.shadowColor = "rgba(0,0,0,.55)"; g.shadowBlur = 16; g.shadowOffsetY = 8; poner(p.capas.dos, 0, 0, 1, ch); g.restore(); poner(p.capas.uno, 0, 0, 1, ch); } else { if (p.capas.dos) poner(p.capas.dos, 0, 0, 1, ch); if (p.capas.uno) poner(p.capas.uno, 0, 0, 1, ch); }
    if (p.capas.filo) poner(p.capas.filo, 0, 0, 1, ch);
    if (E === "neon") {
      // Un tubo que tiembla un par de veces, como al encenderse.
      const t = o.animado === false ? 1 : 1 - .55 * Math.max(0, sen(23)) * (Math.abs(u - .62) < .035 ? 1 : 0) - .06 * (1 + sen(9)); g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = t; for (const [b, a] of [[26, .55], [12, .75], [5, .9]]) { g.filter = `blur(${b}px)`; g.globalAlpha = a * t; poner(p.capas.color, 0, 0, 1, ch); } g.filter = "none"; g.globalAlpha = t; poner(p.capas.color, 0, 0, 1, ch); g.globalAlpha = .82 * t; g.filter = "blur(1.2px)"; poner(p.capas.tubo, 0, 0, 1, ch); g.restore(); }
    else if (E === "hueco") { g.save(); g.shadowColor = "rgba(0,0,0,.7)"; g.shadowBlur = 8; poner(p.capas.tubo, 0, 0, 1, ch); g.restore(); }
    else {
      let cara = p.cara;
      if (V === "brillo" || V === "giro") {   // un reflejo que cruza la letra y descansa; al girar, sigue al ángulo
        const c = p.mano ||= lienzo(p.w, p.h), q = c.getContext("2d"), f = V === "giro" ? .5 + .75 * sen(1, .02) : u * 2 % 1 * 1.9 - .3; q.globalCompositeOperation = "copy"; q.drawImage(p.cara, 0, 0); q.globalCompositeOperation = "source-atop"; const X = p.w * f, d = q.createLinearGradient(X - 70, 0, X + 70, 46); d.addColorStop(0, "rgba(255,255,255,0)"); d.addColorStop(.42, "rgba(255,255,255,.30)"); d.addColorStop(.5, "rgba(255,255,255,.95)"); d.addColorStop(.58, "rgba(255,255,255,.30)"); d.addColorStop(1, "rgba(255,255,255,0)"); q.fillStyle = d; q.fillRect(0, 0, p.w, p.h); cara = c; }
      const roto = V === "fallo" && [[.18, .23], [.47, .49], [.71, .77]].some(([a, b]) => u >= a && u < b);
      if (roto) { const n = Math.floor(u * 90); g.save(); g.globalCompositeOperation = "lighter"; [[-9, "#ff1744"], [9, "#00e5ff"]].forEach(([d, c]) => { g.globalAlpha = .8; poner(tintar(p.s, c), d * (.5 + azar(n)), 0); }); g.restore(); for (let i = 0, y0 = 0; y0 < p.h; i++) { const h = 8 + 34 * azar(n * 7 + i), d = azar(n * 3 + i) > .62 ? (azar(n + i * 5) - .5) * 60 : 0; g.drawImage(cara, 0, y0, p.w, h, -p.w / 2 + d, -p.h / 2 + y0, p.w, h); y0 += h; } } else poner(cara, 0, 0, 1, ch);
    }
    g.restore();
  }

  const nombres = {};
  /** La franja con el nombre. y: el centro. */
  function nombre(g, o, y) {
    if (!o.nombre) return; const clave = o.nombre + o.letra_nombre; if (nombres.clave !== clave) { nombres.clave = clave; nombres.s = silueta(o.nombre.toUpperCase(), o.letra_nombre, 700, 50, 6); } const s = nombres.s; g.fillStyle = "rgba(9,11,15,.94)"; g.fillRect(0, y - 46, W, 92); g.fillStyle = o.color; g.fillRect(0, y - 46, W, 5); g.fillStyle = o.color2; g.fillRect(0, y + 41, W, 5); g.drawImage(s, (W - s.width) / 2, y - s.height / 2);
  }
  /** Todo lo que va encima del fondo. */
  function encima(g, o, u) {
    const hay = !!o.dorsal, si = !!o.nombre; dorsal(g, o, W / 2, si ? 162 : 215, 640, si ? 226 : 290, u); if (si) nombre(g, o, hay ? 364 : 226);
    if (!hay && !si) dorsal(g, {...o, dorsal: "SPOTTER IA"}, W / 2, 215, 680, 120, u);
  }
  function velo(g) { const d = g.createLinearGradient(0, 0, 0, H); d.addColorStop(0, "rgba(11,14,18,.05)"); d.addColorStop(.6, "rgba(11,14,18,.16)"); d.addColorStop(1, "rgba(11,14,18,.62)"); g.fillStyle = d; g.fillRect(0, 0, W, H); }
  /** Una muestra pequeña, para elegir. */
  function muestra(c, o) { const g = c.getContext("2d"), v = {...vivos}; g.clearRect(0, 0, c.width, c.height); vivos.clave = "";
    if (o.estilo === "real") { const l = lienzo(W, H); dorsal(l.getContext("2d"), {...o, animado: false}, W / 2, H / 2, W * .78, H * .68, 0); g.drawImage(l, 0, (c.height - c.width * H / W) / 2, c.width, c.width * H / W); Object.assign(vivos, v); return; } dorsal(g, {...o, animado: false}, c.width / 2, c.height / 2, c.width * .74, c.height * .62, .0); Object.assign(vivos, v); }
  return {TEXTURAS, ESTILOS, MOVIMIENTOS, MOVIMIENTOS_3D: Numero3D.NOMBRES, encima, velo, muestra, dorsal};
})();
