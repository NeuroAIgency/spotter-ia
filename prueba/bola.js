// La bola: una brasa que respira en reposo, late con tu voz, se calienta pensando y se convierte en la onda de la suya.
const Bola = (() => {
  const lienzo = document.getElementById("bola"), p = lienzo.getContext("2d"), dock = document.getElementById("presencia");
  const PUNTOS = 120, CAPAS = 3, mezcla = (a, b, k) => a + (b - a) * k, limite = (x, a, b) => Math.max(a, Math.min(b, x));
  // Cada estado: tres colores (capa de fuera a dentro), tamaño, deformación, giro y brillo.
  const HUMOR = {
    arrancando: {c: [[90, 60, 30], [150, 95, 30], [220, 150, 60]], r: .62, def: .05, giro: .5, luz: .35},
    lista: {c: [[120, 62, 18], [196, 116, 16], [255, 196, 92]], r: .6, def: .035, giro: .22, luz: .4},
    elegir: {c: [[150, 90, 0], [255, 176, 0], [255, 226, 150]], r: .72, def: .05, giro: .5, luz: .7},
    escuchando: {c: [[24, 92, 190], [74, 168, 255], [206, 236, 255]], r: .78, def: .05, giro: .5, luz: .8},
    pensando: {c: [[214, 52, 20], [255, 122, 24], [255, 214, 120]], r: .86, def: .17, giro: 2.1, luz: .95},
    hablando: {c: [[226, 88, 18], [255, 176, 0], [255, 236, 190]], r: .8, def: .05, giro: .6, luz: 1},
    spotter: {c: [[196, 24, 30], [255, 90, 77], [255, 208, 200]], r: .84, def: .05, giro: .6, luz: 1},
    parado: {c: [[70, 74, 82], [100, 106, 116], [150, 158, 168]], r: .5, def: 0, giro: 0, luz: .15}
  };
  const v = {c: HUMOR.lista.c.map(x => [...x]), r: .5, def: .03, giro: .2, luz: .2, onda: 0, centro: 0, mic: 0, fuerza: 0, bandas: new Array(8).fill(0), calor: 0, impulso: 0};
  let estado = "arrancando", sonido = null, empieza = 0, mic = 0, pensandoDesde = 0, fase = 0, antes = 0, chispas = [], ancho = 0, alto = 0, viva = true, reloj = 0;
  const CRECE = new Set(["escuchando", "pensando", "hablando", "spotter"]);
  const calma = () => !viva || matchMedia("(prefers-reduced-motion: reduce)").matches;

  function medir() {
    const d = Math.min(devicePixelRatio || 1, 1.5); ancho = dock.clientWidth; alto = dock.clientHeight;
    if (lienzo.width !== Math.round(ancho * d) || lienzo.height !== Math.round(alto * d)) { lienzo.width = Math.round(ancho * d); lienzo.height = Math.round(alto * d); }
    p.setTransform(d, 0, 0, d, 0, 0);
  }
  // Ruido suave y barato: tres senos que no encajan entre sí.
  const ruido = (a, t, s) => (Math.sin(a * 2 + t * 1.1 + s) + Math.sin(a * 3 - t * 1.7 + s * 2.3) + Math.sin(a * 5 + t * .9 + s * 4.1) * .5) / 2.5;

  function cuadro() {
    if (!sonido) return null;
    const t = (performance.now() - empieza) / 1000; if (t < 0 || t > sonido.dura + .3) return null;
    const i = Math.min(sonido.cuadros.length - 1, t * 30), a = sonido.cuadros[Math.floor(i)], b = sonido.cuadros[Math.min(sonido.cuadros.length - 1, Math.floor(i) + 1)];
    return a ? a.map((x, k) => mezcla(x, b[k], i % 1) / 100) : null;
  }

  function avanzar(dt) {
    const quieto = calma(), H = HUMOR[estado] || HUMOR.lista, k = quieto ? 1 : 1 - Math.exp(-dt * 6), rapido = 1 - Math.exp(-dt * 22);
    const s = cuadro(), habla = (estado === "hablando" || estado === "spotter");
    v.c.forEach((c, i) => c.forEach((_, j) => c[j] = mezcla(c[j], H.c[i][j], k)));
    for (const x of ["r", "def", "giro", "luz"]) v[x] = mezcla(v[x], H[x], k);
    v.onda = quieto ? +habla : limite(mezcla(v.onda, habla ? 1.02 : -.02, 1 - Math.exp(-dt * (habla ? 7 : 9))), 0, 1);
    v.centro = quieto ? +CRECE.has(estado) : mezcla(v.centro, CRECE.has(estado) ? 1 : 0, 1 - Math.exp(-dt * 7));
    v.mic = mezcla(v.mic, mic, rapido); v.fuerza = mezcla(v.fuerza, s ? s[0] : 0, rapido); v.bandas.forEach((b, i) => v.bandas[i] = mezcla(b, s ? s[i + 1] : 0, rapido));
    // Cuanto más piensa, más se calienta: de rojo a casi blanco en unos doce segundos.
    v.calor = mezcla(v.calor, estado === "pensando" ? limite((performance.now() - pensandoDesde) / 12000, 0, 1) : 0, k); v.impulso *= Math.exp(-dt * 5);
    fase += dt * (quieto ? 0 : v.giro * (1 + v.calor * .8));
    if (estado === "pensando" && !quieto && chispas.length < 26 && Math.random() < dt * (9 + 16 * v.calor)) {
      const a = Math.random() * 6.28; chispas.push({a, d: 1, va: 1.6 + Math.random() * 1.8, vd: .25 + Math.random() * .55, vida: 1, gasta: .7 + Math.random() * .8});
    }
    chispas = chispas.filter(c => { c.a += c.va * dt; c.d += c.vd * dt; c.vida -= c.gasta * dt; return c.vida > 0; });
  }

  function contorno(capa, cx, cy, R, largo) {
    const o = v.onda, suave = o * o * (3 - 2 * o), escucha = v.mic * .28, pasos = [];
    for (let i = 0; i < PUNTOS; i++) {
      const a = i / PUNTOS * Math.PI * 2, r = R * (1 - capa * .2) * (1 + (v.def + v.calor * .05 + escucha) * ruido(a + fase * (capa % 2 ? -1 : 1) * .7, fase * 1.6, capa * 1.9) + v.impulso * .12);
      const bx = Math.cos(a) * r, by = Math.sin(a) * r;
      // En la onda, la mitad de arriba del contorno es el borde superior de la cinta y la de abajo, el inferior.
      const u = Math.cos(a), sobre = Math.sin(a) < 0 ? -1 : 1, punta = Math.pow(1 - u * u, 1.4), t = fase * 3 + capa * 1.3;
      let y = 0; for (let b = 0; b < 8; b++) y += Math.sin(u * (2.4 + b * 2.3) * (1 + capa * .13) + t * (b % 2 ? -1.3 : 1.1) + b * 1.7) * v.bandas[b] * (1 - b * .06);
      const altura = R * 1.15 * punta, empuje = v.fuerza * v.fuerza * 1.5, oy = Math.tanh(y * (.95 - capa * .2) * empuje) * altura + sobre * (1 + punta * v.fuerza * (8 - capa * 2.2)), ox = u * largo * (1 - capa * .05);
      pasos.push([cx + mezcla(bx, ox, suave), cy + mezcla(by, oy, suave)]);
    }
    return pasos;
  }
  function trazar(q) {
    p.beginPath(); const n = q.length; let ax = (q[n - 1][0] + q[0][0]) / 2, ay = (q[n - 1][1] + q[0][1]) / 2; p.moveTo(ax, ay);
    for (let i = 0; i < n; i++) { const b = q[(i + 1) % n]; p.quadraticCurveTo(q[i][0], q[i][1], (q[i][0] + b[0]) / 2, (q[i][1] + b[1]) / 2); } p.closePath();
  }
  const tono = (c, a, blanco = 0) => `rgba(${c.map(x => Math.round(mezcla(x, 255, blanco))).join(",")},${a})`;

  function dibujar() {
    p.clearRect(0, 0, ancho, alto);
    const base = Math.min(alto, 118) / 2, aliento = calma() ? 0 : Math.sin(fase * 5) * .03, R = base * (v.r + aliento + v.mic * .16) * .92;
    const cx = mezcla(38, ancho / 2, v.centro), cy = mezcla(alto / 2, Math.min(alto / 2, 62), v.centro), largo = Math.min(ancho * .36, 330);
    p.globalCompositeOperation = "lighter";
    // Resplandor. Al hablar se estira con la onda.
    const g = p.createRadialGradient(0, 0, 0, 0, 0, R * 2.1), brillo = v.luz * (.34 + .3 * v.fuerza + .25 * v.calor + .3 * v.mic); g.addColorStop(0, tono(v.c[1], brillo)); g.addColorStop(.45, tono(v.c[0], brillo * .38)); g.addColorStop(1, tono(v.c[0], 0));
    p.save(); p.translate(cx, cy); p.scale(1 + v.onda * 2.6, 1 - v.onda * .3); p.fillStyle = g; p.fillRect(-R * 2.1, -R * 2.1, R * 4.2, R * 4.2); p.restore();
    // Al escuchar, tu voz sale en anillos.
    if (v.mic > .04 && !calma()) for (let i = 0; i < 3; i++) { const e = (fase * .9 + i / 3) % 1; p.beginPath(); p.arc(cx, cy, R * (1.05 + e * (.25 + v.mic * .5)), 0, 6.29); p.strokeStyle = tono(v.c[1], (1 - e) * v.mic * .5); p.lineWidth = 1.5; p.stroke(); }
    for (let capa = 0; capa < CAPAS; capa++) {
      const q = contorno(capa, cx, cy, R, largo); trazar(q);
      const lejos = mezcla(R, largo, v.onda), l = p.createRadialGradient(cx - R * .28 * (1 - v.onda), cy - R * .32 * (1 - v.onda), 0, cx, cy, lejos * 1.05), op = mezcla(.34 + capa * .12, .5 + capa * .16, v.onda), blanco = v.calor * .35 * (capa + 1) / 3;
      l.addColorStop(0, tono(v.c[2], op, blanco)); l.addColorStop(.5, tono(v.c[1], op * .92, blanco)); l.addColorStop(1, tono(v.c[0], op * mezcla(.55, .1, v.onda))); p.fillStyle = l; p.fill();
    }
    chispas.forEach(c => { const x = cx + Math.cos(c.a) * R * c.d, y = cy + Math.sin(c.a) * R * c.d, x2 = cx + Math.cos(c.a - .16) * R * (c.d - .05), y2 = cy + Math.sin(c.a - .16) * R * (c.d - .05); p.beginPath(); p.moveTo(x2, y2); p.lineTo(x, y); p.strokeStyle = tono(v.c[2], c.vida * .9 * (1 - v.onda)); p.lineWidth = 1.6; p.lineCap = "round"; p.stroke(); });
    p.globalCompositeOperation = "source-over";
  }

  // En reposo bastan pocos fotogramas; con el juego delante, la mitad. Si no se ve, ninguno.
  function cada() {
    const moviendo = v.onda > .01 && v.onda < 1 || Math.abs(v.centro - CRECE.has(estado)) > .01;
    if (calma()) return estado === "hablando" || estado === "spotter" ? 66 : 250;
    return estado === "lista" && !moviendo || estado === "parado" ? 66 : document.hasFocus() ? 0 : 30;
  }
  function bucle(ahora) {
    requestAnimationFrame(bucle);
    if (document.hidden || ahora - reloj < cada() - 2) return;
    const dt = Math.min(.1, (ahora - (antes || ahora)) / 1000); antes = reloj = ahora; medir(); avanzar(dt); dibujar();
  }
  requestAnimationFrame(bucle);
  return {
    estado(e) { if (e === estado) return; if (e === "pensando") pensandoDesde = performance.now(); v.impulso = 1; estado = e; },
    mic(x) { mic = Math.sqrt(x); },
    sonar(s, t) { const nuevo = performance.now() - t * 1000; if (s) sonido = s; empieza = s || Math.abs(nuevo - empieza) > 150 ? nuevo : mezcla(empieza, nuevo, .1); },
    callar() { sonido = null; },
    viva(x) { viva = x; },
    crece: e => CRECE.has(e),
    quieta: calma
  };
})();
