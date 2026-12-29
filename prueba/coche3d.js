// El coche en 3D, medio transparente. Con Assetto Corsa es el modelo real del que se lleva; de los juegos que no dejan leerlo, uno genérico.
// Gomas y frenos se tiñen por temperatura o desgaste, el motor por su calor y la carrocería por dónde ha recibido.
const Coche3D = (() => {
  const VISTA = {giro: .85, alto: .36, tocado: false}, COLOR = {frio: [.26, .55, 1], bien: [.24, .81, .42], ojo: [1, .69, 0], mal: [1, .30, .24], nada: [.36, .41, .47]};
  const mezcla = (a, b, k) => a.map((x, i) => x + (b[i] - x) * Math.max(0, Math.min(1, k))), escala = (v, pasos) => { if (v <= pasos[0][0]) return pasos[0][1]; for (let i = 1; i < pasos.length; i++) if (v <= pasos[i][0]) return mezcla(pasos[i - 1][1], pasos[i][1], (v - pasos[i - 1][0]) / (pasos[i][0] - pasos[i - 1][0])); return pasos.at(-1)[1]; };
  const TONO = {goma: v => escala(v, [[55, COLOR.frio], [78, COLOR.bien], [100, COLOR.bien], [112, COLOR.ojo], [125, COLOR.mal]]), vida: v => escala(v, [[22, COLOR.mal], [45, COLOR.ojo], [75, COLOR.bien]]), freno: v => escala(v, [[120, COLOR.frio], [320, COLOR.bien], [600, COLOR.ojo], [800, COLOR.mal]]), motor: v => escala(v, [[45, COLOR.frio], [75, COLOR.bien], [102, COLOR.bien], [112, COLOR.ojo], [122, COLOR.mal]]), golpe: v => escala(v, [[0, [.42, .56, .74]], [1, COLOR.ojo], [30, COLOR.mal]])};
  // Medio metro por unidad, más o menos. x: a los lados; y: hacia arriba; z: hacia delante.
  const RUEDAS = [[.90, .36, 1.42], [-.90, .36, 1.42], [.90, .37, -1.38], [-.90, .37, -1.38]];   // mirando hacia delante, la izquierda es x positiva
  // Cortes de la carrocería, del morro a la cola: z, medio ancho, bajos, hombro, techo y medio ancho del techo.
  const CORTES = [[2.32, .52, .20, .30, .34, .40], [2.20, .80, .15, .38, .44, .62], [1.90, .93, .13, .50, .56, .72], [1.42, .97, .13, .62, .68, .76], [.95, .95, .12, .64, .74, .74], [.62, .93, .12, .66, .82, .72], [.12, .93, .12, .68, 1.12, .56], [-.35, .94, .12, .70, 1.17, .54], [-.80, .95, .12, .73, 1.10, .53], [-1.38, .99, .13, .76, .92, .60], [-1.85, .98, .17, .74, .82, .66], [-2.18, .90, .26, .68, .74, .66], [-2.26, .84, .32, .62, .66, .60]];
  const zonaDe = (x, z) => z > 1.15 ? "delante" : z < -1.25 ? "detras" : Math.abs(x) < .6 ? "centro" : x > 0 ? "izquierda" : "derecha";
  function malla() { const p = [], n = [], c = [], partes = {}; return {p, n, c, partes, tri(a, b, d, parte) { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]]; let m = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...m) || 1; m = m.map(q => q / l); (partes[parte] ||= []).push(p.length / 3); for (const q of [a, b, d]) { p.push(...q); n.push(...m); c.push(.5, .5, .5); } }, cara(a, b, d, e, parte) { this.tri(a, b, d, parte); this.tri(a, d, e, parte); }}; }
  function caja(m, x, y, z, w, h, l, parte) { const v = [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]].map(q => [x + q[0] * w, y + q[1] * h, z + q[2] * l]); [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]].forEach(([a, b, c, d]) => m.cara(v[a], v[b], v[c], v[d], parte)); }
  function rueda(m, [x, y, z], radio, ancho, dentro, parte) { const N = 28, en = (r, a, s) => [x + s * ancho, y + r * Math.sin(a), z + r * Math.cos(a)]; for (let i = 0; i < N; i++) { const a = i / N * Math.PI * 2, b = (i + 1) / N * Math.PI * 2; m.cara(en(radio, a, -1), en(radio, b, -1), en(radio, b, 1), en(radio, a, 1), parte); for (const s of [-1, 1]) m.cara(en(dentro, a, s), en(radio, a, s), en(radio, b, s), en(dentro, b, s), parte); m.cara(en(dentro, a, 1), en(dentro, b, 1), en(dentro, b, -1), en(dentro, a, -1), parte); } }
  function construir() {
    const solido = malla(), cuerpo = malla(), lineas = [];
    RUEDAS.forEach((r, i) => { rueda(solido, r, .35, .135, .235, "goma" + i); rueda(solido, [r[0] - Math.sign(r[0]) * .03, r[1], r[2]], .20, .022, .07, "freno" + i); });
    caja(solido, 0, .40, 1.32, .27, .20, .42, "motor"); caja(solido, 0, .30, -.1, .10, .06, 1.05, "caja"); caja(solido, 0, .10, 0, .74, .012, 2.0, "suelo");
    const corte = ([z, w, b, h, t, wt]) => [[-w * .94, b, z], [-w, (b + h) / 2, z], [-w * .97, h, z], [-wt, t, z], [wt, t, z], [w * .97, h, z], [w, (b + h) / 2, z], [w * .94, b, z]], C = CORTES.map(corte);
    for (let i = 0; i + 1 < C.length; i++) for (let k = 0; k < 7; k++) { const a = C[i][k], b = C[i][k + 1], c = C[i + 1][k + 1], d = C[i + 1][k]; cuerpo.cara(a, b, c, d, zonaDe((a[0] + b[0]) / 2, (a[2] + d[2]) / 2)); }
    for (const [q, z] of [[C[0], "delante"], [C.at(-1), "detras"]]) for (let k = 1; k < 7; k++) cuerpo.tri(q[0], q[k], q[k + 1], z);
    caja(cuerpo, 0, 1.12, -2.12, .92, .018, .15, "detras"); for (const s of [-1, 1]) { caja(cuerpo, s * .92, 1.06, -2.12, .012, .11, .18, "detras"); caja(cuerpo, s * .42, .92, -2.02, .014, .20, .05, "detras"); } caja(cuerpo, 0, .11, 2.33, .90, .012, .16, "delante");
    C.forEach((q, i) => { if ([0, 3, 5, 6, 8, 9, 12].includes(i)) for (let k = 0; k < 7; k++) lineas.push(...q[k], ...q[k + 1]); }); for (let i = 0; i + 1 < C.length; i++) for (const k of [0, 2, 3, 4, 5, 7]) lineas.push(...C[i][k], ...C[i + 1][k]);
    return {solido, cuerpo, lineas};
  }
  const VERT = "attribute vec3 p,n,c;uniform mat4 M;uniform mat3 G;varying vec3 vn,vc;void main(){gl_Position=M*vec4(p,1.);vn=G*n;vc=c;}", FRAG = "precision mediump float;varying vec3 vn,vc;uniform float A,L;void main(){vec3 n=normalize(vn);float d=abs(dot(n,normalize(vec3(.35,.8,.55)))),b=pow(1.-abs(n.z),2.2);gl_FragColor=vec4(mix(vc,vc*(.30+.80*d)+b*.22*vc,L),A*(L>.5?(.55+.9*b):1.));}";

  // El modelo de verdad: cada punto dice de qué pieza es y el color sale de una tabla. Las siluetas se marcan y el centro se deja ver.
  const VERT_REAL = "attribute vec3 p,n;attribute float q;uniform mat4 M;uniform mat3 G;uniform vec4 T[16];varying vec3 vn;varying vec4 vc;void main(){gl_Position=M*vec4(-p.x,p.y,-p.z,1.);vn=G*vec3(-n.x,n.y,-n.z);vc=T[int(q+.5)];}", FRAG_REAL = "precision mediump float;varying vec3 vn;varying vec4 vc;uniform float X;void main(){vec3 n=normalize(vn);float f=1.-abs(n.z),d=abs(dot(n,normalize(vec3(.35,.8,.55))));gl_FragColor=X>.5?vec4(vc.rgb*(.55+.6*f)+.12*f,vc.a*(.09+.66*f*f)):vec4(vc.rgb*(.28+.80*d)+.10*f*f,1.);}";
  const PIEZA = {delante: 0, detras: 1, izquierda: 2, derecha: 3, centro: 4, goma: 5, freno: 9, motor: 13, llanta: 14, cristal: 15};

  /** Lo monta en una caja. poner(datos) lo actualiza; solo dibuja mientras se ve. */
  function montar(raiz) {
    const l = document.createElement("canvas"), rotulos = el("div", null, "rotulos3d"), g = l.getContext("webgl", {antialias: true, alpha: true, premultipliedAlpha: false}); raiz.replaceChildren(l, rotulos); if (!g) { raiz.replaceChildren(el("p", "Este PC no puede dibujar en 3D.", "nota")); return {poner() {}}; }
    const compila = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); return x; }, pr = g.createProgram(); g.attachShader(pr, compila(g.VERTEX_SHADER, VERT)); g.attachShader(pr, compila(g.FRAGMENT_SHADER, FRAG)); g.linkProgram(pr); g.useProgram(pr);
    const u = k => g.getUniformLocation(pr, k), [uM, uG, uA, uL] = ["M", "G", "A", "L"].map(u), at = ["p", "n", "c"].map(k => g.getAttribLocation(pr, k)), {solido, cuerpo, lineas} = construir(), sube = (d, tipo) => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, new Float32Array(d), tipo || g.STATIC_DRAW); return b; };
    const L = {p: lineas, n: lineas.map((_, i) => i % 3 === 1 ? 1 : 0), c: lineas.map(() => .62)}, B = [solido, cuerpo, L].map(m => ({n: m.p.length / 3, p: sube(m.p), nn: sube(m.n), c: sube(m.c, g.DYNAMIC_DRAW), color: new Float32Array(m.c)}));
    const tinta = (m, b, parte, color) => { for (const i of m.partes[parte] || []) for (let k = 0; k < 3; k++) b.color.set(color, (i + k) * 3); }, usa = b => { [[b.p, 0], [b.nn, 1], [b.c, 2]].forEach(([x, i]) => { g.bindBuffer(g.ARRAY_BUFFER, x); g.enableVertexAttribArray(at[i]); g.vertexAttribPointer(at[i], 3, g.FLOAT, false, 0, 0); }); };
    const enlaza = (v, f) => { const x = g.createProgram(); g.attachShader(x, compila(g.VERTEX_SHADER, v)); g.attachShader(x, compila(g.FRAGMENT_SHADER, f)); g.linkProgram(x); return x; }, pr2 = enlaza(VERT_REAL, FRAG_REAL), u2 = k => g.getUniformLocation(pr2, k), [vM, vG, vT, vX] = ["M", "G", "T", "X"].map(u2), at2 = ["p", "n", "q"].map(k => g.getAttribLocation(pr2, k)), tabla = new Float32Array(64), pon = (i, k, a = 1) => tabla.set([...k, a], i * 4);
    let real = null, cual = "", quieto = false, fallo = "";
    async function traer(id) {
      if (cual === id) return; cual = id; fallo = ""; if (real) { g.deleteBuffer(real.b); real = null; } datos = null; if (!id) return;
      try { const r = await fetch("/api/silueta?c=" + encodeURIComponent(id), {headers: {"X-Token": TOKEN}}); if (!r.ok) throw Error((await r.json()).error); const a = await r.arrayBuffer(); if (cual !== id) return; const n = new DataView(a).getUint32(0, true), f = JSON.parse(new TextDecoder().decode(new Uint8Array(a, 4, n))), b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, new Uint8Array(a, 4 + n), g.STATIC_DRAW); real = {b, f}; } catch (e) { fallo = e.message; }
      datos = null; if (ultimo?.carrera) pintarCoche3D(ultimo.carrera);
    }
    let datos = null, M = null, visible = false, vivo = false, antes = 0; const etiquetas = RUEDAS.map(() => { const e = el("div", null, "rotulo3d"); e.append(document.createElement("b"), document.createElement("small")); rotulos.append(e); return e; });
    const por = (a, b) => { const r = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) r[i * 4 + j] += b[i * 4 + k] * a[k * 4 + j]; return r; };
    function camara() {
      const ancho = l.clientWidth, alto = l.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (!ancho) return false; if (l.width !== Math.round(ancho * d)) { l.width = Math.round(ancho * d); l.height = Math.round(alto * d); } g.viewport(0, 0, l.width, l.height);
      const [cy, sy, cx, sx] = [Math.cos(VISTA.giro), Math.sin(VISTA.giro), Math.cos(VISTA.alto), Math.sin(VISTA.alto)], R = [cy, sx * sy, -cx * sy, 0, 0, cx, sx, 0, sy, -sx * cy, cx * cy, 0, 0, 0, 0, 1], f = 3.1, asp = ancho / alto, lejos = Math.max(6.3, 9.6 / asp) * (real ? Math.max(.7, real.f.largo / 4.6) : 1), P = [f / asp, 0, 0, 0, 0, f, 0, 0, 0, 0, -1.02, -1, 0, 0, -.2, 0], T_ = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -.12, -lejos, 1], O = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -.48, 0, 1];
      M = por(P, por(T_, por(R, O))); g.useProgram(real ? pr2 : pr); g.uniformMatrix4fv(real ? vM : uM, false, M); g.uniformMatrix3fv(real ? vG : uG, false, [R[0], R[1], R[2], R[4], R[5], R[6], R[8], R[9], R[10]]); return true;
    }
    function pinta() {
      if (!camara()) return; g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.enable(g.DEPTH_TEST); g.disable(g.CULL_FACE); g.enable(g.BLEND); g.blendFuncSeparate(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA, g.ONE, g.ONE_MINUS_SRC_ALPHA);
      if (real) {
        g.bindBuffer(g.ARRAY_BUFFER, real.b); [[3, g.FLOAT, false, 0], [3, g.BYTE, true, 12], [1, g.UNSIGNED_BYTE, false, 15]].forEach(([n, tipo, norma, d], i) => { g.enableVertexAttribArray(at2[i]); g.vertexAttribPointer(at2[i], n, tipo, norma, 16, d); }); g.uniform4fv(vT, tabla);
        const saca = l => l.forEach(k => { const r = real.f.piezas[k]; if (r) g.drawArrays(g.TRIANGLES, r[0], r[1]); }); g.uniform1f(vX, 0); saca([14, 13, 9, 10, 11, 12, 5, 6, 7, 8]); g.uniform1f(vX, 1); g.depthMask(false); saca([4, 2, 3, 0, 1, 15]); g.depthMask(true); return rotula(real.f.ruedas.map(([x, y, z]) => [-x, y, -z]));
      }
      g.uniform1f(uL, .4); g.uniform1f(uA, 1); usa(B[0]); g.drawArrays(g.TRIANGLES, 0, B[0].n); g.depthMask(false); g.uniform1f(uL, 1); g.uniform1f(uA, .46); usa(B[1]); g.drawArrays(g.TRIANGLES, 0, B[1].n); g.uniform1f(uL, 0); g.uniform1f(uA, .5); usa(B[2]); g.drawArrays(g.LINES, 0, B[2].n); g.depthMask(true); rotula(RUEDAS);
    }
    function rotula(ruedas) {
      ruedas.forEach(([x, y, z], i) => { const q = [x * 1.25, y + .42, z, 1], r = [0, 1, 2, 3].map(k => M[k] * q[0] + M[4 + k] * q[1] + M[8 + k] * q[2] + M[12 + k]); etiquetas[i].style.transform = `translate(-50%,-50%) translate(${((r[0] / r[3]) * .5 + .5) * l.clientWidth}px,${(.5 - (r[1] / r[3]) * .5) * l.clientHeight}px)`; });
    }
    const paso = t => { if (!visible || !vivo) { vivo = false; return; } const dt = Math.min(.05, (t - antes) / 1000); antes = t; if (!VISTA.tocado && !quieto) VISTA.giro += dt * .22; pinta(); if (VISTA.tocado || quieto) { vivo = false; return; } requestAnimationFrame(paso); };
    const anima = () => { if (!visible) return; if (document.body.classList.contains("quieto") || VISTA.tocado || quieto) return pinta(); if (!vivo) { vivo = true; antes = performance.now(); requestAnimationFrame(paso); } };
    new IntersectionObserver(e => { visible = e[0].isIntersecting; anima(); }).observe(l); new ResizeObserver(() => visible && pinta()).observe(l);
    let de = null; l.onpointerdown = e => { de = [e.clientX, e.clientY]; VISTA.tocado = true; l.setPointerCapture(e.pointerId); }; l.onpointermove = e => { if (!de) return; VISTA.giro += (e.clientX - de[0]) * .009; VISTA.alto = Math.max(-.05, Math.min(1.35, VISTA.alto + (e.clientY - de[1]) * .007)); de = [e.clientX, e.clientY]; pinta(); }; l.onpointerup = l.onpointercancel = () => { de = null; };
    l.tabIndex = 0; l.setAttribute("role", "img"); l.setAttribute("aria-label", T("El coche en 3D. Con las flechas se gira.")); l.onkeydown = e => { const k = {ArrowLeft: [-.15, 0], ArrowRight: [.15, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1]}[e.key]; if (!k) return; e.preventDefault(); VISTA.tocado = true; VISTA.giro += k[0]; VISTA.alto = Math.max(-.05, Math.min(1.35, VISTA.alto + k[1])); pinta(); };
    return {get real() { return !!real; }, get fallo() { return fallo; }, poner(d, que) {
      // Con un juego en marcha no gira solo: dibujar sin parar un coche entero le quitaría gráfica al juego.
      quieto = !d.libre; traer(d.modelo || ""); const firma = JSON.stringify([d, que, !!real]); if (firma === datos) return quieto ? undefined : anima(); datos = firma;
      if (real) {
        const zr = d.zonas || {}; for (const k of ["delante", "detras", "izquierda", "derecha", "centro"]) pon(PIEZA[k], TONO.golpe(zr[k] || 0), zr[k] ? 1.5 : 1); pon(PIEZA.llanta, [.34, .38, .43]); pon(PIEZA.cristal, [.45, .62, .78], .8); pon(PIEZA.motor, d.agua > 0 ? TONO.motor(d.agua) : COLOR.nada);
        d.ruedas.forEach((r, i) => { const v = que === "vida" ? r.goma : r.temp; pon(PIEZA.goma + i, v > 0 ? TONO[que === "vida" ? "vida" : "goma"](v) : COLOR.nada); pon(PIEZA.freno + i, r.freno > 0 ? TONO.freno(r.freno) : [.62, .67, .73]); });
      }
      d.ruedas.forEach((r, i) => { const v = que === "vida" ? r.goma : r.temp; tinta(solido, B[0], "goma" + i, v > 0 ? TONO[que === "vida" ? "vida" : "goma"](v) : COLOR.nada); tinta(solido, B[0], "freno" + i, r.freno > 0 ? TONO.freno(r.freno) : [.62, .67, .73]); const [b, s] = etiquetas[i].children; b.textContent = que === "vida" ? (r.goma > 0 ? r.goma + " %" : "–") : r.temp > 0 ? r.temp + "°" : "–"; s.textContent = que === "vida" ? (r.presion > 0 ? r.presion : "") : r.freno > 0 ? `${T("freno")} ${r.freno}°` : ""; });
      tinta(solido, B[0], "motor", d.agua > 0 ? TONO.motor(d.agua) : COLOR.nada); tinta(solido, B[0], "caja", [.36, .41, .47]); tinta(solido, B[0], "suelo", [.10, .12, .15]);
      const z = d.zonas || {}; for (const k of ["delante", "detras", "izquierda", "derecha", "centro"]) tinta(cuerpo, B[1], k, TONO.golpe(z[k] || 0)); [0, 1].forEach(i => { g.bindBuffer(g.ARRAY_BUFFER, B[i].c); g.bufferData(g.ARRAY_BUFFER, B[i].color, g.DYNAMIC_DRAW); }); if (visible && !vivo) pinta(); anima();
    }};
  }
  return {montar};
})();
let Coche3DVivo = null, Coche3DQue = "temp";
const DE_DANOS = {delante: "Delante", detras: "Detrás", izquierda: "Izquierda", derecha: "Derecha", centro: "Centro", motor: "Motor", aerodinamica: "Aerodinámica", frenos: "Frenos", suspension: "Suspensión", transmision: "Transmisión"};
function pintarCoche3D(c) {
  Coche3DVivo ||= Coche3D.montar($("coche3d")); Coche3DVivo.poner({ruedas: c.ruedas, agua: c.agua, zonas: c.danos, modelo: c.modelo3d?.id, libre: !!ultimo.banco}, Coche3DQue);
  const m = c.modelo3d; poner("coche3dQuien", !m ? "Este coche es genérico: de este juego no puedo leer el modelo. En Assetto Corsa sale el tuyo." : Coche3DVivo.real ? (m.exacto ? `Modelo real: ${m.nombre}` : `Modelo de Assetto Corsa: ${m.nombre}`) : Coche3DVivo.fallo ? Coche3DVivo.fallo : "Preparando el modelo de tu coche. La primera vez tarda unos segundos.");
  document.querySelectorAll("[data-c3d]").forEach(b => { const si = b.dataset.c3d === Coche3DQue; b.classList.toggle("activo", si); b.setAttribute("aria-pressed", si); b.onclick = () => { Coche3DQue = b.dataset.c3d; pintarCoche3D(ultimo.carrera); }; });
  poner("coche3dMotor", c.agua > 0 ? `${c.agua}°` : "–"); const d = Object.entries(c.danos || {}); poner("coche3dDanos", c.danos === null ? "Este juego no informa de los daños." : d.length ? d.map(([k, v]) => `${T(DE_DANOS[k] || k)} ${v}`).join(", ") : "Ninguno");
}
