// Un coche en 3D para saber qué se está pintando. La forma es nuestra: un GT y un prototipo de los de Le Mans. No es el modelo del juego, que no se puede leer.
const Muneco = (() => {
  const PANELES = ["", "parachoques_del", "capo", "aleta_del", "aleta_del", "puerta", "puerta", "aleta_tras", "aleta_tras", "techo", "motor", "parachoques_tras", "faldon", "faldon", "splitter", "aleron", "aleron_lado", "retrovisor", "banda_parabrisas", "aleta_tiburon", "costado", "costado", "maletero", "soporte_aleron", "morro", "retrovisor", "aleron_lado"], CUANTOS = 27;
  const LADO = {3: "d", 4: "i", 5: "d", 6: "i", 7: "d", 8: "i", 12: "d", 13: "i", 20: "d", 21: "i", 16: "d", 26: "i", 17: "d", 25: "i"};
  // De qué pieza de la plantilla sale cada parte. Si ese coche no la trae suelta, de la que la lleva dentro, y qué trozo.
  const SALE_DE = {capo: [["capo"], ["superior", 0, .36], ["morro"]], morro: [["morro"], ["cabina", 0, .45], ["capo"]], aleta_del: [["aleta_del"], ["parachoques_del"], ["costado", 0, .3], ["capo"], ["morro"]], puerta: [["puerta"], ["lateral", 0, .5], ["techo"], ["cabina"], ["costado"]], aleta_tras: [["aleta_tras"], ["lateral", .5, 1], ["motor"], ["costado"]],
    techo: [["techo"], ["superior", .45, .66], ["cabina"]], motor: [["motor"], ["maletero"], ["superior", .7, 1], ["techo"]], maletero: [["maletero"], ["motor"], ["superior", .8, 1]], parachoques_del: [["parachoques_del"], ["morro", 0, .2], ["capo", 0, .2]], parachoques_tras: [["parachoques_tras"], ["maletero"], ["motor"], ["aleta_tras"]],
    faldon: [["faldon"], ["lateral"], ["puerta"], ["costado"]], costado: [["costado"], ["lateral"], ["puerta"], ["aleta_tras"]], splitter: [["splitter"], ["parachoques_del"], ["morro"]], aleron: [["aleron"]], aleron_lado: [["aleron_lado"], ["aleron"]], aleta_tiburon: [["aleta_tiburon"], ["motor"]], retrovisor: [["retrovisor"], ["puerta"], ["lateral"]], banda_parabrisas: [["banda_parabrisas"], ["techo"]], soporte_aleron: [["soporte_aleron"], ["aleron"]]};
  const FORMAS = {
    gt: {largo: 4.7, ejes: [.185, .785], rueda: .345, vano: .4, ancho: 1, w: [0, .74, .03, .88, .1, .97, .19, 1, .34, .955, .55, .95, .7, .98, .8, 1, .93, .97, 1, .88], zs: [0, .16, .1, .13, .5, .12, .9, .16, 1, .3], zh: [0, .44, .05, .56, .12, .7, .2, .79, .32, .8, .5, .83, .66, .9, .8, .95, .92, .93, 1, .82], zd: [0, .42, .06, .55, .16, .68, .3, .8, .4, .88, .6, .92, .8, .95, .93, .96, 1, .84], c: [0, 0, .33, 0, .43, .72, .5, 1, .62, 1, .74, .62, .86, .12, .92, 0, 1, 0], alto: 1.24, cb: .76, ct: .54},
    prototipo: {largo: 5, ejes: [.175, .8], rueda: .35, vano: .4, ancho: 1, w: [0, .82, .03, .94, .1, 1, .3, .99, .45, .95, .6, .96, .75, 1, .95, 1, 1, .95], zs: [0, .1, .1, .09, .9, .12, 1, .24], zh: [0, .3, .05, .5, .12, .74, .19, .8, .28, .74, .38, .62, .5, .6, .62, .68, .74, .82, .82, .85, .93, .78, 1, .66], zd: [0, .24, .08, .36, .2, .5, .32, .58, .45, .56, .6, .6, .75, .68, .9, .68, 1, .6], c: [0, 0, .28, 0, .36, .5, .44, .95, .5, 1, .58, .96, .75, .6, .92, .2, 1, .05], alto: 1.06, cb: .47, ct: .3}};
  const clave = (k, x) => { let i = 0; while (i < k.length - 4 && x > k[i + 2]) i += 2; const t = Math.max(0, Math.min(1, (x - k[i]) / (k[i + 2] - k[i]))), s = t * t * (3 - 2 * t); return k[i + 1] + (k[i + 3] - k[i + 1]) * s; };
  const VS = [0, .12, .26, .4, .5, .58, .85, 1];
  function seccion(F, x) { // media sección, del bajo al centro del techo
    const w = clave(F.w, x), zs = clave(F.zs, x), zh = clave(F.zh, x), zd = clave(F.zd, x), c = clave(F.c, x), cb = w * .5 + (F.cb - w * .5) * Math.min(1, c * 1.6), ct = w * .26 + (F.ct - w * .26) * c, zt = zd + .015 + c * (F.alto - zd - .015), zb = zd + .012;
    return [[w * .93, zs], [w, zs + (zh - zs) * .34], [w * .995, zs + (zh - zs) * .74], [w * .92, zh], [Math.max(cb + .03, w * .72), zd + (zh - zd) * (.3 + .6 * Math.max(...F.ejes.map(a => Math.exp(-(((x - a) / .085) ** 2)))))], [cb, zb], [ct, zt - .03 * c], [0, zt]];
  }
  const enCurva = (P, v) => { let i = 0; while (i < VS.length - 2 && v > VS[i + 1]) i++; const t = (v - VS[i]) / (VS[i + 1] - VS[i]), n = P.length, b = P[i], c = P[i + 1], a = P[Math.max(0, i - 1)], d = i + 2 < n ? P[i + 2] : [-P[n - 2][0], P[n - 2][1]], t2 = t * t, t3 = t2 * t; return [0, 1].map(j => { const u = .38 * (c[j] - a[j]), w = .38 * (d[j] - b[j]); return (2 * t3 - 3 * t2 + 1) * b[j] + (t3 - 2 * t2 + t) * u + (3 * t2 - 2 * t3) * c[j] + (t3 - t2) * w; }); };

  function malla(cual) {
    const F = FORMAS[cual], V = [], poner = (p, n, x, v, id, s, t) => V.push(...p, ...n, x, v, id, s, t), H = 150, K = 64, punto = (i, k, lado) => { const x = i / H, v = k / K, [y, z] = enCurva(seccion(F, x), v); return [(x - .5) * F.largo, z, lado * y]; };
    const normal = (a, b, c) => { const u = b.map((q, i) => q - a[i]), w = c.map((q, i) => q - a[i]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1; return n.map(q => q / l); };
    for (const lado of [1, -1]) {
      const P = Array.from({length: H + 1}, (_, i) => Array.from({length: K + 1}, (_, k) => punto(i, k, lado))), N = P.map((f, i) => f.map((p, k) => { const a = P[Math.min(H, i + 1)][k], b = P[Math.max(0, i - 1)][k], c = k < K ? f[k + 1] : [p[0], P[i][K - 1][1], -P[i][K - 1][2]], d = f[Math.max(0, k - 1)]; const u = a.map((q, j) => q - b[j]), w = c.map((q, j) => q - d[j]); let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; const l = Math.hypot(...n) || 1; n = n.map(q => q / l * lado); return n; }));
      const q = (i, k) => poner(P[i][k], N[i][k], i / H, lado * (k / K + .001), 0, 0, 0);
      for (let i = 0; i < H; i++) for (let k = 0; k < K; k++) { const c = lado < 0 ? [[i, k], [i, k + 1], [i + 1, k], [i + 1, k], [i, k + 1], [i + 1, k + 1]] : [[i, k], [i + 1, k], [i, k + 1], [i + 1, k], [i + 1, k + 1], [i, k + 1]]; c.forEach(e => q(...e)); }
      // Las puntas, cerradas.
      for (const i of [0, H]) for (let k = 0; k < K; k++) { const a = P[i][k], b = P[i][k + 1], c = [a[0], a[1], 0], e = [b[0], b[1], 0], n = [i ? 1 : -1, 0, 0], T = [[a, k], [b, k + 1], [c, k], [c, k], [b, k + 1], [e, k + 1]]; ((i === 0) === (lado > 0) ? T : [T[0], T[2], T[1], T[3], T[5], T[4]]).forEach(([p]) => poner(p, n, i / H, lado * .5, i ? 11 : cual === "gt" ? 1 : 24, i ? 1 : 0, .5 + p[2] / 2)); }
    }
    const cara = (a, b, c, d, id, uv = [[0, 0], [1, 0], [1, 1], [0, 1]]) => { const n = Math.hypot(...normal(a, b, c)) ? normal(a, b, c) : normal(a, c, d); [[a, 0], [b, 1], [c, 2], [a, 0], [c, 2], [d, 3]].forEach(([p, k]) => poner(p, n, -1, 0, id, ...uv[k])); };
    const caja = (x0, x1, y0, y1, z0, z1, id, giro = 0) => { const p = (x, y, z) => { const mx = (x0 + x1) / 2, my = (y0 + y1) / 2, dx = x - mx, dy = y - my; return [mx + dx * Math.cos(giro) - dy * Math.sin(giro), my + dx * Math.sin(giro) + dy * Math.cos(giro), z]; }, A = p(x0, y1, z0), B = p(x1, y1, z0), C = p(x1, y1, z1), D = p(x0, y1, z1), a = p(x0, y0, z0), b = p(x1, y0, z0), c = p(x1, y0, z1), d = p(x0, y0, z1), U = [[0, 0], [1, 0], [1, 1], [0, 1]]; cara(A, D, C, B, id, [U[0], U[3], U[2], U[1]]); cara(a, b, c, d, id, U); cara(d, c, C, D, id, U); cara(b, a, A, B, id, [U[1], U[0], U[3], U[2]]); cara(a, d, D, A, id, U); cara(c, b, B, C, id, U); };
    const X = x => (x - .5) * F.largo, gt = cual === "gt", zAla = gt ? 1.2 : .98;
    caja(X(-.012), X(.1), .075, .1, -.95, .95, 14); caja(X(gt ? .955 : .945), X(gt ? 1.03 : 1.012), zAla, zAla + .028, -.93, .93, 15, .1); if (!gt) caja(X(.995), X(1.02), zAla + .04, zAla + .06, -.93, .93, 15, .35);
    for (const l of [1, -1]) { caja(X(gt ? .94 : .93), X(1.035), zAla - .1, zAla + .09, l * .945 - .008, l * .945 + .008, l > 0 ? 26 : 16); if (gt) caja(X(.955), X(.985), .92, zAla, l * .42 - .01, l * .42 + .01, 23, .12); caja(X(gt ? .425 : .3), X(gt ? .455 : .33), gt ? .93 : .8, gt ? 1.04 : .9, l * (gt ? 1.0 : .86) - .09, l * (gt ? 1.0 : .86) + .09, l > 0 ? 25 : 17); caja(X(gt ? .438 : .312), X(gt ? .446 : .32), gt ? .84 : .62, gt ? .95 : .82, l * (gt ? .9 : .84) - .02, l * (gt ? .9 : .84) + .02, 30); }
    if (!gt) { const pasos = 26, z = x => enCurva(seccion(F, x), 1)[1] - .02; for (let i = 0; i < pasos; i++) { const a = .6 + .375 * i / pasos, b = .6 + .375 * (i + 1) / pasos, alto = x => Math.min(1.05, z(x) + .02 + (x - .6) * 1.7), U = x => (x - .6) / .375, V_ = y => (y - .6) / .45; for (const l of [1, -1]) { const g = l * .012, A = [X(a), z(a), g], B = [X(b), z(b), g], C = [X(b), alto(b), g], D = [X(a), alto(a), g], uv = [[U(a), V_(z(a))], [U(b), V_(z(b))], [U(b), V_(alto(b))], [U(a), V_(alto(a))]]; l > 0 ? cara(A, B, C, D, 19, uv) : cara(A, D, C, B, 19, [uv[0], uv[3], uv[2], uv[1]]); } } }
    // Las ruedas: 31 la goma, 32 la llanta.
    for (const e of F.ejes) for (const l of [1, -1]) { const G = 40, r = F.rueda, cx = X(e), o = l * .955, d = l * .72, c = (a, q, z) => [cx + Math.cos(a) * q, r + Math.sin(a) * q, z]; for (let i = 0; i < G; i++) { const a = i / G * 2 * Math.PI, b = (i + 1) / G * 2 * Math.PI, f = (A, B, C, D, id, uv) => l > 0 ? cara(A, B, C, D, id, uv) : cara(A, D, C, B, id, uv && [uv[0], uv[3], uv[2], uv[1]]); f(c(a, r, o), c(a, r, d), c(b, r, d), c(b, r, o), 31); f(c(a, r * .7, o), c(a, r, o), c(b, r, o), c(b, r * .7, o), 31); f(c(a, 0, o - l * .02), c(a, r * .71, o - l * .02), c(b, r * .71, o - l * .02), c(b, 0, o - l * .02), 32, [[i / G * 5, 0], [i / G * 5, 1], [(i + 1) / G * 5, 1], [(i + 1) / G * 5, 0]]); } }
    return new Float32Array(V);
  }

  const VERT = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 xv; layout(location=3) in vec3 f; uniform mat4 M; out vec3 P,N; out vec2 X; flat out float I; out vec2 S; void main(){P=p;N=n;X=xv;I=f.x;S=f.yz;gl_Position=M*vec4(p,1.);}`;
  const FRAG = `#version 300 es
precision highp float; in vec3 P,N; in vec2 X; flat in float I; in vec2 S; out vec4 o; uniform sampler2D T,H; uniform vec2 suya[${CUANTOS}]; uniform vec3 tinta[${CUANTOS}]; uniform bool gt,ids; uniform vec3 ojo; uniform vec4 rango[${CUANTOS}]; uniform vec4 origen[${CUANTOS}]; uniform vec2 alto[${CUANTOS}]; uniform vec3 base; uniform float marca[${CUANTOS}]; uniform float late; uniform vec4 ejes;
int panel(vec2 q){ float x=q.x,v=abs(q.y); int l=q.y>0.?1:0;   // con el morro hacia -x, la derecha cae en z negativa

 if(gt){
  if(v>.60&&x>.345&&x<.468&&v>.60+(x-.40)*-.2) return 28;
  if(v>.80&&x>=.468&&x<.492) return 18;
  if(v>.62&&v<.835&&x>.425+(v-.62)*.22&&x<.665-(v-.62)*.25&&!(x>.552&&x<.562)) return 28;
  if(v>.66&&x>.675&&x<.745) return 28;
  if(x<.05) return 1; if(x>.945) return 11;
  if(v<.09&&x>.29&&x<.68) return 12+l;
  if(v<.43){ if(x<.335) return 3+l; if(x<.6) return 5+l; return 7+l; }
  if(x<.345) return 2; if(v>.835&&x<.68) return 9; if(x<.6&&v<.84) return 5+l; if(x<.68) return v<.6?7+l:9; if(v<.5) return 7+l; return x<.86?10:22; }
 if(v>.62&&x>.335&&x<.452) return 28;
 if(v>.63&&v<.82&&x>.462+(v-.63)*.12&&x<.55-(v-.63)*.1) return 28;
 if(x>.955) return 11; if(v<.46){ if(x<.29) return 3+l; if(x<.64) return 20+l; return 7+l; }
 if(x<.335) return 24; if(v>.54&&v<.84&&x<.585) return 5+l; if(v>=.84&&x<.6) return 9; if(v<=.54&&x<.6) return 20+l; return v<.52?7+l:10; }
vec3 cielo(vec3 d){ float h=d.y; vec3 c=mix(vec3(.05,.06,.08),vec3(.62,.70,.80),smoothstep(-.15,.75,h)); c+=vec3(1.5)*smoothstep(.955,.985,dot(d,normalize(vec3(-.35,.85,.45))))+vec3(.9)*smoothstep(.90,.97,dot(d,normalize(vec3(.6,.65,-.5)))); return c; }
void main(){ vec3 n=normalize(N),v=normalize(ojo-P); int k=int(I+.5); bool casco=k==0; float raya=0.;
 if(X.x>=0.&&casco){ vec2 a=P.xy-vec2(ejes.x,ejes.z),b=P.xy-vec2(ejes.y,ejes.z); float r=min(length(a),length(b)); if(r<ejes.w&&abs(X.y)<.42&&P.y<ejes.z+ejes.w*.99) discard; k=panel(X); vec2 dx=dFdx(X),dy=dFdy(X); if(panel(X+dx)!=k||panel(X+dy)!=k||panel(X-dx)!=k||panel(X-dy)!=k) raya=1.; raya=max(raya,1.-smoothstep(0.,.02,r-ejes.w)*1.)*step(.0,1.); if(!(r-ejes.w<.02&&abs(X.y)<.42&&P.y<ejes.z+ejes.w)) raya=min(raya,(panel(X+dx)!=k||panel(X+dy)!=k||panel(X-dx)!=k||panel(X-dy)!=k)?1.:0.); }
 if(X.x>=0.){ float az=abs(P.z); bool del=X.x<.5;   // parrilla, faros y pilotos: para saber de un vistazo cuál es el morro
  if(!casco&&del&&az<.52&&P.y>.17&&P.y<.33) k=30;
  if(del&&X.x<.075&&X.x>.012&&az>.5+(X.x-.012)*2.&&az<.86&&P.y>(gt?.40:.30)+(X.x-.012)*1.5&&P.y<(gt?.52:.42)+(X.x-.012)*2.2) k=33;
  if(!casco&&!del&&az>.38&&az<.84&&P.y>(gt?.63:.49)&&P.y<(gt?.77:.63)) k=az>.42&&az<.8&&P.y>(gt?.66:.52)&&P.y<(gt?.74:.60)?34:30;
  if(!casco&&!del&&az<.62&&P.y<.36) k=30; }
 if(!gl_FrontFacing&&X.x>=0.){ o=ids?vec4(0.,0.,0.,1.):vec4(.018,.02,.024,1.); return; }
 if(ids){ o=vec4(float(k>${CUANTOS - 1}?0:k)/255.,0.,0.,1.); return; }
 vec3 c; float brillo=.5,fino=60.;
 if(k==28){ c=vec3(.015,.018,.022); brillo=1.3; fino=160.; }
 else if(k==31){ c=vec3(.03); brillo=.08; }
 else if(k==32){ float r=S.y; float radio=abs(fract(S.x)-.5)*r; c=mix(vec3(.03),vec3(.30,.32,.35),max(smoothstep(.10,.07,radio)*step(.12,r),smoothstep(.86,.9,r))); c=mix(c,vec3(.5),step(r,.13)); brillo=.35; }
 else if(k==33){ c=vec3(.55,.60,.66); brillo=1.2; }
 else if(k==34){ c=vec3(.62,.015,.02); brillo=.8; }
 else if(k==30){ c=vec3(.03); }
 else { vec2 q; vec4 R=rango[k]; if(casco){ bool lado=(k>=3&&k<=8)||k==12||k==13||k==20||k==21; q=vec2((X.x-R.x)/(R.y-R.x), lado?(P.y-R.z)/(R.w-R.z):.5+P.z/(2.*R.w)); } else q=S; q=clamp(q,.012,.988); vec4 O=origen[k]; vec2 u=vec2(O.x+q.x*O.z+q.y*alto[k].x, O.y+q.y*O.w+q.x*alto[k].y); c=O.x<-.5?base:pow(tinta[k],vec3(2.2)); if(O.x>=-.5){ bool toda=true; for(int j=0;j<5;j++){ vec2 e=j<4?vec2(j%2==0?-1.:1.,j<2?-1.:1.)*.0016:vec2(0.); if(floor(texture(H,u+e).rg*255.+.5)!=suya[k]) toda=false; } if(toda) c=pow(textureLod(T,u,1.).rgb,vec3(2.2)); } }   // donde esa pieza no llega, su color liso: en la hoja ahí hay otra

 vec3 r=reflect(-v,n); float fr=pow(1.-max(0.,dot(n,v)),5.); vec3 luz=vec3(.30)+.55*max(0.,dot(n,normalize(vec3(-.35,.85,.45))))+.28*max(0.,dot(n,normalize(vec3(.6,.4,-.6))))+vec3(.10,.12,.15)*n.y; vec3 col=c*luz*1.35+cielo(r)*(.045+.55*fr)*brillo; col*=mix(1.,.55,smoothstep(.35,.05,P.y)*step(float(k),30.)); col=mix(col,vec3(.006),raya*.85);
 if(k>0&&k<${CUANTOS}&&marca[k]>0.) col=mix(col,vec3(1.,.55,.02),marca[k]*(.28+.22*late))+vec3(.12,.07,0.)*marca[k]*late;
 o=vec4(pow(col/(1.+col*.18),vec3(1./2.2)),1.); }`;
  const SUELO_V = `#version 300 es
layout(location=0) in vec3 p; uniform mat4 M; out vec2 q; void main(){q=p.xz;gl_Position=M*vec4(p,1.);}`, SUELO_F = `#version 300 es
precision highp float; in vec2 q; out vec4 o; void main(){ float d=length(max(abs(q)-vec2(1.9,.62),0.)); o=vec4(0.,0.,0.,.62*exp(-d*d*7.)); }`;

  function montar(lienzo, al) {
    const gl = lienzo.getContext("webgl2", {antialias: true, alpha: true, premultipliedAlpha: false}); if (!gl) return null;
    const prog = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); return p; };
    const hoja = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, hoja); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
    const P = prog(VERT, FRAG), Q = prog(SUELO_V, SUELO_F), U = n => gl.getUniformLocation(P, n), vaos = {}, tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 128, 255]));
    const suelo = gl.createVertexArray(); gl.bindVertexArray(suelo); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-4, 0, -3, 4, 0, -3, 4, 0, 3, -4, 0, -3, 4, 0, 3, -4, 0, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const forma = c => { if (vaos[c]) return vaos[c]; const d = malla(c), v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); [[0, 3, 0], [1, 3, 12], [2, 2, 24], [3, 3, 32]].forEach(([i, n, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 44, o); }); return vaos[c] = [v, d.length / 11]; };
    const e = {cuerpo: "gt", giro: -.75, alza: .33, hacia: null, mapas: [], tintas: [], marcas: new Float32Array(CUANTOS), base: [.5, .5, .5], pend: false, t0: 0, idle: 0}; const ides = gl.createFramebuffer(), rb = gl.createRenderbuffer(), zb = gl.createRenderbuffer(); let tam = "";
    function matriz(w, h) { const d = (6.4 + 2.6 * Math.sin(e.alza) ** 2) * Math.max(1, 1.62 / (w / h)), o = [Math.sin(e.giro) * Math.cos(e.alza) * d, Math.sin(e.alza) * d + .45, Math.cos(e.giro) * Math.cos(e.alza) * d], c = [0, .45, 0], z = o.map((q, i) => q - c[i]), l = Math.hypot(...z), Z = z.map(q => q / l), X = [Z[2], 0, -Z[0]], lx = Math.hypot(...X), x = X.map(q => q / lx), y = [Z[1] * x[2] - Z[2] * x[1], Z[2] * x[0] - Z[0] * x[2], Z[0] * x[1] - Z[1] * x[0]], f = 1 / Math.tan(.235), a = w / h, n = 1, F = 30, q = (F + n) / (n - F), t = v => -(v[0] * o[0] + v[1] * o[1] + v[2] * o[2]);
      const V = [x[0], y[0], Z[0], 0, x[1], y[1], Z[1], 0, x[2], y[2], Z[2], 0, t(x), t(y), t(Z), 1], R = [f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, q, -1, 0, 0, 2 * F * n / (n - F), 0], M = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) M.push([0, 1, 2, 3].reduce((s, k) => s + R[k * 4 + r] * V[c * 4 + k], 0)); return [M, o]; }
    function pasada(w, h, ids) {
      const [M, ojo] = matriz(w, h), F = FORMAS[e.cuerpo], [v, n] = forma(e.cuerpo); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (!ids) { gl.useProgram(Q); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.uniformMatrix4fv(gl.getUniformLocation(Q, "M"), false, M); gl.bindVertexArray(suelo); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.disable(gl.BLEND); }
      gl.enable(gl.DEPTH_TEST); gl.useProgram(P); gl.uniformMatrix4fv(U("M"), false, M); gl.uniform3fv(U("ojo"), ojo); gl.uniform1i(U("gt"), e.cuerpo === "gt" ? 1 : 0); gl.uniform1i(U("ids"), ids ? 1 : 0); gl.uniform4f(U("ejes"), (F.ejes[0] - .5) * F.largo, (F.ejes[1] - .5) * F.largo, F.rueda, F.vano); gl.uniform3fv(U("base"), e.base);
      if (!ids) { const r = [], o = [], a = []; for (let k = 0; k < CUANTOS; k++) { const m = e.mapas[k]; r.push(...(m?.rango || [0, 1, 0, 1])); o.push(...(m?.origen || [-1, 0, 0, 0])); a.push(...(m?.alto || [0, 0])); } gl.uniform4fv(U("rango"), r); gl.uniform4fv(U("origen"), o); gl.uniform2fv(U("alto"), a); gl.uniform1fv(U("marca"), e.marcas); gl.uniform1f(U("late"), .5 + .5 * Math.sin(performance.now() / 260)); gl.uniform2fv(U("suya"), PANELES.flatMap((_, k) => { const n = e.mapas[k]?.n || 0; return [n & 255, n >> 8]; })); gl.uniform3fv(U("tinta"), PANELES.flatMap((_, k) => e.tintas[k] || e.base)); gl.uniform1i(U("T"), 0); gl.uniform1i(U("H"), 1); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, hoja); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); }
      gl.bindVertexArray(v); gl.drawArrays(gl.TRIANGLES, 0, n);
    }
    function dibujar() {
      e.pend = false; const r = lienzo.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1), w = Math.round(r.width * k), h = Math.round(r.height * k); if (!w || !h) return; if (lienzo.width !== w || lienzo.height !== h) { lienzo.width = w; lienzo.height = h; }
      if (e.hacia) { const paso = (a, b) => a + (b - a) * .16; let d = e.hacia[0] - e.giro; d = Math.atan2(Math.sin(d), Math.cos(d)); e.giro += d * .16; e.alza = paso(e.alza, e.hacia[1]); if (Math.abs(d) < .01 && Math.abs(e.alza - e.hacia[1]) < .01) e.hacia = null; }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); pasada(w, h, false); if (e.hacia || e.marcas.some(x => x)) pedir();
    }
    const pedir = () => { if (!e.pend) { e.pend = true; requestAnimationFrame(dibujar); } };
    function debajo(ev) { const r = lienzo.getBoundingClientRect(), w = Math.round(r.width), h = Math.round(r.height); if (!w || !h) return 0; if (tam !== w + "x" + h) { tam = w + "x" + h; gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, w, h); gl.bindRenderbuffer(gl.RENDERBUFFER, zb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, ides); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, rb); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, zb); }
      gl.bindFramebuffer(gl.FRAMEBUFFER, ides); pasada(w, h, true); const b = new Uint8Array(4); gl.readPixels(Math.round(ev.clientX - r.left), h - 1 - Math.round(ev.clientY - r.top), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return b[0]; }
    let coge = null; lienzo.addEventListener("pointerdown", ev => { lienzo.setPointerCapture(ev.pointerId); coge = [ev.clientX, ev.clientY, e.giro, e.alza, false]; e.hacia = null; });
    lienzo.addEventListener("pointermove", ev => { if (coge) { const dx = ev.clientX - coge[0], dy = ev.clientY - coge[1]; coge[4] ||= Math.hypot(dx, dy) > 4; if (coge[4]) { e.giro = coge[2] - dx * .008; e.alza = Math.max(-.02, Math.min(1.45, coge[3] + dy * .006)); pedir(); } } else al.encima?.(debajo(ev), ev); });
    lienzo.addEventListener("pointerup", ev => { if (coge && !coge[4]) al.tocar?.(debajo(ev)); coge = null; }); lienzo.addEventListener("pointercancel", () => { coge = null; }); lienzo.addEventListener("pointerleave", () => al.encima?.(0)); addEventListener("resize", pedir);
    return {pedir, estado: e, despiece(m, N) { const b = new Uint8Array(N * N * 4); for (let i = 0; i < m.length; i++) { b[i * 4] = m[i] & 255; b[i * 4 + 1] = m[i] >> 8; } gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, hoja); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(q => gl.texParameteri(gl.TEXTURE_2D, q, gl.NEAREST)); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(q => gl.texParameteri(gl.TEXTURE_2D, q, gl.CLAMP_TO_EDGE)); gl.activeTexture(gl.TEXTURE0); },
      /** c: el dibujo. tinta(n): el color liso de esa pieza, en #rrggbb. */
      pintura(c, tinta) { const rgb = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16) / 255); e.tintas = e.mapas.map(m => m?.n ? rgb(tinta(m.n)) : null); e.base = rgb(tinta(0)).map(v => v ** 2.2); gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); pedir(); },
      marcar(k) { e.marcas.fill(0); k.forEach(([n, f]) => { e.marcas[n] = f; }); pedir(); }, mirar(n) { const v = VISTA[PANELES[n]]; if (v) { e.hacia = [LADO[n] === "d" ? Math.PI - v[0] : v[0], v[1]]; pedir(); } }};
  }
  // Desde dónde se ve mejor cada parte: vuelta alrededor y altura. Está dicho para el lado izquierdo; el derecho sale en espejo.
  const VISTA = {parachoques_del: [-1.35, .16], splitter: [-1.3, .2], capo: [-.95, .75], morro: [-.95, .75], aleta_del: [-.45, .25], puerta: [0, .16], costado: [.1, .16], faldon: [0, .08], aleta_tras: [.45, .25], techo: [-.6, 1.05], banda_parabrisas: [-1.2, .45], motor: [.85, .85], maletero: [1.1, .7], parachoques_tras: [1.4, .16], aleron: [1.0, .6], aleron_lado: [.7, .25], soporte_aleron: [1.1, .4], aleta_tiburon: [.25, .3], retrovisor: [-.5, .3]};
  const RANGOS = {gt: {1: [0, .05, 0, .95], 2: [.05, .345, 0, .8], 3: [.05, .335, .13, .82], 5: [.335, .6, .12, .95], 7: [.6, .945, .13, 1], 9: [.468, .68, 0, .6], 10: [.68, .86, 0, .75], 22: [.86, .945, 0, .85], 11: [.945, 1, 0, .95], 12: [.29, .68, .1, .22], 18: [.468, .492, 0, .55]}, prototipo: {24: [0, .335, 0, .75], 3: [0, .29, .1, .82], 5: [.4, .585, .55, 1.02], 20: [.29, .64, .1, .7], 7: [.64, .955, .12, .87], 9: [.45, .6, 0, .35], 10: [.6, .955, 0, .7], 11: [.955, 1, 0, .95]}};
  /** De la hoja al coche. piezas: [{clave, lado, caja: [x0, y0, x1, y1] de 0 a 1, n}]. Devuelve qué pieza hay en cada parte. */
  function repartir(m, cuerpo, frente, piezas) {
    const R = RANGOS[cuerpo], de = []; m.estado.cuerpo = cuerpo; m.estado.mapas = PANELES.map((clave, k) => { const r = colocar(clave, k); return r && {...r, n: de[k] || 0}; }); m.pedir(); return de;
    function colocar(clave, k) {
      if (!k) return null; const lado = LADO[k] || "", busca = c => piezas.filter(p => p.clave === c && (!lado || !p.lado || p.lado === lado)).sort((a, b) => (b.lado === lado) - (a.lado === lado) || b.area - a.area)[0]; let p, tr; for (const t of SALE_DE[clave]) if ((p = busca(t[0]))) { tr = t; break; } de[k] = p ? p.n : 0; const rango = R[k] || R[k - 1] || [0, 1, 0, 1]; if (!p) return {rango, origen: [-1, 0, 0, 0], alto: [0, 0]};
      let [x0, y0, x1, y1] = p.caja; const w = x1 - x0, h = y1 - y0, [a, b] = [tr[1] ?? 0, tr[2] ?? 1], suelta = ["aleron", "aleron_lado", "splitter", "retrovisor", "soporte_aleron"].includes(clave), cruzada = /parachoques|splitter/.test(clave) && w > 1.5 * h;
      if (suelta || cruzada) return w >= h === (clave !== "aleron_lado") || cruzada ? {rango, origen: [x0, y0, 0, 0], alto: [w, h]} : {rango, origen: [x0, y0, w, h], alto: [0, 0]};
      if (frente === "abajo") { const L = y1 - y0, der = lado !== "i"; return {rango, origen: [lado ? (der ? x0 : x1) : x0, y1 - a * L, 0, 0], alto: [lado ? (der ? w : -w) : w, -(b - a) * L]}; }
      const izq = frente !== "der", u0 = izq ? x0 + a * w : x1 - a * w, du = (izq ? 1 : -1) * (b - a) * w, arriba = (lado === "d") === izq; return {rango, origen: lado ? [u0, arriba ? y0 : y1, du, arriba ? h : -h] : [u0, izq ? y0 : y1, du, izq ? h : -h], alto: [0, 0]};
    }
  }
  return {montar, repartir, PANELES, LADO};
})();
