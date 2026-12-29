// Los fondos de la pantalla de espera: luz, profundidad y los dos colores del piloto. Se dibujan aquí y a SimHub van como vídeo en bucle.
// Todo se mueve con u, que va de 0 a 1 y vuelve a empezar: cada cosa da un número entero de vueltas y así el corte no se ve.
const FONDOS_LUZ = {
  tunel: ["Túnel de luz", 6, `
vec3 fondo(vec2 p, float u) {
  // Arcos de neón que se acercan, y su reflejo en un suelo mojado.
  vec3 c = vec3(0.); float suelo = -.32;
  float moja = step(p.y, suelo); vec2 q = p; if (moja > .5) { q.y = 2. * suelo - p.y; q.x += (ruido(vec2(p.x * 5., p.y * 150.)) - .5) * .030 * (1. + 6. * (suelo - p.y)); }
  for (float i = 0.; i < 9.; i++) {
    float z = (i + 1. - fract(u * 3.)) * .62 + .18, k = 1. / z; vec2 a = q / k; a.y += .06;
    // Un arco de hombros en ángulo, como los de un hangar.
    vec2 d = abs(a) - vec2(.62, .36); float corte = dot(abs(a), normalize(vec2(1., 1.05))) - .575; float r = abs(max(max(d.x, d.y), corte));
    float abierto = smoothstep(-.42, -.30, a.y), par = mod(i + floor(u * 3.), 3.);
    float fino = (.006 + .004 * z) * (moja > .5 ? 2.6 : 1.), brillo = fino / (r + fino * .35), lejos = exp(-z * .42) * smoothstep(.16, .5, z);
    vec3 tinte = par < .5 ? B : A; c += tinte * brillo * brillo * .55 * lejos * abierto + tinte * .012 / (r + .05) * lejos * abierto + vec3(1.) * smoothstep(fino * 1.1, 0., r) * lejos * abierto * .75;
  }
  if (moja > .5) c *= .42 * exp((p.y - suelo) * 2.4) * (.55 + .9 * ruido(p * vec2(4., 170.)));
  return c + A * .05 * exp(-6. * abs(p.y - suelo)) + mezcla(p) * .03;
}`],
  estelas: ["Estelas", 10, `
vec3 fondo(vec2 p, float u) {
  // Trazos con la cabeza encendida y una cola larga, unos hacia cada lado. El color no es suyo: es del sitio por el que pasan.
  float media = .5 * R.x / R.y, luz = 0.;
  for (float i = 0.; i < 88.; i++) {
    if (i >= 44. * M.x) break;
    float y = fract(i * .61803 + .17 + .012 * azar(i + 3.)) - .5, cola = (.50 + .85 * azar(i + 11.)) * M.y, sentido = M.w == 0. ? (mod(floor(i * .5 + azar(i + 5.) * 1.4), 2.) < 1. ? 1. : -1.) : M.w;
    // Un número entero de pasadas por vuelta: así el corte del bucle no se ve.
    float recorre = 2. * media + cola + .12, d = fract(u * (3. + floor(azar(i + 23.) * 1.99)) + azar(i + 31.)) * recorre - media - p.x * sentido; if (d < -.07 || d > cola) continue;
    float k = 1. - max(d, 0.) / cola, gordo = (.0034 + .0042 * azar(i + 41.) * azar(i + 43.)) * M.z, r = gordo * (.45 + .55 * k), dy = abs(p.y - y), lejos = length(vec2(dy, min(d, 0.)));
    float f = (k * k * .55 + .45 * k) * (.70 + .30 * azar(i + 53.)); f *= smoothstep(r * 1.7, r * .5, lejos) + .50 * exp(-lejos * lejos / (gordo * gordo * 8.)) * k + .20 * exp(-lejos / (gordo * 4.)) * k * smoothstep(-.07, -.03, d); luz = 1. - (1. - luz) * (1. - min(f, 1.));
  }
  // El primer color en los lados y el segundo en el centro. Y sin quemar: se deshace lo que hacen después la viñeta y el revelado.
  vec3 c = mix(pow(A, vec3(.74)), pow(B, vec3(.74)), 1. - abs(p.x) / media) * (luz * .985 + .022); return -log(1. - min(pow(c, vec3(1.136)), .985)) / 1.55 / (1. - .30 * dot(p * vec2(.75, 1.), p * vec2(.75, 1.)));
}`],
  noche: ["Pista de noche", 6, `
vec3 fondo(vec2 p, float u) {
  // Estelas de faros y pilotos sobre asfalto mojado, vistas a ras de suelo.
  float hor = .10; vec3 c = mix(A, B, smoothstep(-.8, .8, p.x)) * .16 * exp(-9. * abs(p.y - hor)); 
  if (p.y < hor) {
    float z = .22 / (hor - p.y + .004), x = p.x * z; float grano = ruido24(vec2(x * 40., z * 6. + u * 24.));
    c += vec3(.022, .024, .03) * (.6 + .8 * grano) * exp(-z * .06);
    for (float i = 0.; i < 10.; i++) {
      float carril = (i - 4.5) * .36 + sin(z * .23 + i) * .10, izq = step(carril, 0.), vel = 2. + mod(i, 3.); float s = fract(z * .045 + (izq > .5 ? u : -u) * vel + azar(i * 7.3));
      float estela = smoothstep(0., .5, s) * smoothstep(1., .92, s), ancho = .012 + .03 * azar(i); vec3 t = izq > .5 ? mix(vec3(1.), A, .72) : B;
      float r = abs(x - carril); c += t * estela * (.010 / (r * r * 26. + ancho * .26) * .052 + smoothstep(ancho, 0., r) * .85) * exp(-z * .035);
      c += t * estela * .05 * exp(-r * 3.4) * (.4 + grano);
    }
    float linea = smoothstep(.02, 0., abs(abs(x) - 2.05)) * step(.45, fract(z * .35 + u * 8.)); c += vec3(.42) * linea * exp(-z * .22);
  } else {
    for (float i = 0.; i < 26.; i++) { vec2 o = vec2(azar(i) * 2.2 - 1.1, hor + .02 + .16 * azar(i + 40.)); float r = length(p - o), t = .008 + .03 * azar(i + 9.); c += (mod(i, 2.) < .5 ? A : B) * smoothstep(t, t * .72, r) * (.10 + .14 * azar(i + 3.)) * (.7 + .3 * sin(6.2832 * (u * (1. + mod(i, 3.)) + azar(i)))); }
    c += mix(A, B, p.x + .5) * .08 * exp(-7. * (p.y - hor));
  }
  return c;
}`],
  hiper: ["Hipervelocidad", 4, `
vec3 fondo(vec2 p, float u) {
  // Destellos que salen del centro, largos y con cola, como una exposición lenta.
  vec3 c = vec3(0.); vec2 q = p - vec2(.0, .06); float r = length(q) + 1e-3, a = atan(q.y, q.x) / 6.2832 + .5;
  for (float k = 0.; k < 6.; k++) {
    float n = 40. + 22. * k, id = floor(a * n), f = (fract(a * n) - .5 - (azar(id * 3.3 + k) - .5) * .5) / n * 6.2832 * r, h = azar(id + k * 91.), h2 = azar(id * 1.7 + k * 13.);
    float viaje = fract(h * 5. + u * (1. + floor(h2 * 3.))), cabeza = .05 + pow(viaje, 2.4) * 1.45, largo = (.05 + .75 * viaje * viaje) * (.5 + .7 * h2), d = (cabeza - r) / largo;
    float cuerpo = clamp(d, 0., 1.) * step(0., d) * step(d, 1.), perfil = pow(1. - cuerpo, 1.7) * smoothstep(0., .10, d), g = .0009 + .0042 * r * h2; float vive = step(.52, h2) * smoothstep(0., .12, viaje) * step(d, 1.);
    vec3 tono = h < .45 ? A : h < .82 ? B : vec3(.9); float l = abs(f); c += (tono * (g * 1.5 / (l + g * .8)) * .34 + vec3(1.) * exp(-l * l / (g * g)) * .55 * (1. - cuerpo)) * perfil * vive * (.35 + 1.1 * r); c += tono * perfil * vive * exp(-l * 60.) * .10;
  }
  return c + mix(A, B, .5 + .5 * sin(a * 6.2832)) * .10 * exp(-r * 4.5) + mix(A, B, p.x + .5) * .035;
}`],
  carbono: ["Fibra de carbono", 6, `
vec3 fondo(vec2 p, float u) {
  // Tejido de sarga con barniz, y dos focos que lo recorren.
  vec2 q = giro(.785) * p * 19.; vec2 id = floor(q), f = fract(q); float k = mod(id.x - id.y, 4.); bool urde = k < 2.;
  float e = (urde ? (mod(id.y - id.x, 4.) < 3. ? 1. - f.y + (k < 1. ? 0. : 1.) : 1. - f.y + (k < 1. ? 0. : 1.)) : f.x + (k < 3. ? 0. : 1.)) * .5 - .5, l = (urde ? f.x : f.y) - .5; float curva = cos(e * 3.1416), hebra = .74 + .26 * sin((urde ? q.x : q.y) * 50.);
  float fase = 6.2832 * u; vec3 n = normalize(vec3(urde ? vec2(l * .55, -e * 1.35) : vec2(e * 1.35, l * .55), 1.)); vec3 c = vec3(.012, .013, .016) * (.4 + 1.6 * curva) * smoothstep(.5, .38, abs(l));
  vec2 f1 = vec2(cos(fase) * .95, .34 + .20 * sin(fase)), f2 = vec2(-cos(fase) * .95, -.30 + .16 * sin(fase * 2.));
  vec3 L1 = normalize(vec3(f1 - p, .34)), L2 = normalize(vec3(f2 - p, .34)); float g = urde ? 1. : .62;
  float s1 = pow(max(dot(n, normalize(L1 + vec3(0., 0., 1.))), 0.), 26.), s2 = pow(max(dot(n, normalize(L2 + vec3(0., 0., 1.))), 0.), 26.);
  c += A * s1 * hebra * g * .85 * exp(-length(f1 - p) * 1.1) + B * s2 * hebra * (1.6 - g) * .85 * exp(-length(f2 - p) * 1.1);
  // El barniz: un reflejo ancho y suave por encima del tejido.
  float b1 = exp(-pow((p.x * .8 + p.y * .6 - f1.x * .9), 2.) * 26.); c += (A * .16 + .05) * b1 * (.6 + .4 * curva) + B * .05 * exp(-length(p - f2) * 2.2);
  return c;
}`],
  aristas: ["Aristas", 6, `
vec3 fondo(vec2 p, float u) {
  // Planos inclinados uno sobre otro, con el canto encendido y la luz resbalando por ellos.
  vec3 c = vec3(.008, .009, .012); float ang = -.42; vec2 q = giro(ang) * p;
  for (float i = 0.; i < 8.; i++) {
    float h = azar(i * 3.1 + 2.), vel = 1. + mod(i, 2.), ancho = .16 + .24 * h; float x = (fract(h * 7. + i * .37 + u * vel) - .5) * (2.6 + ancho * 2.), d = q.x - x;
    float dentro = smoothstep(-ancho, -ancho + .003, d) * smoothstep(ancho, ancho - .003, d); vec3 t = mod(i, 3.) < 1. ? B : A; float prof = .35 + .65 * h;
    float sombra = smoothstep(.0, .22, d - ancho) ; c *= mix(1., mix(.42, 1., sombra), step(ancho, d) * step(d, ancho + .22));
    float luz = exp(-pow(q.y * 1.1 - sin(6.2832 * (u + h)) * .7, 2.) * 3.2); vec3 cara = t * (.05 + .34 * luz * prof) * (.55 + .45 * smoothstep(-ancho, ancho, d)) + vec3(.012);
    c = mix(c, cara, dentro * (.80 + .15 * h)); float canto = .0022 / (abs(d - ancho) + .0016); c += (t + .35) * canto * canto * .20 * (.25 + luz) + t * .010 / (abs(d - ancho) + .03) * luz * prof;
  }
  return c;
}`],
  panal: ["Panal", 6, `
vec3 fondo(vec2 p, float u) {
  vec2 q = p * 6.2, s = vec2(1., 1.7320508), a = mod(q, s) - s * .5, b = mod(q - s * .5, s) - s * .5, g = dot(a, a) < dot(b, b) ? a : b, id = q - g; 
  float borde = .5 - max(abs(g.x), dot(abs(g), s * .5)), h = azar(dot(floor(id * vec2(2., 1.1547005) + .5), vec2(7.1, 3.7))), r = length(id - vec2(-1.4, .6)) ;
  // Una ola que sale de un punto, y celdas que laten por su cuenta.
  float ola = pow(.5 + .5 * cos(6.2832 * (r * .16 - u * 2.)), 10.), ola2 = pow(.5 + .5 * cos(6.2832 * (length(id - vec2(3.4, -1.6)) * .14 + h * .1 - u)), 14.), late = pow(.5 + .5 * sin(6.2832 * (u * (1. + floor(h * 3.)) + h * 9.)), 8.) * step(.8, h);
  float linea = .012 / (borde + .010), relieve = smoothstep(.0, .16, borde); vec3 c = vec3(.010, .011, .015) * (.5 + relieve) + vec3(.03) * relieve * (.5 + g.y) ;
  c += A * linea * (.05 + .85 * ola) + B * linea * (.03 + .8 * ola2) + A * relieve * ola * .16 * (.5 + g.y) + B * relieve * ola2 * .18 * (.5 + g.y) + mix(A, B, step(.9, h)) * relieve * late * .55;
  c += vec3(1.) * smoothstep(.02, .0, borde) * (ola + ola2) * .45; return c;
}`],
  relieve: ["Bloques", 6, `
float alto(vec2 c, float u) { return .10 + .42 * pow(.5 + .5 * cos(6.2832 * (length(c - vec2(0., 7.)) * .10 - u * 2.)), 3.) + .20 * pow(.5 + .5 * sin(6.2832 * (c.x * .07 + u)), 4.) + .05 * azar(dot(c, vec2(3.3, 7.7))); }
vec3 fondo(vec2 p, float u) {
  // Un campo de columnas con una ola de luz: se recorre celda a celda desde la cámara.
  vec3 o = vec3(0., 2.35, -2.2), d = normalize(vec3(p.x * 1.15, p.y - .50, 1.05)); vec3 c = vec3(0.); vec2 cel = floor(o.xz), paso = sign(d.xz), inv = 1. / abs(d.xz + 1e-5), lado = (paso * (cel - o.xz) + paso * .5 + .5) * inv; float t = 0.; vec2 n = vec2(0.);
  for (int i = 0; i < 46; i++) {
    float h = alto(cel, u) * 1.55, sale = min(lado.x, lado.y), techo = (h - o.y) / d.y; float en = o.y + d.y * t;
    float arde = smoothstep(.45, 1.0, h); vec3 tinte = mix(B, A, smoothstep(-5., 5., cel.x + 2. * sin(cel.y))); float niebla = exp(-t * .13);
    if (en < h && t > 0.) { float junta = smoothstep(.0, .05, .5 - abs(fract((n.x > .5 ? o.z + d.z * t : o.x + d.x * t)) - .5)); c = (vec3(.012) + tinte * (.05 + .95 * arde * exp((en - h) * 3.2))) * (n.x > .5 ? .55 : .85) * junta * niebla; break; }
    if (d.y < 0. && techo > t && techo < sale) { vec2 f = abs(fract(o.xz + d.xz * techo) - .5); float b = .5 - max(f.x, f.y); c = (vec3(.02) + tinte * (.10 + 1.0 * arde)) * smoothstep(0., .035, b) + tinte * 1.1 * smoothstep(.06, .025, b) * smoothstep(0., .02, b) * (.22 + 1.3 * arde) + vec3(1.) * arde * arde * .30; c *= exp(-techo * .13); break; }
    if (lado.x < lado.y) { t = lado.x; lado.x += inv.x; cel.x += paso.x; n = vec2(1., 0.); } else { t = lado.y; lado.y += inv.y; cel.y += paso.y; n = vec2(0., 1.); }
  }
  return c + mix(B, A, p.x + .5) * .05 * smoothstep(-.1, .5, p.y);
}`],
  humo: ["Humo", 8, `
vec3 fondo(vec2 p, float u) {
  // El tiempo da la vuelta en círculo dentro del ruido: por eso acaba donde empezó.
  vec2 g = vec2(cos(6.2832 * u), sin(6.2832 * u)); vec2 q = p * 1.5; vec2 w = vec2(nubes(q + g * .32), nubes(q + vec2(5.2, 1.3) - g.yx * .32)); vec2 v = vec2(nubes(q + 2.4 * w + vec2(1.7, 9.2) + g * .24), nubes(q + 2.4 * w + vec2(8.3, 2.8) - g * .24)); float f = nubes(q + 2.6 * v);
  float d = smoothstep(.30, .85, f + .22 * length(w)); vec3 c = mix(vec3(.006, .007, .011), A * .75, d * d) ; c = mix(c, B * .85, smoothstep(.42, .82, v.x) * d); c += vec3(1.) * pow(max(f - .56, 0.), 2.) * 2.4 * d;
  float haz = exp(-pow(dot(p - vec2(-.5, .4), normalize(vec2(.8, 1.))), 2.) * 9.); return c * (.55 + .8 * haz);
}`],
  bandera: ["Bandera de cuadros", 6, `
float tela(vec2 p, float u) { return .055 * sin(p.x * 7. - 6.2832 * u * 3. + p.y * 1.8) + .040 * sin(p.x * 4.1 + p.y * 5.2 - 6.2832 * u * 2.) + .018 * sin(p.x * 13. - p.y * 6. - 6.2832 * u * 4.); }
vec3 fondo(vec2 p, float u) {
  float h = tela(p, u), e = .004; vec2 dh = vec2(tela(p + vec2(e, 0.), u) - h, tela(p + vec2(0., e), u) - h) / e; vec3 n = normalize(vec3(-dh * 1.35, 1.)); vec2 q = giro(-.13) * (p + dh * .055 + vec2(0., h)) * 5.4; vec2 c2 = floor(q), f = abs(fract(q) - .5);
  float negro = mod(c2.x + c2.y, 2.), hilo = .90 + .10 * sin(q.x * 90.) * sin(q.y * 90.); vec3 L = normalize(vec3(-.5, .6, .75)); float dif = max(dot(n, L), 0.), spec = pow(max(dot(reflect(-L, n), vec3(0., 0., 1.)), 0.), 22.), contra = pow(1. - n.z, 1.2);
  vec3 base = negro > .5 ? vec3(.012, .013, .017) : vec3(.50, .50, .52); vec3 c = base * (pow(dif, 2.2) * 1.15 + .04) * hilo; c += A * max(dot(n, normalize(vec3(.95, .1, .22))), 0.) * .42 * (.35 + base) + B * max(dot(n, normalize(vec3(-.95, -.3, .22))), 0.) * .46 * (.35 + base); c += vec3(1.) * spec * .16 + A * contra * .3;
  return c * (.45 + .55 * smoothstep(1.1, .1, length(p)));
}`],
  chispas: ["Chispas", 5, `
vec3 fondo(vec2 p, float u) {
  // El fondo plano rozando el asfalto: chispas con peso, que caen y botan.
  float suelo = -.15; vec2 boca = vec2(.78, suelo + .015); float g0 = ruido(p * vec2(9., 60.)); vec3 c = vec3(.010, .011, .015); if (p.y < suelo) c += (vec3(.018) + A * .22 * exp(-length((p - boca) * vec2(1.1, 3.)) * 2.6)) * (.5 + g0);
  for (float i = 0.; i < 96.; i++) {
    float h = azar(i), h2 = azar(i + 50.), h3 = azar(i + 99.), t = fract(h + u * (2. + floor(h2 * 3.))), v = .55 + 2.1 * h3, sube = .10 + 1.35 * h2 * h2; vec2 o = boca + vec2(-v * t, sube * t - 1.15 * t * t); float vy = sube - 2.3 * t; if (o.y < suelo) { o.y = suelo + (suelo - o.y) * .34; vy = -vy * .34; }
    vec2 dir = normalize(vec2(-v, vy)), q = p - o; float a = dot(q, dir), l = abs(dot(q, vec2(-dir.y, dir.x))), largo = (.02 + .13 * h3) * (1. - .4 * t), k = clamp(-a / largo, 0., 1.), vida = pow(1. - t, 1.1) * smoothstep(0., .04, t);
    float cola = step(a, .002) * pow(1. - k, 1.6) * step(-a, largo); vec3 tinte = mix(vec3(1., .93, .80), h < .6 ? A : B, smoothstep(.04, .42, t)); float g = .0011 + .0013 * h3;
    c += (tinte * exp(-l / (g * 2.4)) * 1.1 + vec3(1.) * exp(-l * l / (g * g)) * .8) * cola * vida + tinte * vida * exp(-length(q) * 46.) * .34; if (p.y < suelo) c += tinte * vida * exp(-abs(p.x - o.x) * 34.) * exp(-(suelo - p.y) * 7.) * .06 * (.4 + g0);
  }
  c += A * .50 * exp(-length((p - boca) * vec2(1.0, 2.2)) * 5.2) * (.86 + .14 * sin(6.2832 * u * 11.)) + vec3(1., .9, .75) * .5 * exp(-length(p - boca) * 13.);
  for (float i = 0.; i < 14.; i++) { vec2 o = vec2(azar(i + 5.) * 1.8 - .9, azar(i + 8.) * .7 - .14) + .02 * vec2(cos(6.2832 * (u + azar(i))), sin(6.2832 * (u + azar(i)))); float r = .025 + .055 * azar(i + 2.), d = length(p - o); c += (mod(i, 2.) < .5 ? A : B) * (smoothstep(r, r * .9, d) * .035 + smoothstep(.006, 0., abs(d - r)) * .05); }
  return c;
}`],
  aurora: ["Aurora", 8, `
vec3 fondo(vec2 p, float u) {
  // Cortinas de luz que ondean sobre una sierra, con su reflejo en un lago.
  float agua = -.27; vec2 q = p; float refl = step(p.y, agua); if (refl > .5) { q.y = 2. * agua - p.y; q.x += .012 * sin(p.y * 130. + 6.2832 * u * 3.) * (1. + 4. * (agua - p.y)); }
  vec3 c = mix(vec3(.010, .020, .036), vec3(.003, .006, .014), smoothstep(-.3, .5, q.y)); vec2 g = vec2(cos(6.2832 * u), sin(6.2832 * u));
  vec2 e = q * 70., ce = floor(e); float h = azar2(ce); c += step(.972, h) * smoothstep(.34, 0., length(fract(e) - .5)) * (.55 + .45 * sin(6.2832 * (u * 2. + h * 90.))) * .8;
  for (float i = 0.; i < 4.; i++) {
    float x = q.x * (1.2 + .25 * i) + i * 1.9, base = -.16 + .085 * i + .085 * sin(x * 2.4 + 6.2832 * u + i * 1.7) + .20 * (nubes(vec2(x * 1.3, i * 4.) + g * .22) - .5), y = q.y - base;
    float rayo = .30 + 1.25 * pow(nubes(vec2(x * 7. + sin(y * 3. + i) * .5, i * 7.) + g * .30), 1.6), v = smoothstep(-.012, .022, y) * exp(-max(y, 0.) * (5.2 - .5 * i)); c += mix(A, B, smoothstep(.0, .34, y)) * v * rayo * (.80 - .12 * i);
  }
  float sierra = -.27 + .16 * nubes(vec2(q.x * 2.6 + 3., 1.)) * (.6 + .4 * sin(q.x * 3. + 1.)); if (q.y < sierra) c = vec3(.004, .006, .010) + mezcla(q) * .05 * smoothstep(sierra - .035, sierra, q.y);
  return refl > .5 ? c * .46 * exp((p.y - agua) * 1.6) : c;
}`],
  lluvia: ["Lluvia en el visor", 6, `
vec3 luces(vec2 p, float u) { vec3 c = vec3(.006, .008, .014) + mezcla(p) * .13 * exp(-abs(p.y + .04) * 4.); for (float i = 0.; i < 15.; i++) { vec2 o = vec2(azar(i) * 1.9 - .95 + .035 * sin(6.2832 * (u + azar(i + 3.))), -.05 + (azar(i + 7.) - .5) * .42); float r = .035 + .075 * azar(i + 11.), d = length(p - o); c += (mod(i, 3.) < 1. ? vec3(1., .93, .82) : mod(i, 2.) < .5 ? A : B) * (smoothstep(r, r * .82, d) * .52 + smoothstep(r * .2, 0., abs(d - r * .92)) * .16); } return c; }
vec3 fondo(vec2 p, float u) {
  // Boxes de noche, desenfocados tras un cristal con gotas: cada gota ve lo de detrás del revés.
  vec2 giro_ = vec2(0.); float brillo = 0., dentro = 0.;
  for (float k = 0.; k < 2.; k++) {
    float s = 8. + 7. * k; vec2 q = p * s + k * 13.7, c = floor(q); float h = azar2(c), h2 = azar2(c + 41.), vida = fract(h * 7. + u); vec2 o = c + .5 + (vec2(h, h2) - .5) * .36; float r = (.09 + .21 * h2 * h2) * smoothstep(0., .08, vida) * smoothstep(1., .82, vida) * step(.52, h); vec2 d = q - o; float l = length(d * vec2(1., .86)); if (l < r) { giro_ = d / r; dentro = 1.; brillo = smoothstep(.55, .0, length(d / r - vec2(-.35, .42))); }
  }
  for (float k = 0.; k < 2.; k++) {
    // Las que resbalan, con su rastro.
    float s = 6. + 4. * k, col = floor(p.x * s + k * 5.3), h = azar(col + k * 31.), t = fract(u * (1. + floor(h * 2.)) + h * 9.), y = .62 - 1.34 * t; vec2 d = vec2(p.x - (col + .5 + (h - .5) * .5 - k * 5.3) / s + .008 * sin(p.y * 24. + h * 9.), p.y - y); if (h < .35) continue; float r = .017 + .012 * h, l = length(d * vec2(1., .72)); if (l < r) { giro_ = d / r; dentro = 1.; brillo = smoothstep(.55, 0., length(d / r - vec2(-.35, .42))); }
    else if (d.y > 0. && d.y < .34 && abs(d.x) < r * .42) { giro_ = vec2(d.x / r, 0.) * 1.6; dentro = max(dentro, .55 * (1. - d.y / .34)); }
  }
  vec3 lejos = luces(p, u) * .82, gota = luces(p - giro_ * .30, u) * (1.25 - .75 * dot(giro_, giro_) * .8) + brillo * .55; return mix(lejos, gota, dentro);
}`],
  seda: ["Seda", 8, `
float pliegue(vec2 p, float u) { float f = 6.2832 * u; for (float i = 1.; i < 5.; i++) { p.x += .42 / i * sin(i * 1.7 * p.y + f + i * 1.3); p.y += .38 / i * cos(i * 1.5 * p.x - f + i * 2.1); } return sin(p.x * 1.9 + p.y * 1.3); }
vec3 fondo(vec2 p, float u) {
  // Una tela brillante con pliegues: el brillo sale de la inclinación de cada punto.
  vec2 q = p * 1.75, e = vec2(.006, 0.); float h = pliegue(q, u); vec3 n = normalize(vec3(-(pliegue(q + e.xy, u) - h) / e.x, -(pliegue(q + e.yx, u) - h) / e.x, 2.1)); vec3 l = normalize(vec3(-.5, .65, .75)), l2 = normalize(vec3(.8, -.4, .5));
  float dif = max(dot(n, l), 0.), s = pow(max(dot(reflect(-l, n), vec3(0., 0., 1.)), 0.), 26.), s2 = pow(max(dot(reflect(-l2, n), vec3(0., 0., 1.)), 0.), 12.); vec3 t = mix(A, B, smoothstep(-.9, .9, h)); return t * (.035 + .42 * dif * dif) + t * s2 * .30 + mix(t, vec3(1.), .55) * s * .75;
}`],
  laser: ["Láseres", 6, `
vec3 fondo(vec2 p, float u) {
  // Un escenario con humo: abanicos de láser que barren y se cruzan.
  vec2 g = vec2(cos(6.2832 * u), sin(6.2832 * u)); float humo = .35 + 1.1 * nubes(p * 2.6 + g * .35); vec3 c = mezcla(p) * .035 * humo;
  for (float k = 0.; k < 4.; k++) {
    vec2 o = vec2(k < 2. ? (k - .5) * 1.75 : (k - 2.5) * .7, k < 2. ? -.56 : .56); float cara = k < 2. ? 1. : -1.; vec3 t = mod(k, 2.) < .5 ? A : B;
    for (float i = 0.; i < 6.; i++) { float a = (k < 2. ? -(k - .5) * .85 : (k - 2.5) * .5) + (i - 2.5) * (.13 + .07 * sin(6.2832 * (u + k * .25))) + .38 * sin(6.2832 * (u * (1. + mod(k, 2.)) + k * .3)); vec2 d = vec2(sin(a), cos(a) * cara), q = p - o; float s = dot(q, d), l = abs(dot(q, vec2(d.y, -d.x))), w = .0012 + .0009 * s; if (s > 0.) c += (t * exp(-l / (w * 5.)) * .55 + vec3(1.) * exp(-l * l / (w * w * 2.)) * .55) * humo * exp(-s * .55); }
    c += (t + .3) * .012 / (length(p - o) + .02) * .55;
  }
  return c;
}`],
  ocaso: ["Ocaso retro", 4, `
vec3 fondo(vec2 p, float u) {
  // El sol a rayas y la rejilla que avanza, con montañas de alambre a los lados.
  float hor = -.06; vec3 c = mix(B * .22, vec3(.006, .005, .016), smoothstep(hor, .52, p.y));
  if (p.y > hor) {
    vec2 e = p * 60., ce = floor(e); float h = azar2(ce); c += step(.975, h) * smoothstep(.3, 0., length(fract(e) - .5)) * smoothstep(.05, .4, p.y) * (.5 + .5 * sin(6.2832 * (u + h * 60.))); vec2 s = p - vec2(0., .13); float d = length(s), y = (s.y + .24) / .48, raya = step(.5 - .46 * smoothstep(.62, .0, y), abs(fract(y * 9.) - .5) + step(.62, y)); c = mix(c, mix(A, mix(A, vec3(1., .95, .75), .65), smoothstep(.1, .95, y)) * 1.15, smoothstep(.242, .238, d) * raya); c += A * .34 * exp(-max(d - .23, 0.) * 7.);
    float m = hor + .30 * smoothstep(.26, .95, abs(p.x)) * (.45 + .9 * abs(fract(p.x * 2.3 + .3) - .5) + .45 * abs(fract(p.x * 5.1) - .5)); if (p.y < m) c = vec3(.007, .006, .016) + B * (.9 * smoothstep(.007, 0., m - p.y) + .10 * smoothstep(.12, 0., m - p.y));
  } else {
    float z = .16 / (hor - p.y + .0015), x = p.x * z * 3.; vec2 q = vec2(x, z * 2.2 + u * 6.), f = abs(fract(q) - .5), w = vec2(.012 + .010 * z, .016 + .030 * z); float lin = max(smoothstep(.5 - w.x * 2.2, .5, f.x), smoothstep(.5 - w.y * 2.2, .5, f.y)) ; c = vec3(.006, .005, .014) + mix(A, B, .85) * (lin * 1.25 * exp(-z * .22) + .05); c += A * .55 * exp(-abs(p.x) * 5.) * exp(-(hor - p.y) * 9.);
  }
  return c + (A * .6 + .3) * .5 * exp(-abs(p.y - hor) * 90.);
}`],
  llamas: ["Llamas", 6, `
vec3 fondo(vec2 p, float u) {
  // Fuego que sube desde abajo, más alto en los lados para dejar sitio al número. Con pavesas.
  float y = p.y + .5, x = p.x, s = 24. * u; float qx = x * 9. + (.6 + 2.2 * y) * (ruido24(vec2(x * 4. + 7., y * 5. - s)) - .5) * 2.;
  // Lenguas: cada una con su altura, finas arriba y anchas abajo.
  float n = ruido24(vec2(qx, y * 3.2 - s)) * .55 + ruido24(vec2(qx * 2.1 + 9., y * 7. - s * 2.)) * .30 + ruido24(vec2(qx * 4.3 + 3., y * 14. - s * 3.)) * .15; float alto_ = .40 + .40 * smoothstep(.15, .95, abs(x)), k = y / alto_, f = n * (1.35 - .25 * k) - k * .78 + .02; float a = smoothstep(.02, .30, f), b = smoothstep(.12, .55, f), d = smoothstep(.45, .95, f);
  vec3 c = vec3(.006, .005, .008) + mix(A, B, .45) * .42 * a * (1. - b) + A * 1.05 * b * (.55 + .6 * n) + vec3(1., .88, .62) * d * .75; c += A * .10 * exp(-y * 2.6);
  for (float i = 0.; i < 34.; i++) { float h = azar(i), h2 = azar(i + 40.), t = fract(h + u * (1. + floor(h2 * 2.))); vec2 o = vec2(h2 * 1.8 - .9 + .06 * sin(6.2832 * (t * 2. + h)), -.45 + t * 1.05); float l = length(p - o), r = .0016 + .0022 * azar(i + 9.); c += (A + .35) * (exp(-l * l / (r * r)) + .18 * exp(-l / (r * 4.))) * (1. - t) * smoothstep(0., .1, t); }
  return c;
}`],
  foto: ["Tu imagen", 8, ""]};

