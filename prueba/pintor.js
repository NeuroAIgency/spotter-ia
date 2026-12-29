// Pinta un coche. El dibujo se calcula sobre el modelo 3D y se pasa a sus texturas: por eso una franja sigue recta del capó a la puerta.
const DISENOS = {liso: "Liso", franjas: "Franjas", flecha: "Flecha", diagonal: "Dos tonos", degradado: "Degradado", onda: "Onda", mitades: "Mitades", panal: "Panal", cristales: "Cristales", techo: "Techo a contraste", rayas: "Rayas", foto: "Tu imagen", velocidad: "Velocidad", angulos: "Ángulos", lineas: "Líneas", prototipo: "Camuflaje de prototipo"};
const TRAMAS = {ninguna: "Sin trama", rayas: "Rayas finas", cuadros: "Cuadros", puntos: "Puntos", panal: "Panal", camuflaje: "Camuflaje", triangulos: "Triángulos", carbono: "Carbono", espiga: "Espiga", lluvia: "Puntos que crecen", foto: "Tu imagen repetida"};

const VERTICE = `#version 300 es
layout(location=0) in vec3 a; layout(location=1) in vec3 n; layout(location=2) in vec2 t;
uniform mat4 camara; uniform bool plano; out vec3 p; out vec3 nor; out vec2 uv;
void main(){ p=a; nor=n; uv=t; gl_Position = plano ? vec4(t*2.-1.,0.,1.) : camara*vec4(a,1.); }`;
const PANTALLA = `#version 300 es
out vec2 uv; void main(){ vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=q; gl_Position=vec4(q*2.-1.,0.,1.); }`;

const CUBRE = `#version 300 es
precision highp float; in vec3 p; in vec3 nor; in vec2 uv; out vec4 o;
void main(){ float u=1./255.; o=vec4(p.x>.15?u:0., p.x<-.15?u:0., u, 1.); }`;

