// El dorsal en 3D de verdad: cada cifra es un sólido con canto redondeado, iluminado como en un estudio, que gira en el espacio.
// De la letra se saca a qué distancia está cada punto del borde; con eso, la gráfica calcula el volumen rayo a rayo.
const Numero3D = (() => {
  const TAU = Math.PI * 2;
  /** Distancia de cada punto al borde de la letra, en puntos: dentro, negativa. (Felzenszwalb y Huttenlocher) */
  function distancias(datos, w, h) {
    const INF = 1e20, fuera = new Float64Array(w * h), dentro = new Float64Array(w * h); for (let i = 0; i < w * h; i++) { const a = datos[i * 4 + 3] / 255; fuera[i] = a >= 1 ? 0 : a <= 0 ? INF : Math.max(0, .5 - a) ** 2; dentro[i] = a <= 0 ? 0 : a >= 1 ? INF : Math.max(0, a - .5) ** 2; }
    const una = (g, ini, paso, n, f, v, z) => { let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF; for (let q = 0; q < n; q++) f[q] = g[ini + q * paso]; for (let q = 1; q < n; q++) { let s; do { const r = v[k]; s = (f[q] - f[r] + q * q - r * r) / (q - r) / 2; } while (s <= z[k] && --k > -1); k++; v[k] = q; z[k] = s; z[k + 1] = INF; } for (let q = 0, k2 = 0; q < n; q++) { while (z[k2 + 1] < q) k2++; const r = v[k2]; g[ini + q * paso] = f[r] + (q - r) ** 2; } };
    const m = Math.max(w, h), f = new Float64Array(m), v = new Uint16Array(m), z = new Float64Array(m + 1); for (const g of [fuera, dentro]) { for (let x = 0; x < w; x++) una(g, x, w, h, f, v, z); for (let y = 0; y < h; y++) una(g, y * w, 1, w, f, v, z); }
    const d = Float32Array.from(fuera, (x, i) => Math.sqrt(x) - Math.sqrt(dentro[i])), e = new Float32Array(d.length);
    // Un par de pasadas suaves: los puntos de la letra dejarían escalones en los cantos.
    for (let k = 0; k < 3; k++) { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x, a = x ? i - 1 : i, b = x < w - 1 ? i + 1 : i, c = y ? i - w : i, f_ = y < h - 1 ? i + w : i; e[i] = d[i] * .4 + (d[a] + d[b] + d[c] + d[f_]) * .15; } d.set(e); } return d;
  }
  const SOMBRA = `#version 300 es
precision highp float; precision highp sampler2D; uniform vec2 R, C, X; uniform float U, E, G, L, M, Q, Z; uniform int K; uniform sampler2D F, T; uniform vec4 D[4]; uniform mat3 V[4]; uniform vec3 P[4], A, B, S; out vec4 sale;
// D: por cifra, dónde empieza y acaba en el atlas (x0, x1) y su medio ancho y medio alto en el mundo.
float letra(vec2 p, int i) { vec4 d = D[i]; vec2 q = p / d.zw; vec2 fuera = max(abs(p) - d.zw * .985, 0.); vec2 uv = vec2(mix(d.x, d.y, clamp(q.x * .5 + .5, .004, .996)), clamp(.5 - q.y * .5, .004, .996)); return texture(F, uv).r * E + length(fuera); }
float una(vec3 p, int i) { p = V[i] * (p - P[i]); float d = letra(p.xy, i); vec2 w = vec2(d, abs(p.z) - G) + L; return min(max(w.x, w.y), 0.) + length(max(w, 0.)) - L; }
float mapa(vec3 p, out int cual) { float m = 1e9; cual = 0; for (int i = 0; i < K; i++) { float d = una(p, i); if (d < m) { m = d; cual = i; } } return m; }
// Un estudio inventado: tres ventanas de luz, un horizonte oscuro y los dos colores a los lados.
vec3 estudio(vec3 r) {
  vec3 c = mix(vec3(.012, .014, .020), vec3(.10, .115, .14), smoothstep(-.5, 1., r.y)); float arriba = smoothstep(.55, .80, r.y) * smoothstep(.75, .35, abs(r.x)); c += vec3(1.9) * arriba;
  float tira = smoothstep(.10, .03, abs(r.x + .62 - r.y * .22)) * smoothstep(-.55, -.1, r.y) * step(-.2, r.z), tira2 = smoothstep(.16, .05, abs(r.x - .70 + r.y * .3)) * smoothstep(-.8, .1, r.y) * step(-.4, r.z); c += (A * .5 + .75) * 2.1 * tira + (B * .7 + .45) * 1.7 * tira2;
  return c + A * .55 * smoothstep(.2, 1., -r.x) + B * .55 * smoothstep(.2, 1., r.x) + vec3(.35) * smoothstep(-.04, 0., r.y) * smoothstep(.10, 0., r.y);
}
void main() {
  vec2 p = (gl_FragCoord.xy - C) / R.y; vec3 o = vec3(0., 0., 3.4), d = normalize(vec3(p * 1.0, -1.72)); float t = 1.4; int i = 0; float cerca = 1e9; bool da = false;
  for (int n = 0; n < 96; n++) { float s = mapa(o + d * t, i); cerca = min(cerca, s); if (s < .0009 * Z) { da = true; break; } t += s * .82; if (t > 6.) break; }
  if (!da) { float s = 0.; { vec3 q = o + d * ((-.62 * Z - o.z) / d.z); int j; float m = mapa(q + vec3(-.05, .09, .5) * Z, j) / Z; s = .42 * smoothstep(.22, -.06, m); } sale = vec4(0., 0., 0., s); return; }
  vec3 q = o + d * t; vec2 e = vec2(.0042 * Z, 0.); int j; vec3 n = normalize(vec3(mapa(q + e.xyy, j) - mapa(q - e.xyy, j), mapa(q + e.yxy, j) - mapa(q - e.yxy, j), mapa(q + e.yyx, j) - mapa(q - e.yyx, j)));
  vec3 l = V[i] * (q - P[i]), nl = V[i] * n; float frente = smoothstep(.55, .92, abs(nl.z)); vec2 uv = vec2(l.x * sign(nl.z + 1e-4) + P[i].x, l.y); vec3 cara = texture(T, vec2(.5 + uv.x / X.x, .5 - uv.y / X.y)).rgb; cara = pow(cara, vec3(2.2)); vec3 lado = pow(S, vec3(2.2)) * .72 + .012;
  vec3 base = mix(lado, cara, frente), r = reflect(d, n); float fres = pow(1. - max(dot(n, -d), 0.), 5.), metal = M * mix(.55, 1., frente); vec3 luz = normalize(vec3(.35 * sin(U * 6.2832), .75, .8)); float dif = max(dot(n, luz), 0.);
  float oc = 1.; { float a = 0., k = 1.; for (int m = 1; m <= 4; m++) { float h = .035 * float(m); a += (h - mapa(q + n * h * Z, j) / Z) * k; k *= .7; } oc = clamp(1. - 3.2 * a, .25, 1.); }
  vec3 env = estudio(r), amb = estudio(n) * .5; vec3 c = base * (1. - metal) * (dif * 1.05 + amb * .8 + .10) * oc + env * mix(vec3(.040 + .26 * fres) * Q, base * 1.05 + fres * .4, metal) * mix(1., oc, .7) + base * metal * (.34 + .50 * dif) * oc;
  c += vec3(1.) * pow(max(dot(r, luz), 0.), 60.) * .55 * Q; c = 1. - exp(-c * 1.35); sale = vec4(pow(c, vec3(1. / 2.2)), 1.);
}`;
  const mat = (ax, ay, az) => { const [a, b] = [Math.cos(ax), Math.sin(ax)], [c, d] = [Math.cos(ay), Math.sin(ay)], [e, f] = [Math.cos(az), Math.sin(az)]; // de mundo a cifra: la traspuesta de Z·Y·X
    const m = [c * e, c * f, -d, b * d * e - a * f, b * d * f + a * e, b * c, a * d * e + b * f, a * d * f - b * e, a * c]; return [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]]; };
  const suave = x => x < 0 ? 0 : x > 1 ? 1 : x * x * x * (x * (x * 6 - 15) + 10), sen = (u, n = 1, f = 0) => Math.sin(TAU * (u * n + f));
  // Qué hace cada cifra i de n en el instante u. Todos acaban donde empiezan: giros completos o vaivenes.
  const MUEVE = {
    vuelta: u => ({ay: TAU * u - .78 * sen(u) - .12, ax: .10 + .05 * sen(u, 1, .25)}), peonza: u => ({ay: TAU * 2 * suave((u - .12) / .42) , ax: .12 + .10 * sen(u)}), voltereta: u => ({ax: TAU * suave((u - .10) / .34), ay: -.38 + TAU * suave((u - .56) / .34)}), orbita: u => ({ay: .72 * sen(u), ax: .30 * sen(u, 1, .25) + .06, z: .22 * sen(u, 2)}),
    cifras: (u, i, n) => ({ay: TAU * suave((u - .10 - i * .13) / .34) - .22 + .10 * sen(u), ax: .10, y: .10 * Math.sin(Math.PI * suave((u - .10 - i * .13) / .34))}), ola: (u, i, n) => ({ay: -.30 + .38 * sen(u, 1, -i * .16), ax: .08 + .26 * sen(u, 1, .25 - i * .16), y: .085 * sen(u, 2, -i * .2)}),
    caida: (v, i) => { const u = (v + .34) % 1; const f = Math.min(1, Math.max(0, (u - .04 - i * .07) / .22)), g = suave((u - .84) / .14), b = 1 - Math.abs(Math.cos(f * 7.85)) * (1 - f) ** 1.7; return {y: (1 - b) * 1.5 - g * 1.9, ax: (1 - f) * -.9 + g * .8, ay: -.32 + .12 * sen(u)}; }, acercar: u => ({z: .50 * sen(u, 1, -.25) - .16, ay: -.34 + .50 * sen(u), ax: .12}), reposo: () => ({ay: -.42, ax: .15})};
  const NOMBRES = {vuelta: "Vuelta completa", peonza: "Peonza", voltereta: "Voltereta", orbita: "Cámara en órbita", cifras: "Cifra a cifra", ola: "Ola", caida: "Cae y rebota", acercar: "Se acerca y se aleja"};
  let gl = null, listo = null;
  function preparar() {
    if (listo !== null) return listo; const c = document.createElement("canvas"); c.width = 800; c.height = 480; gl = c.getContext("webgl2", {alpha: true, premultipliedAlpha: false, antialias: false, preserveDrawingBuffer: true}); if (!gl) return listo = false; gl.lienzo = c;
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, "#version 300 es\nin vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }"], [gl.FRAGMENT_SHADER, SOMBRA]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) { console.log("3D:", gl.getShaderInfoLog(x)); return listo = false; } gl.attachShader(p, x); } gl.bindAttribLocation(p, 0, "a"); gl.linkProgram(p); gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.sitio = Object.fromEntries(["R", "C", "U", "E", "G", "L", "M", "K", "F", "T", "D", "V", "P", "A", "B", "S", "X", "Q", "Z"].map(n => [n, gl.getUniformLocation(p, n)])); gl.uniform1i(gl.sitio.F, 0); gl.uniform1i(gl.sitio.T, 1); return listo = true;
  }
  /** Lo ya medido, para no repetirlo en cada cuadro: el dorsal y el nombre se dibujan por turnos, y las muestras también pasan por aquí. */
  const hechos = new Map();
  function cargar(o, textura) {
    const k = JSON.stringify([o.dorsal, o.letra_dorsal, o.textura, o.color, o.color2, o.textura === "foto" ? o.sello : 0, o.separa, o.tex_tam]), ya = hechos.get(k); if (ya) { hechos.delete(k); hechos.set(k, ya); ya.tex.forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); }); return ya; }
    if (hechos.size >= 6) { const [v, x] = hechos.entries().next().value; x.tex.forEach(t => gl.deleteTexture(t)); hechos.delete(v); }
    // Hasta cuatro letras, cada una es un sólido y se mueve por su cuenta; más largo, todo el texto es una pieza.
    const junto = o.dorsal.length > 4, N = junto ? 176 : 320, HUECO = Math.round(N * .131), separa = (o.separa || 0) / 100, g = document.createElement("canvas").getContext("2d", {willReadFrequently: true}), px = 200; g.font = `${px}px letra_${o.letra_dorsal}`; const letras = junto ? [o.dorsal.toUpperCase()] : [...o.dorsal.toUpperCase()].filter(x => x !== " "); if (junto) g.letterSpacing = `${px * separa}px`; const m = letras.map(x => g.measureText(x)), todo = g.measureText(letras.join("")), alto = todo.actualBoundingBoxAscent + todo.actualBoundingBoxDescent || 1, esc = N / alto;
    const anchos = m.map(x => Math.ceil((x.actualBoundingBoxLeft + x.actualBoundingBoxRight) * esc) + HUECO * 2), W = anchos.reduce((a, x) => a + x, 0), H = N + HUECO * 2; g.canvas.width = W; g.canvas.height = H; g.font = `${px * esc}px letra_${o.letra_dorsal}`; if (junto) g.letterSpacing = `${px * esc * separa}px`; g.fillStyle = "#fff"; let x0 = 0, pluma = 0; const mundo = 1 / N, cifras = [];
    letras.forEach((x, i) => { g.fillText(x, x0 + HUECO + m[i].actualBoundingBoxLeft * esc, HUECO + todo.actualBoundingBoxAscent * esc); const centro = pluma + ((m[i].actualBoundingBoxRight - m[i].actualBoundingBoxLeft) / 2) * esc * mundo; cifras.push({a: x0 / W, b: (x0 + anchos[i]) / W, w: anchos[i] / 2 * mundo, h: H / 2 * mundo, x: centro}); x0 += anchos[i]; pluma += (m[i].width * esc + 5) * mundo + separa; });
    const izq = Math.min(...cifras.map(c => c.x - c.w)) + HUECO * mundo, der = Math.max(...cifras.map(c => c.x + c.w)) - HUECO * mundo, medio = (izq + der) / 2; cifras.forEach(c => { c.x -= medio; }); cifras.ancho = der - izq; cifras.E = mundo; cifras.zoom = Math.min(1, 2.4 / cifras.ancho); cifras.tela = Math.max(2.9, cifras.ancho * 1.02); cifras.tex = [gl.createTexture(), gl.createTexture()];
    // Cada cifra por su lado en el atlas: se mide aparte para que la vecina no le quite borde.
    const F = new Float32Array(W * H); x0 = 0; anchos.forEach(a => { const d = distancias(g.getImageData(x0, 0, a, H).data, a, H); for (let y = 0; y < H; y++) F.set(d.subarray(y * a, y * a + a), y * W + x0); x0 += a; });
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, cifras.tex[0]); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, W, H, 0, gl.RED, gl.FLOAT, F); [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(f => gl.texParameteri(gl.TEXTURE_2D, f, gl.LINEAR)); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(f => gl.texParameteri(gl.TEXTURE_2D, f, gl.CLAMP_TO_EDGE));
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, cifras.tex[1]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, textura(o, cifras.tela / 1.25)); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    hechos.set(k, cifras); return cifras;
  }
  const METAL = {cromo: 1, oro: .95, cepillado: .85, irisado: .6, carbono: .25, uno: .25, dos: .25, fundido: .25, cobre: .95, titanio: .85, diamante: .45, negro: .10, circuito: .2};
  /** Lo que se elige a mano: cuánto tiene de metal y cuánto brilla. */
  const MATERIAL = {mate: [0, .05], satinado: [.35, .7], metal: [.88, 1], espejo: [1, 1.5]};
  /** Dibuja el dorsal en g, centrado en x, y, con u de 0 a 1. Devuelve falso si esta gráfica no puede. */
  function dibujar(g, o, x, y, ancho, alto, u, textura) {
    if (!preparar()) return false; const cifras = cargar(o, textura), z = cifras.zoom, k = Math.min(1, ancho / alto / cifras.ancho), s = gl.sitio, W = 800, H = 480, mueve = MUEVE[o.movimiento] && o.animado !== false ? MUEVE[o.movimiento] : MUEVE.reposo, todas = ["cifras", "ola", "caida"].includes(o.movimiento), V = [], P = []; // en el mundo, una cifra mide 1 de alto; un texto largo se encoge para que al girar no se eche encima
    cifras.forEach((c, i) => { const m = {ax: 0, ay: 0, az: 0, x: 0, y: 0, z: 0, ...mueve(u, i, cifras.length)}, v = mat(m.ax, m.ay, m.az); V.push(...v); const X = c.x, giro = todas ? [X, 0, 0] : [v[0] * X, v[3] * X, v[6] * X]; P.push((giro[0] + m.x) * z, (giro[1] + m.y) * z, (giro[2] + m.z) * z); });
    const uno = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255), escala = alto * 3.4 / 1.72 / H; // para que mida «alto» puntos a la distancia de la cámara
    gl.viewport(0, 0, W, H); gl.uniform2f(s.R, W, H * escala * k / z); gl.uniform2f(s.C, x, H - y); gl.uniform1f(s.U, u); gl.uniform1f(s.E, cifras.E * z); const G = .15 * (o.grosor ?? 100) / 100, [metal, brillo] = MATERIAL[o.material] || [METAL[o.textura] ?? .08, 1]; gl.uniform1f(s.G, G * z); gl.uniform1f(s.L, Math.min(.026 * (o.canto ?? 100) / 100, G * .9) * z); gl.uniform1f(s.M, metal); gl.uniform1f(s.Q, brillo); gl.uniform1f(s.Z, z); gl.uniform2f(s.X, cifras.tela * z, 1.25 * z); gl.uniform1i(s.K, Math.min(4, cifras.length)); gl.uniform4fv(s.D, new Float32Array(16).map((_, i) => { const c = cifras[i >> 2]; return c ? [c.a, c.b, c.w * z, c.h * z][i & 3] : 0; })); gl.uniformMatrix3fv(s.V, false, new Float32Array(36).map((_, i) => V[i] || 0)); gl.uniform3fv(s.P, new Float32Array(12).map((_, i) => P[i] || 0)); const a = uno(o.color), b = uno(o.color2); gl.uniform3fv(s.A, a); gl.uniform3fv(s.B, b); gl.uniform3fv(s.S, o.color_lado ? uno(o.color_lado) : (a[0] + a[1] + a[2]) * .33 > .8 ? b : a);
    gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); const cerca = Math.ceil(alto * k * 1.5 + 60); gl.enable(gl.SCISSOR_TEST); gl.scissor(0, Math.max(0, Math.round(H - y - cerca)), W, cerca * 2); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.SCISSOR_TEST); g.drawImage(gl.lienzo, 0, 0); return true;
  }
  return {dibujar, NOMBRES};
})();