const FONDO_COMUN = `precision highp float; uniform vec2 R; uniform float U, K; uniform vec3 A, B; uniform vec4 M;
float azar(float n) { return fract(sin(n * 12.9898 + 4.1) * 43758.5453); }
float azar2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ruido(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(azar2(i), azar2(i + vec2(1., 0.)), f.x), mix(azar2(i + vec2(0., 1.)), azar2(i + vec2(1., 1.)), f.x), f.y); }
float ruido24(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); float a = mod(i.y, 24.), b = mod(i.y + 1., 24.); return mix(mix(azar2(vec2(i.x, a)), azar2(vec2(i.x + 1., a)), f.x), mix(azar2(vec2(i.x, b)), azar2(vec2(i.x + 1., b)), f.x), f.y); }
float nubes(vec2 p) { float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a * ruido(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= .5; } return s; }
mat2 giro(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec3 mezcla(vec2 p) { return mix(A, B, smoothstep(-.7, .7, p.x)); }
`;
const FONDO_FINAL = `
void main() {
  vec2 p = (gl_FragCoord.xy - .5 * R) / R.y; vec3 c = max(fondo(p, U), 0.);
  c *= 1. - .30 * dot(p * vec2(.75, 1.), p * vec2(.75, 1.));            // viñeta
  c = 1. - exp(-c * 1.55 * K); c = pow(c, vec3(.88));                        // luces que no se queman
  c += (azar2(gl_FragCoord.xy + floor(U * 40.) * 17.) - .5) * .022;      // grano de cámara: quita las bandas de los degradados
  gl_FragColor = vec4(c, 1.);
}`;