const DIBUJO = `#version 300 es
precision highp float; in vec3 p; in vec3 nor; in vec2 uv; out vec4 o;
uniform vec3 A,B,C,D; uniform vec3 caja0,caja1; uniform int tipo,trama,zona; uniform float pos,incl,tam,fino,fuerza; uniform sampler2D foto,fotoTrama; uniform bool entera,simetrico;
float borde(float d){ float w=fwidth(d)+1e-5; return clamp(d/w+.5,0.,1.); }
float dentro(float x,float a,float b){ return borde(x-a)*borde(b-x); }
vec3 azar(vec3 q){ q=fract(q*vec3(.1031,.1030,.0973)); q+=dot(q,q.yxz+33.33); return fract((q.xxy+q.yxx)*q.zyx); }
vec2 encima(vec3 q){ vec3 k=abs(nor); return k.y>k.x&&k.y>k.z?q.zx:k.x>k.z?q.zy:q.xy; }
float ruido(vec2 q){ vec2 i=floor(q),f=fract(q); f=f*f*(3.-2.*f); float a=azar(vec3(i,1.)).x,b=azar(vec3(i+vec2(1,0),1.)).x,c=azar(vec3(i+vec2(0,1),1.)).x,d=azar(vec3(i+1.,1.)).x; return mix(mix(a,b,f.x),mix(c,d,f.x),f.y); }
float hex(vec2 q,out vec2 c){ const vec2 s=vec2(1.,1.7320508); vec2 a=mod(q,s)-s*.5,b=mod(q-s*.5,s)-s*.5; vec2 g=dot(a,a)<dot(b,b)?a:b; c=q-g; g=abs(g); return max(g.x,dot(g,s*.5)); }
void main(){
  vec3 p=vec3(simetrico&&tipo!=6&&tipo!=11?abs(p.x):p.x,p.yz); // las mitades y la foto no se parten
  vec3 k=(p-caja0)/(caja1-caja0); float l=k.z, h=k.y, x=abs(p.x), q=l+(h-.5)*incl, b=0., c=0.; vec4 im=vec4(0.); // b y c: cuánto hay del segundo y del tercer color
  if(tipo==1){ float w=.05+.2*tam, e=.03+pos*.25, s=borde(abs(nor.y)+.5-abs(nor.x)); b=dentro(x,e,e+w)*s; c=dentro(x,e+w+.02,e+w+.04)*s; }
  else if(tipo==2){ float v=q+x*.18*sign(incl+.001), w=.06+.3*tam; b=dentro(v,pos,pos+w); c=dentro(v,pos+w+.02,pos+w+.045); }
  else if(tipo==3){ b=borde(q-pos); c=dentro(q,pos-.012-.05*tam,pos); }
  else if(tipo==4){ b=smoothstep(pos-.1-.5*tam,pos+.1+.5*tam,q); }
  else if(tipo==5){ float y=h-(pos*.7+.1)-.16*sin(l*5.5+1.)*(.4+tam)+l*incl*.3; b=borde(-y); c=dentro(y,.015,.05); }
  else if(tipo==6){ float s=p.x+(l-.5)*incl*.8+(pos-.5); b=borde(s); c=dentro(s,-.01-.12*tam,.01+.12*tam); }
  else if(tipo==7){ vec2 e; float r=hex(encima(p)/(.05+.16*tam),e), g=smoothstep(pos-.45,pos+.45,q); float z=borde(g*.56-r); if(azar(vec3(floor(e*7.+.5),3.)).x>.86) c=z; else b=z; }
  else if(tipo==8){ vec3 g=p/(.18+.5*tam), i0=floor(g), cual=vec3(0.); float m=9.; for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)for(int n=-1;n<2;n++){ vec3 r=i0+vec3(i,j,n); float d=distance(g,r+azar(r+7.)); if(d<m){m=d;cual=r;} }
    float z=azar(cual+2.).x, g2=smoothstep(pos-.5,pos+.5,q); b=z<g2*.62?1.:0.; c=z>=g2*.62&&z<g2*.8?1.:0.; }
  else if(tipo==9){ float y=h-(.45+pos*.35)+(l-.5)*incl*.4; b=borde(y); c=dentro(y,-.012-.06*tam,0.); }
  else if(tipo==10){ float s=q*(2.+10.*(1.-tam))+pos; float d=abs(fract(s)-.5); b=borde(.25-d); c=0.; }
  else if(tipo==11){ vec2 u=encima(k); u=(u-.5)/(.35+1.3*tam)+vec2(.5+(.5-pos),.5); u=vec2(nor.x>.45&&abs(nor.y)<=abs(nor.x)?1.-u.x:u.x,1.-u.y); im=texture(foto,u); }
  else if(tipo==12){ vec2 u=encima(p); float n=u.y/.034, f=floor(n), r=azar(vec3(f,1.,5.)).x, s=azar(vec3(f,2.,5.)).x, a=pos+(r-.5)*(.1+.8*tam); b=borde(q-a); c=s>.72?dentro(q,a-.05-.12*r,a-.012):0.; }
  else if(tipo==13){ vec2 u=encima(p)/(.2+.5*tam); u.x+=u.y*.55; vec2 i0=floor(u), g=u-i0; float t=g.x>g.y?1.:0.; vec3 r=azar(vec3(i0,t+4.)); float d=q-pos+(r.x-.5)*(.25+.5*tam); b=d>0.?1.:0.; c=d<=0.&&d>-.09&&r.y>.55?1.:0.; }
  else if(tipo==14){ float y=h+.17*sin(l*4.2+.6)+.05*sin(l*9.)-l*incl*.35, n=(y-pos*.5+.1)*(9.+16.*(1.-tam)), g=clamp((l-.1)*1.1,0.,1.), i0=floor(n); b=borde(.06+.3*g-abs(fract(n)-.5)); if(abs(i0-3.)<.5){ c=b; b=0.; } }
  else if(tipo==15){ vec2 u=encima(p)/(.1+.28*tam); float r=ruido(u)*2.+ruido(u*2.1+7.)*.8; b=borde(.25-abs(fract(r*(1.4+pos*2.))-.5)); c=0.; }
  b*=1.-c; vec3 col=mix(mix(A,B,b),C,c)*(1.-im.a)+im.rgb;
  // La trama solo se pone donde diga: en todo, en el color principal o en el segundo.
  float z=zona==0?1.:zona==1?(1.-b)*(1.-c)*(1.-im.a):b, m=0.; vec2 u=encima(p)/(.03+.35*fino*fino); vec3 ct=D;
  if(trama==1) m=borde(.25-abs(fract(u.x+u.y)-.5)); else if(trama==2){ vec2 g=floor(u); m=mod(g.x+g.y,2.); }
  else if(trama==3) m=borde(.32-length(fract(u)-.5)); else if(trama==4){ vec2 e; m=borde(hex(u,e)-.44); }
  else if(trama==5){ float r=ruido(u)+.5*ruido(u*2.3+9.); m=borde(r-.82); if(r<.52){ m=borde(.52-r)*.55; } }
  else if(trama==6){ vec2 g=fract(u); vec2 i=floor(u); float s=mod(i.x+i.y,2.); float d=s<.5?g.x-g.y:g.x+g.y-1.; m=azar(vec3(i,d>0.?1.:2.)).x>.5?1.:0.; }
  else if(trama==7){ vec2 g=fract(u*2.); vec2 i=floor(u*2.); m=(mod(i.x+i.y,2.)<.5?g.x:g.y)*.9; }
  else if(trama==8){ float s=abs(fract(u.x)-.5)*1.2+u.y; m=borde(.25-abs(fract(s)-.5)); }
  else if(trama==9){ float r=length(fract(u)-.5); m=borde(smoothstep(0.,1.,entera?l:1.-l)*.62-r); }
  else if(trama==10){ vec4 g=texture(fotoTrama,vec2(nor.x>.45?-u.x:u.x,-u.y)*.35); m=g.a; ct=g.rgb/max(g.a,.004); }
  o=vec4(mix(col,ct,m*z*fuerza),1.); }`;