/** Un lienzo que dibuja un fondo en el instante que se le pida. */
class FondoVivo {
  constructor(ancho, alto) {
    this.lienzo = document.createElement("canvas"); this.lienzo.width = ancho; this.lienzo.height = alto; this.hechos = {};
    const g = this.g = this.lienzo.getContext("webgl", {antialias: false, preserveDrawingBuffer: true, alpha: false}); if (!g) return;
    const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  }
  programa(cual) {
    if (this.hechos[cual]) return this.hechos[cual]; const g = this.g, p = g.createProgram(), pieza = (tipo, t) => { const s = g.createShader(tipo); g.shaderSource(s, t); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw Error(cual + ": " + g.getShaderInfoLog(s)); g.attachShader(p, s); };
    pieza(g.VERTEX_SHADER, "attribute vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }"); pieza(g.FRAGMENT_SHADER, FONDO_COMUN + FONDOS_LUZ[cual][2] + FONDO_FINAL); g.bindAttribLocation(p, 0, "a"); g.linkProgram(p);
    return this.hechos[cual] = {p, R: g.getUniformLocation(p, "R"), U: g.getUniformLocation(p, "U"), A: g.getUniformLocation(p, "A"), B: g.getUniformLocation(p, "B"), K: g.getUniformLocation(p, "K"), M: g.getUniformLocation(p, "M")};
  }
  dibujar(cual, u, a, b, brillo = 1, mas = [1, 1, 1, 0]) {
    const g = this.g; if (!g) return; const x = this.programa(cual), rgb = c => { const v = [1, 3, 5].map(i => Math.pow(parseInt(c.slice(i, i + 2), 16) / 255, 1.35)), m = Math.max(...v, .04); return v.map(y => y * Math.min(1.6, Math.max(1, .62 / m))); };
    g.viewport(0, 0, this.lienzo.width, this.lienzo.height); g.useProgram(x.p); g.uniform2f(x.R, this.lienzo.width, this.lienzo.height); g.uniform1f(x.U, u); g.uniform1f(x.K, brillo); g.uniform4fv(x.M, mas); g.uniform3fv(x.A, rgb(a)); g.uniform3fv(x.B, rgb(b)); g.drawArrays(g.TRIANGLES, 0, 3);
  }
}