const PEGATINA = `#version 300 es
precision highp float; in vec3 p; in vec3 nor; in vec2 uv; out vec4 o; uniform sampler2D s,lados; uniform bool compartida; uniform vec3 centro,eje,derecha,arriba; uniform vec2 medida; uniform float hondo; uniform bool marcar;
void main(){
  if(dot(normalize(nor),eje)<.3) discard; vec3 q=p-centro; if(abs(dot(q,eje))>hondo) discard; if(abs(eje.x)>.5&&p.x*eje.x<0.) discard;
  vec2 u=vec2(dot(q,derecha),dot(q,arriba))/medida+.5; if(u.x<=0.||u.y<=0.||u.x>=1.||u.y>=1.) discard;
  // Donde los dos costados comparten el mismo trozo de textura, un número saldría del revés en uno de ellos.
  vec4 l=texture(lados,uv); if(compartida&&l.r>.002&&l.g>.002) discard;
  o=texture(s,vec2(u.x,1.-u.y)); if(marcar){ if(o.a<.5) discard; o.a=.75; } }`;

const CRECER = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D s; uniform float paso; out vec4 o;
void main(){ o=texture(s,uv); if(o.a>.5) return; vec4 m=vec4(0.); for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){ vec4 t=texture(s,uv+vec2(i,j)*paso); if(t.a>.5) m+=vec4(t.rgb,1.); } if(m.a>0.) o=vec4(m.rgb/m.a,1.); }`;

const JUNTAR = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D dibujo,base; uniform float claro,sombra; uniform bool guardarAlfa,hayBase; out vec4 o;
void main(){ vec4 d=texture(dibujo,uv), b=hayBase?texture(base,uv):vec4(.5,.5,.5,1.); float s=clamp(dot(b.rgb,vec3(.3,.59,.11))/claro,0.,1.12); if(d.a<.9) s=max(s,.95); vec3 c=min(d.rgb*mix(1.,s,sombra),1.); // a 0,75, un código QR: las juntas de la chapa no lo cruzan
  // Opaca a propósito: en el juego, la parte transparente de esta textura deja ver debajo el color de serie.
  o=d.a>.5?vec4(c,guardarAlfa?b.a:1.):b; }`;

const COCHE = `#version 300 es
precision highp float; in vec3 p; in vec3 nor; in vec2 uv; uniform sampler2D s; uniform bool conTextura; uniform vec4 color; uniform vec3 ojo; uniform float brillo; out vec4 o;
vec3 cielo(vec3 r){ float y=r.y; vec3 c=mix(vec3(.10,.12,.15),vec3(.42,.48,.56),smoothstep(-.1,.9,y)); c+=vec3(1.)*smoothstep(.55,.62,y)*smoothstep(.34,.28,abs(r.x-.15*sin(r.z*3.)))*.9; return c; }
void main(){ vec3 v=normalize(ojo-p), n=normalize(nor); if(dot(n,v)<0.) n=-n; vec3 c=conTextura?texture(s,uv).rgb:color.rgb; vec3 l=normalize(vec3(.45,1.,.35));
  float d=.56+.2*n.y+.42*max(dot(n,l),0.), f=pow(1.-max(dot(n,v),0.),4.); vec3 r=c*d+cielo(reflect(-v,n))*(brillo*(.10+.7*f))+pow(max(dot(n,normalize(l+v)),0.),70.)*brillo*.7; o=vec4(r,color.a); }`;

const aColor = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);

class Pintor {
  constructor(lienzo) {
    const gl = this.gl = lienzo.getContext("webgl2", {antialias: true, alpha: true, preserveDrawingBuffer: true}); if (!gl) throw Error("La pantalla no puede dibujar en 3D en este PC.");
    this.lienzo = lienzo; gl.getExtension("EXT_color_buffer_float"); this.s3tc = gl.getExtension("WEBGL_compressed_texture_s3tc"); this.bptc = gl.getExtension("EXT_texture_compression_bptc");
    this.programas = {cubre: this.programa(VERTICE, CUBRE), dibujo: this.programa(VERTICE, DIBUJO), pegatina: this.programa(VERTICE, PEGATINA), crecer: this.programa(PANTALLA, CRECER), juntar: this.programa(PANTALLA, JUNTAR), coche: this.programa(VERTICE, COCHE)};
    this.vacio = gl.createVertexArray(); this.imagenes = new Map(); this.piezas = []; this.giro = -.65; this.alto = .28; this.lejos = 1; this.maximo = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  }
  programa(v, f) {
    const gl = this.gl, p = gl.createProgram();
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(([t, c]) => { const s = gl.createShader(t); gl.shaderSource(s, c); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name.replace("[0]", ""); u[n] = gl.getUniformLocation(p, n); }
    return {p, u};
  }
  usar(nombre) { const x = this.programas[nombre]; this.gl.useProgram(x.p); return x.u; }
  atar(u, unidad, textura) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unidad); gl.bindTexture(gl.TEXTURE_2D, textura); gl.uniform1i(u, unidad); }
  hoja(lado, mips) {
    const gl = this.gl, t = gl.createTexture(), f = gl.createFramebuffer(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, mips ? Math.log2(lado) + 1 : 1, gl.RGBA8, lado, lado); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    if (!mips) [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(k => gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE));
    gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return {t, f, lado};
  }
  tirar(h) { if (h) { this.gl.deleteTexture(h.t); this.gl.deleteFramebuffer(h.f); } }

  // --- el coche ----------------------------------------------------------------------------
  cargar(bloque) {
    const gl = this.gl, largo = new DataView(bloque).getUint32(0, true), ficha = JSON.parse(new TextDecoder().decode(new Uint8Array(bloque, 4, largo))), puntos = new Float32Array(bloque, 4 + largo);
    this.soltar(); this.ficha = ficha; this.vao = gl.createVertexArray(); this.bufer = gl.createBuffer(); gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.bufer); gl.bufferData(gl.ARRAY_BUFFER, puntos, gl.STATIC_DRAW);
    [[0, 3, 0], [1, 3, 12], [2, 2, 24]].forEach(([i, n, d]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 32, d); }); gl.bindVertexArray(null);
    this.cajaTotal = this.medir(puntos, ficha.materiales.filter(m => !m.interior)); this.puntos = puntos; return ficha;
  }
  medir(puntos, piezas) {
    const a = [9, 9, 9], b = [-9, -9, -9];
    piezas.forEach(m => { for (let i = m.inicio * 8, f = i + m.cuenta * 8; i < f; i += 8) for (let k = 0; k < 3; k++) { const v = puntos[i + k]; if (v < a[k]) a[k] = v; if (v > b[k]) b[k] = v; } });
    return [a, b];
  }
  soltar() { const gl = this.gl; if (this.vao) { gl.deleteVertexArray(this.vao); gl.deleteBuffer(this.bufer); } this.piezas.forEach(p => { this.tirar(p.hoja); this.tirar(p.lados); if (p.base) gl.deleteTexture(p.base); }); this.piezas = []; this.vao = this.puntos = null; }

  // Las texturas que hay que pintar, según las piezas elegidas. leer(textura, skin) trae el archivo.
  async elegir(nombres, leer) {
    const m = this.ficha.materiales.filter(x => nombres.has(x.nombre)), grupos = new Map(); m.forEach(x => grupos.set(x.textura, [...(grupos.get(x.textura) || []), x]));
    this.piezas.forEach(p => { if (!grupos.has(p.textura)) { this.tirar(p.hoja); this.tirar(p.lados); if (p.base) this.gl.deleteTexture(p.base); } }); const antes = new Map(this.piezas.map(p => [p.textura, p])), nuevas = [];
    for (const [textura, materiales] of grupos) {
      let p = antes.get(textura); if (!p) p = {textura, base: null};
      p.materiales = materiales; p.alfa = materiales.some(x => x.alfa); this.tirar(p.lados); this.cubrir(p);
      if (!("claro" in p)) await this.buscarBase(p, leer); nuevas.push(p);
    }
    const chapa = m.filter(x => x.banda < 2); this.piezas = nuevas; this.caja = m.length ? this.medir(this.puntos, chapa.length ? chapa : m) : this.cajaTotal;
  }
  dibujar(materiales) { const gl = this.gl; gl.bindVertexArray(this.vao); materiales.forEach(x => gl.drawArrays(gl.TRIANGLES, x.inicio, x.cuenta)); }
  // Cuánta textura usa cada costado: dice si los dos comparten dibujo y si la pieza no tiene una plantilla de verdad.
  cubrir(p) {
    const gl = this.gl, N = 512; p.lados = this.hoja(N); gl.viewport(0, 0, N, N); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    const u = this.usar("cubre"); gl.uniform1i(u.plano, 1); this.dibujar(p.materiales); gl.disable(gl.BLEND); const d = new Uint8Array(N * N * 4); gl.readPixels(0, 0, N, N, gl.RGBA, gl.UNSIGNED_BYTE, d);
    let usados = 0, ambos = 0, apilados = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 2]) { usados++; if (d[i] && d[i + 1]) ambos++; if (d[i + 2] > 6) apilados++; }
    p.usado = usados / N / N; p.espejo = usados ? ambos / usados : 0; p.sinPlantilla = p.usado < .01 || apilados / (usados || 1) > .5; p.cubierto = d;
  }
  async buscarBase(p, leer) {
    // Una base gris conserva líneas, juntas y sombras del coche. Una ya decorada, no: se busca en sus skins la más limpia.
    let mejor = null; const candidatas = ["", ...(p.materiales.find(x => x.bases.length) || {bases: []}).bases];
    for (const skin of candidatas) {
      const t = await leer(p.textura, skin).then(b => b && this.subir(b)).catch(() => null); if (!t) continue; const m = this.mirar(t, p);
      if (!mejor || m.nota < mejor.nota) { if (mejor) this.gl.deleteTexture(mejor.t); mejor = {t, ...m}; } else this.gl.deleteTexture(t);
      if (mejor.nota < .08) break;
    }
    p.base = mejor && mejor.t; p.claro = mejor ? Math.max(.12, mejor.claro) : 1; p.limpia = !!mejor && mejor.nota < .3;
  }
  mirar(t, p) {
    const gl = this.gl, N = 512, h = this.hoja(N), u = this.usar("juntar"); gl.viewport(0, 0, N, N); this.atar(u.dibujo, 0, this.nada()); this.atar(u.base, 1, t); gl.uniform1i(u.hayBase, 1); gl.uniform1f(u.claro, 1); gl.bindVertexArray(this.vacio); gl.drawArrays(gl.TRIANGLES, 0, 3);
    const d = new Uint8Array(N * N * 4); gl.readPixels(0, 0, N, N, gl.RGBA, gl.UNSIGNED_BYTE, d); this.tirar(h); const luz = []; let color = 0, n = 0;
    for (let i = 0; i < d.length; i += 4) if (p.cubierto[i + 2]) { const a = Math.max(d[i], d[i + 1], d[i + 2]), b = Math.min(d[i], d[i + 1], d[i + 2]); color += (a - b) / 255; n++; luz.push((.3 * d[i] + .59 * d[i + 1] + .11 * d[i + 2]) / 255); }
    luz.sort((a, b) => a - b); const claro = luz[Math.floor(luz.length * .6)] || 0; return {claro, nota: n ? color / n * 2 + Math.max(0, .35 - claro) : 1};
  }
  nada() { if (!this._nada) { const gl = this.gl; this._nada = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this._nada); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); } return this._nada; }

  async subir(bloque) {
    const gl = this.gl, b = new Uint8Array(bloque), v = new DataView(bloque); let imagen = null; const t = gl.createTexture();
    if (v.getUint32(0, true) !== 0x20534444) imagen = await createImageBitmap(new Blob([b]), {premultiplyAlpha: "none", colorSpaceConversion: "none"}); // PNG o JPG con otro nombre
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); while (gl.getError());
    if (imagen) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, imagen);
    else {
      const alto = v.getUint32(12, true), ancho = v.getUint32(16, true), marcas = v.getUint32(80, true), codigo = String.fromCharCode(...b.slice(84, 88)), bits = v.getUint32(88, true); let formato = 0, inicio = 128, octetos = 16;
      const S = this.s3tc || {}, Q = this.bptc || {};
      if (marcas & 4) {
        const dx = codigo === "DX10" ? v.getUint32(128, true) : 0; if (dx) inicio = 148;
        if (codigo === "DXT1" || dx === 71 || dx === 72) { formato = S.COMPRESSED_RGBA_S3TC_DXT1_EXT; octetos = 8; } else if (codigo === "DXT3" || dx === 74 || dx === 75) formato = S.COMPRESSED_RGBA_S3TC_DXT3_EXT;
        else if (codigo === "DXT5" || dx === 77 || dx === 78) formato = S.COMPRESSED_RGBA_S3TC_DXT5_EXT; else if (dx === 98 || dx === 99) formato = Q.COMPRESSED_RGBA_BPTC_UNORM_EXT;
        if (!formato) { gl.deleteTexture(t); return null; }
        gl.compressedTexImage2D(gl.TEXTURE_2D, 0, formato, ancho, alto, 0, b.subarray(inicio, inicio + Math.ceil(ancho / 4) * Math.ceil(alto / 4) * octetos));
      } else {
        const n = bits >> 3, m = [92, 96, 100, 104].map(o => v.getUint32(o, true)); if (n < 1 || n > 4 || !m[0]) { gl.deleteTexture(t); return null; }
        const canal = m.map(x => { if (!x) return null; const d = Math.clz32(x & -x) ^ 31; return [x, d, 255 / (x >>> d)]; }), s = new Uint8Array(ancho * alto * 4);
        for (let i = 0, o = inicio; i < s.length; i += 4, o += n) { let x = 0; for (let k = 0; k < n; k++) x |= b[o + k] << (8 * k); for (let k = 0; k < 4; k++) { const c = canal[k]; s[i + k] = c ? ((x & c[0]) >>> c[1]) * c[2] : k === 3 ? 255 : s[i]; } }
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, ancho, alto, 0, gl.RGBA, gl.UNSIGNED_BYTE, s);
      }
    }
    if (gl.getError()) { gl.deleteTexture(t); return null; } return t;
  }

  // --- el dibujo ------------------------------------------------------------------------------
  // Un lienzo o una imagen, como textura. Se guarda por su clave y se tira cuando ya no se usa.
  imagen(clave, crear, repetir) {
    let x = this.imagenes.get(clave); if (!x) {
      const gl = this.gl, c = crear(); if (!c) return null; x = {t: gl.createTexture(), forma: c.width / c.height}; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, x.t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (!repetir) [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(k => gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE)); this.imagenes.set(clave, x);
    }
    x.usada = true; return x;
  }
  limpiar() { this.imagenes.forEach((x, k) => { if (!x.usada) { this.gl.deleteTexture(x.t); this.imagenes.delete(k); } x.usada = false; }); }

  // d: {colores: [4], diseno, pos, incl, tam, trama, zona, fino, fuerza, sombras, foto, fotoTrama, propios: {pieza: color}, pegatinas: [{t, centro, eje, derecha, arriba, ancho, alto, hondo}]}
  hornear(p, d, lado) {
    const gl = this.gl, a = this.hoja(lado), b = this.hoja(lado), claves = o => Object.keys(o); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.viewport(0, 0, lado, lado); gl.clearColor(0, 0, 0, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, a.f); gl.clear(gl.COLOR_BUFFER_BIT); let u = this.usar("dibujo"); gl.uniform1i(u.plano, 1); gl.uniform3fv(u.caja0, this.caja[0]); gl.uniform3fv(u.caja1, this.caja[1]);
    for (const k of ["pos", "incl", "tam", "fino", "fuerza"]) gl.uniform1f(u[k], d[k]); gl.uniform1i(u.zona, d.zona); gl.uniform1i(u.entera, 1); gl.uniform1i(u.simetrico, d.simetria ? 1 : 0); this.atar(u.foto, 0, d.foto ? d.foto.t : this.nada()); this.atar(u.fotoTrama, 1, d.fotoTrama ? d.fotoTrama.t : this.nada());
    const conDibujo = p.materiales.filter(m => !d.propios[m.nombre]);
    p.materiales.forEach(m => {
      const propio = d.propios[m.nombre], simple = propio || p.sinPlantilla; ["A", "B", "C", "D"].forEach((k, i) => gl.uniform3fv(u[k], aColor(propio || d.colores[i])));
      gl.uniform1i(u.tipo, simple ? 0 : Math.max(0, claves(DISENOS).indexOf(d.diseno))); gl.uniform1i(u.trama, simple ? 0 : Math.max(0, claves(TRAMAS).indexOf(d.trama))); this.dibujar([m]);
    });
    if (!p.sinPlantilla && conDibujo.length) {
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); u = this.usar("pegatina"); gl.uniform1i(u.plano, 1); gl.uniform1i(u.compartida, p.espejo > .02 ? 1 : 0); this.atar(u.lados, 1, p.lados.t);
      d.pegatinas.forEach(g => { this.atar(u.s, 0, g.t); for (const k of ["centro", "eje", "derecha", "arriba"]) gl.uniform3fv(u[k], g[k]); gl.uniform2f(u.medida, g.ancho, g.alto); gl.uniform1f(u.hondo, g.hondo); this.dibujar(conDibujo);
        if (g.limpia) { gl.disable(gl.BLEND); gl.colorMask(false, false, false, true); gl.uniform1i(u.marcar, 1); this.dibujar(conDibujo); gl.uniform1i(u.marcar, 0); gl.colorMask(true, true, true, true); gl.enable(gl.BLEND); } }); gl.disable(gl.BLEND);
    }
    gl.bindVertexArray(this.vacio); u = this.usar("crecer"); gl.uniform1f(u.paso, 1 / lado); let de = a, en = b;
    // Los bordes se alargan unos puntos: sin eso, de lejos asoma el color de fondo en las juntas.
    for (let i = 0; i < lado / 512; i++) { gl.bindFramebuffer(gl.FRAMEBUFFER, en.f); this.atar(u.s, 0, de.t); gl.drawArrays(gl.TRIANGLES, 0, 3); [de, en] = [en, de]; }
    if (!p.hoja || p.hoja.lado !== lado) { this.tirar(p.hoja); p.hoja = this.hoja(lado, true); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, p.hoja.f); gl.viewport(0, 0, lado, lado); u = this.usar("juntar"); this.atar(u.dibujo, 0, de.t); this.atar(u.base, 1, p.base || this.nada()); gl.uniform1i(u.hayBase, p.base ? 1 : 0); gl.uniform1i(u.guardarAlfa, p.alfa && p.base ? 1 : 0);
    gl.uniform1f(u.claro, p.claro); gl.uniform1f(u.sombra, p.limpia && d.sombras !== false ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, p.hoja.t); gl.generateMipmap(gl.TEXTURE_2D); this.tirar(a); this.tirar(b);
  }
  pintar(d, lado = 2048) { this.piezas.forEach(p => this.hornear(p, d, Math.min(lado, this.maximo))); this.limpiar(); }
  sacar(p) { const gl = this.gl, l = p.hoja.lado, s = new Uint8Array(l * l * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, p.hoja.f); gl.readPixels(0, 0, l, l, gl.RGBA, gl.UNSIGNED_BYTE, s); return s; }

  // --- dónde se pulsa -----------------------------------------------------------------------------
  // Primer punto del coche que toca un rayo: {p, n}. materiales: por defecto, lo que se está pintando.
  rayo(origen, dir, materiales = this.piezas.flatMap(p => p.materiales)) {
    const P = this.puntos; let mejor = 1e9, r = null;
    materiales.forEach(m => { for (let i = m.inicio * 8, f = i + m.cuenta * 8; i < f; i += 24) {
      const ax = P[i], ay = P[i + 1], az = P[i + 2], ux = P[i + 8] - ax, uy = P[i + 9] - ay, uz = P[i + 10] - az, vx = P[i + 16] - ax, vy = P[i + 17] - ay, vz = P[i + 18] - az;
      const hx = dir[1] * vz - dir[2] * vy, hy = dir[2] * vx - dir[0] * vz, hz = dir[0] * vy - dir[1] * vx, det = ux * hx + uy * hy + uz * hz; if (det > -1e-12 && det < 1e-12) continue;
      const sx = origen[0] - ax, sy = origen[1] - ay, sz = origen[2] - az, a = (sx * hx + sy * hy + sz * hz) / det; if (a < 0 || a > 1) continue;
      const qx = sy * uz - sz * uy, qy = sz * ux - sx * uz, qz = sx * uy - sy * ux, b = (dir[0] * qx + dir[1] * qy + dir[2] * qz) / det; if (b < 0 || a + b > 1) continue;
      const t = (vx * qx + vy * qy + vz * qz) / det; if (t > 1e-4 && t < mejor) { mejor = t; r = {p: origen.map((o, k) => o + dir[k] * t), n: [P[i + 3], P[i + 4], P[i + 5]]}; }
    } });
    return r;
  }
  // Dónde están el capó y el techo de este coche: chapa seguida, mirando desde arriba por el centro. Un coche abierto no tiene techo.
  zonas() {
    if (this._zonas && this._zonas.de === this.caja) return this._zonas; const [a, b] = this.caja, N = 90, paso = (b[2] - a[2]) / N, tramos = []; let t = null; const x = (a[0] + b[0]) / 2 + .012;
    for (let i = 0; i <= N; i++) { const z = a[2] + paso * i, r = this.rayo([x, 9, z], [0, -1, 0]), vale = r && r.n[1] > .45; if (vale && t && Math.abs(r.p[1] - t.y) < .11) { t.z1 = z; t.y = r.p[1]; t.alto = Math.max(t.alto, r.p[1]); } else if (vale) tramos.push(t = {z0: z, z1: z, y: r.p[1], alto: r.p[1]}); else t = null; }
    const buenos = tramos.filter(s => s.z1 - s.z0 > .22), medio = (a[2] + b[2]) / 2, techo = buenos.filter(s => s.alto > a[1] + (b[1] - a[1]) * .86).sort((p, q) => q.alto - p.alto)[0] || null, capo = buenos.filter(s => s !== techo && (s.z0 + s.z1) / 2 < medio - (b[2] - a[2]) * .12).sort((p, q) => q.z1 - q.z0 - p.z1 + p.z0)[0] || null;
    const r = this.ficha.ruedas, radio = r.LF ? r.LF[1] : .33, puerta = r.LF && r.LR ? {z0: r.LF[2] + radio * 1.22, z1: r.LR[2] - radio * 1.22} : {z0: a[2] + (b[2] - a[2]) * .3, z1: a[2] + (b[2] - a[2]) * .72};
    return this._zonas = {de: this.caja, capo, techo, puerta};
  }
  tocar(x, y) { // x, y de -1 a 1 en el lienzo
    if (!this.vista) return null; const {ojo, ejes: [a, b, c], e, r} = this.vista, d = a.map((v, k) => v * x / (e * r) + b[k] * y / e - c[k]), l = Math.hypot(...d); return this.rayo(ojo, d.map(v => v / l));
  }

  // --- verlo -----------------------------------------------------------------------------------
  ver(ancho = this.lienzo.width, alto = this.lienzo.height) {
    const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, ancho, alto); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); if (!this.vao) return; gl.enable(gl.DEPTH_TEST);
    const [a, b] = this.cajaTotal, centro = a.map((v, i) => (v + b[i]) / 2), radio = Math.hypot(...a.map((v, i) => b[i] - v)) / 2, f = 3.2, dist = radio * f * this.lejos * Math.max(.7, 1.05 * alto / ancho);
    const ojo = [centro[0] + dist * Math.cos(this.alto) * Math.sin(this.giro), centro[1] + dist * Math.sin(this.alto), centro[2] - dist * Math.cos(this.alto) * Math.cos(this.giro)];
    const z = [0, 1, 2].map(i => (ojo[i] - centro[i]) / dist), cruz = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], x0 = cruz([0, 1, 0], z), lx = Math.hypot(...x0), x = x0.map(v => v / lx), y = cruz(z, x), pt = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
    const e = f, cerca = Math.max(.05, dist - radio * 1.6), lejos = dist + radio * 1.6, c = (lejos + cerca) / (cerca - lejos), dd = 2 * lejos * cerca / (cerca - lejos), r = alto / ancho;
    const V = [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -pt(x, ojo), -pt(y, ojo), -pt(z, ojo), 1], M = new Float32Array(16);
    for (let i = 0; i < 4; i++) { M[i * 4] = V[i * 4] * e * r; M[i * 4 + 1] = V[i * 4 + 1] * e; M[i * 4 + 2] = V[i * 4 + 2] * c + V[i * 4 + 3] * dd; M[i * 4 + 3] = -V[i * 4 + 2]; }
    this.vista = {ojo, ejes: [x, y, z], e, r}; const u = this.usar("coche"); gl.uniform1i(u.plano, 0); gl.uniformMatrix4fv(u.camara, false, M); gl.uniform3fv(u.ojo, ojo); const pintadas = new Map(this.piezas.flatMap(p => p.materiales.map(m => [m, p])));
    const uno = (m, a) => { const p = pintadas.get(m); this.atar(u.s, 0, p && p.hoja ? p.hoja.t : this.nada()); gl.uniform1i(u.conTextura, p && p.hoja ? 1 : 0); gl.uniform4f(u.color, ...(m.cristal ? [.05, .07, .09] : m.color.map(v => v * .8)), a); gl.uniform1f(u.brillo, p || m.cristal ? 1 : .25); this.dibujar([m]); };
    this.ficha.materiales.filter(m => !m.cristal).forEach(m => uno(m, 1)); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); this.ficha.materiales.filter(m => m.cristal).forEach(m => uno(m, .62)); gl.depthMask(true); gl.disable(gl.BLEND);
  }
}
