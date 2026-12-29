// Los datos en directo, dibujados: ruedas que se tiñen y se desinflan, un depósito con su nivel, termómetros, cuentavueltas. El color va siempre con su palabra.
const Medidores = (() => {
  const TONO = {fria: "#4aa8ff", baja: "#4aa8ff", bien: "#3ecf6b", ojo: "#ffb000", alta: "#ffb000", mal: "#ff5a4d", pierde: "#ff5a4d", "": "#6b7785"}, HUECO = "#28313c";
  const DICE = {baja: "Baja", bien: "Bien", alta: "Alta", pierde: "Pierde aire", fria: "Fría", ojo: "Caliente", mal: "Demasiado caliente"}, RUEDA = ["Delantera izq.", "Delantera der.", "Trasera izq.", "Trasera der."];
  const tono = t => TONO[t] || TONO[""], num = (x, n = 0) => x === null || x === undefined ? "–" : coma(+x, n), pon = (e, k, v) => { if (e[k + "_"] !== v) { e[k + "_"] = v; e.setAttribute(k, v); } }, dice = (e, t) => { t = String(t); if (e.textContent !== t) e.textContent = t; };
  const texto = (x, y, clase, t = "", mas = {}) => { const e = svg("text", {x, y, class: clase, "text-anchor": "middle", ...mas}); e.textContent = t; return e; }, polar = (cx, cy, r, g) => [cx + r * Math.sin(g * Math.PI / 180), cy - r * Math.cos(g * Math.PI / 180)];
  const arco = (cx, cy, r, a, b) => { const [x, y] = polar(cx, cy, r, a), [u, v] = polar(cx, cy, r, b); return `M${x.toFixed(2)} ${y.toFixed(2)}A${r} ${r} 0 ${b - a > 180 ? 1 : 0} 1 ${u.toFixed(2)} ${v.toFixed(2)}`; };

  /** Una goma vista de lado. aire: 0 bien; negativo, floja y aplastada contra el suelo; positivo, hinchada. */
  function goma(aire) {
    const R = 62 + (aire > 0 ? 3 : 0), suelo = aire < 0 ? R - 5 - 9 * Math.min(2, -aire) : R, ancho = Math.sqrt(R * R - suelo * suelo), tripa = aire < 0 ? 7 * Math.min(2, -aire) : 0;
    return aire < 0 ? `M${-ancho - tripa} ${suelo}C${-R - tripa} ${suelo * .55} ${-R} ${R * .2} ${-R} 0A${R} ${R} 0 0 1 ${R} 0C${R} ${R * .2} ${R + tripa} ${suelo * .55} ${ancho + tripa} ${suelo}Z` : `M${-R} 0A${R} ${R} 0 0 1 ${R} 0A${R} ${R} 0 0 1 ${-R} 0Z`;
  }
  /** Una rueda entera: la goma por su presión, el disco por su calor, la banda por zonas y lo que le queda. */
  function rueda(i) {
    const caja = el("div", null, "mRueda"), s = svg("svg", {viewBox: "-76 -72 152 140", role: "img"}), sombra = svg("ellipse", {cx: 0, cy: 64, rx: 46, ry: 3.5, fill: "#000", opacity: .45}), G = svg("path", {d: goma(0), class: "mTinta"}), disco = svg("circle", {r: 37, fill: "none", "stroke-width": 5, class: "mTinta"});
    const valor = texto(0, 6, "mValor"), unidad = texto(0, 22, "mUnidad"), pie = el("div", null, "mPie"), estado = el("b"), banda = el("div", null, "mBanda"), zonas = [0, 1, 2].map(() => el("i")), grados = el("span"), vida = el("div", null, "mVida"), lleno = el("i"), queda = el("span"), freno = el("span", null, "mFreno");
    const todo = svg("g", {class: "mAsienta"}); todo.append(G, svg("circle", {r: 44, fill: "#0b0e12"}), disco, svg("circle", {r: 33, fill: "#1c232c"}), valor, unidad); s.append(sombra, todo); banda.append(...(i % 2 ? zonas : [...zonas].reverse())); vida.append(lleno);
    const filaT = el("div", null, "mFila"), filaV = el("div", null, "mFila"); filaT.append(el("small", "Goma"), banda, grados); filaV.append(el("small", "Le queda"), vida, queda); pie.append(estado, filaT, filaV, freno); caja.append(el("div", RUEDA[i], "nota"), s, pie);
    return {caja, poner(r) {
      const como = r.como || r.tono, aire = {baja: -.7, pierde: -2, alta: 1}[r.como] || 0; pon(G, "d", goma(aire)); todo.style.transform = `translateY(${aire < 0 ? 5 + 9 * Math.min(2, -aire) : 0}px)`; pon(G, "fill", tono(como)); pon(disco, "stroke", r.freno ? tono(r.tono_freno) : HUECO);
      dice(valor, r.presion ? num(r.presion, r.unidad === "bar" ? 2 : r.unidad === "kPa" ? 0 : 1) : r.temp ? r.temp + "°" : "–"); dice(unidad, r.presion ? r.unidad : ""); dice(estado, T(r.como ? `Presión: ${DICE[r.como].toLowerCase()}` : r.tono ? `Goma: ${DICE[r.tono].toLowerCase()}` : " ")); estado.style.color = como ? tono(como) : "";
      zonas.forEach((z, k) => { z.style.background = tono(r.zonas ? r.zonas[k].tono : r.tono); z.title = r.zonas ? r.zonas[k].t + "°" : ""; }); filaT.hidden = !r.temp; dice(grados, r.temp ? r.temp + "°" : ""); filaV.hidden = !r.goma; llenar(lleno, (r.goma || 0) / 100); lleno.style.background = r.goma < 30 ? TONO.mal : r.goma < 60 ? TONO.ojo : TONO.bien; dice(queda, r.goma ? r.goma + " %" : "");
      dice(freno, r.freno ? `${T("Freno")} ${r.freno}°` : ""); freno.style.setProperty("--t", tono(r.tono_freno)); s.setAttribute("aria-label", `${T(RUEDA[i])}: ${r.presion || "–"} ${r.unidad}, ${T(DICE[r.como] || "")}`);
    }};
  }

  /** El depósito: líquido que baja, una raya por vuelta y la marca de lo que hace falta para acabar. */
  function deposito() {
    const caja = el("div", null, "mTanque"), s = svg("svg", {viewBox: "0 0 170 216", role: "img"}), id = "tq" + Math.random().toString(36).slice(2, 8), D = "M34 34H104L118 20H140V44L150 54V196Q150 208 138 208H22Q10 208 10 196V58Q10 34 34 34Z", recorte = svg("clipPath", {id}), liquido = svg("g", {class: "mLiquido"}), rayas = svg("g"), meta = svg("g", {class: "mMeta"});
    recorte.append(svg("path", {d: D})); const dentro = svg("g", {"clip-path": `url(#${id})`}), onda = (f, o) => svg("path", {d: `M-170 0${Array.from({length: 8}, (_, k) => `q21.25 ${k % 2 ? 7 : -7} 42.5 0`).join("")}V240H-170Z`, class: "mOnda " + f, opacity: o}); const o1 = onda("a", .55), o2 = onda("b", 1); liquido.append(o1, o2); dentro.append(svg("rect", {width: 170, height: 216, fill: "#0b0e12"}), liquido, rayas);
    meta.append(svg("path", {d: "M4 0H156", stroke: "#fff", "stroke-width": 2, "stroke-dasharray": "6 5"}), svg("path", {d: "M156 -7V7M156 -7H168V1H156M162 -7V1M156 -3H168", stroke: "#fff", "stroke-width": 1.4, fill: "none"}));
    const valor = texto(80, 132, "mLitros"), de = texto(80, 152, "mUnidad claro"); s.append(recorte, dentro, svg("path", {d: D, fill: "none", stroke: "#465364", "stroke-width": 4, "stroke-linejoin": "round"}), svg("rect", {x: 114, y: 8, width: 30, height: 12, rx: 3, fill: "#465364"}), meta, valor, de);
    const lado = el("div", null, "mTanqueLado"), da = el("div", null, "medio"), daNota = el("div", null, "nota"), falta = el("p"), gasto = el("p", null, "nota"), pila = el("div", null, "mPila"), pilaL = el("i"), pilaT = el("p", null, "nota"); pila.append(pilaL); lado.append(da, daNota, falta, gasto, pila, pilaT); caja.append(s, lado); let marcas = "";
    return {caja, poner(f) {
      const hay = !!f; caja.classList.toggle("vacio", !hay); const cabe = f?.cabe || Math.max(f?.hay || 0, 1), Y = q => 206 - 170 * Math.max(0, Math.min(1, q / cabe)); liquido.style.transform = `translateY(${Y(f?.hay || 0)}px)`; const c = tono(f?.tono || (hay ? "bien" : "")); pon(o1, "fill", c); pon(o2, "fill", c); s.classList.toggle("poco", f?.tono === "mal");
      dice(valor, num(f?.hay, 1)); dice(de, f?.cabe ? `/ ${num(f.cabe, 0)} ${f.unidad}` : f?.unidad || ""); const paso = f?.gasto ? f.gasto * (cabe / f.gasto > 24 ? 5 : 1) : 0, firma = [paso.toFixed(1), cabe].join(); if (firma !== marcas) { marcas = firma; rayas.replaceChildren(...(paso ? Array.from({length: Math.min(40, Math.floor(cabe / paso))}, (_, k) => svg("path", {d: `M10 ${Y((k + 1) * paso)}h${(k + 1) % 5 ? 12 : 20}`, stroke: "#fff", "stroke-width": 2, opacity: .55})) : [])); }
      const pide = f?.pide; meta.style.display = pide > 0 && pide <= cabe ? "" : "none"; if (pide) meta.style.transform = `translateY(${Y(pide)}px)`; s.setAttribute("aria-label", T(hay ? `Gasolina: ${num(f.hay, 1)} de ${num(f.cabe, 0)}` : "Este juego no da la gasolina."));
      dice(da, f?.vueltas ? num(f.vueltas, 1) : "–"); dice(daNota, T(!hay ? "Este juego no da la gasolina." : f.vueltas ? "vueltas puedes dar" : "Da una vuelta y te digo para cuántas da")); const sobra = pide ? f.hay - pide : null; falta.className = sobra === null ? "" : sobra < 0 ? "aviso" : "ok"; dice(falta, sobra === null ? "" : T(sobra < 0 ? `Te faltan ${num(-sobra, 1)} ${f.unidad} para acabar` : `Llegas. Sobran ${num(sobra, 1)} ${f.unidad}`)); dice(gasto, f?.gasto ? T(`Gastas ${num(f.gasto, 2)} por vuelta`) : "");
      const e = f?.energia; pila.hidden = pilaT.hidden = e === null || e === undefined; if (!pila.hidden) { llenar(pilaL, e / 100); pilaL.style.background = e < 10 ? TONO.mal : e < 25 ? TONO.ojo : TONO.fria; dice(pilaT, T(`Energía virtual: ${e} %`)); }
    }};
  }

  /** Cuentavueltas con la marcha y la velocidad dentro. */
  function cuentavueltas() {
    const s = svg("svg", {viewBox: "0 0 240 200", role: "img", class: "mCuenta"}), A = -120, B = 120, via = (a, b, c, w = 15) => svg("path", {d: arco(120, 118, 96, a, b), fill: "none", stroke: c, "stroke-width": w, "stroke-linecap": "butt"}), L = 2 * Math.PI * 96 * 240 / 360, lleno = via(A, B, TONO.bien); pon(lleno, "stroke-dasharray", `${L} 999`); lleno.setAttribute("class", "mGiro");
    const zona = A + 240 * .93; s.append(via(A, B, HUECO), via(zona, B, "#5a2622"), lleno); for (let k = 0; k <= 10; k++) { const [x, y] = polar(120, 118, 84, A + 24 * k), [u, v] = polar(120, 118, 78, A + 24 * k); s.append(svg("path", {d: `M${x} ${y}L${u} ${v}`, stroke: k > 9 ? TONO.mal : "#6b7785", "stroke-width": 2})); }
    const marcha = texto(120, 134, "mMarcha"), v = texto(120, 172, "mVelo"), u = texto(120, 189, "mUnidad"); s.append(marcha, v, u);
    return {caja: s, poner(m) { const p = m.tope ? Math.max(0, Math.min(1, m.rpm / m.tope)) : 0; lleno.style.strokeDashoffset = L * (1 - p); pon(lleno, "stroke", p > .95 ? TONO.mal : p > .85 ? TONO.ojo : TONO.bien); s.classList.toggle("cambia", p > .97); dice(marcha, m.marcha); dice(v, m.velocidad); dice(u, m.unidad); s.setAttribute("aria-label", `${T("Marcha")} ${m.marcha}, ${m.velocidad} ${m.unidad}`); }};
  }
  /** Los pedales, de pie, y el volante que gira. */
  function mandos() {
    const caja = el("div", null, "mMandos"), P = [["Freno", TONO.mal, 1], ["Gas", TONO.bien, 0]].map(([n, c, k]) => { const f = el("div", null, "mPedal"), b = el("div"), i = el("i"), v = el("b"); i.style.background = c; b.append(i); f.append(v, b, el("small", n)); caja.append(f); return [i, v, k]; });
    const hueco = el("div", null, "mVolante"), s = svg("svg", {viewBox: "-52 -52 104 104", "aria-hidden": "true"}), g = svg("g", {class: "mGira"}); g.append(svg("path", {d: "M-40 -22Q-36 -36 -20 -36H20Q36 -36 40 -22L44 10Q44 34 28 36H20Q16 24 0 24T-20 36H-28Q-44 34 -44 10Z", fill: "none", stroke: "#8e9aa8", "stroke-width": 7, "stroke-linejoin": "round"}), svg("rect", {x: -20, y: -20, width: 40, height: 30, rx: 6, fill: "#28313c"}), svg("path", {d: "M-42 -4H-20M42 -4H20", stroke: "#8e9aa8", "stroke-width": 6}), svg("rect", {x: -3, y: -40, width: 6, height: 9, fill: TONO.ojo})); s.append(g); hueco.append(s, el("small", "Volante")); caja.append(hueco);
    return {caja, poner(p, giro) { P.forEach(([i, v, k]) => { const x = Math.max(0, Math.min(100, k ? p[1] : p[0])); i.style.transform = `scaleY(${x / 100})`; dice(v, x); }); hueco.hidden = giro === null; if (giro !== null) g.style.transform = `rotate(${(giro * 110).toFixed(1)}deg)`; }};
  }
  /** Un termómetro con su franja buena marcada. pasos: dónde empieza cada color. */
  function termometro(nombre, minimo, maximo, pasos) {
    const caja = el("div", null, "mTermo"), s = svg("svg", {viewBox: "0 0 60 150", "aria-hidden": "true"}), Y = t => 112 - 96 * Math.max(0, Math.min(1, (t - minimo) / (maximo - minimo))), tubo = svg("rect", {x: 23, width: 14, class: "mTinta"}), bola = svg("circle", {cx: 30, cy: 124, r: 13, class: "mTinta"});
    s.append(svg("path", {d: "M20 112V20A10 10 0 0 1 40 20V112A17 17 0 1 1 20 112Z", fill: "#0b0e12", stroke: "#465364", "stroke-width": 3})); pasos.forEach(([a, b, c]) => s.append(svg("path", {d: `M48 ${Y(b)}V${Y(a) - 1.5}`, stroke: tono(c), "stroke-width": 5}))); s.append(tubo, bola); const v = el("b"), e = el("small"); caja.append(s, v, el("span", nombre), e);
    return {caja, poner(t, c, solo) { caja.hidden = t === null || t === undefined; if (caja.hidden) return; const y = Y(t); tubo.style.y = y + "px"; tubo.style.height = 118 - y + "px"; const k = c ? tono(c) : solo || TONO[""]; pon(tubo, "fill", k); pon(bola, "fill", k); dice(v, t + "°"); dice(e, T(DICE[c] === "Fría" ? "Frío" : DICE[c] || "")); e.style.color = k; }};
  }
  /** Las fuerzas: hacia dónde te empuja el coche. */
  function fuerzas() {
    const s = svg("svg", {viewBox: "-70 -70 140 140", role: "img", class: "mFuerzas"}); [60, 40, 20].forEach((r, i) => s.append(svg("circle", {r, fill: i ? "none" : "#0b0e12", stroke: HUECO, "stroke-width": 1.5}))); s.append(svg("path", {d: "M-60 0H60M0 -60V60", stroke: HUECO, "stroke-width": 1.5}), texto(47, -4, "mUnidad", "2"), texto(27, -4, "mUnidad", "1")); const cola = svg("polyline", {fill: "none", stroke: TONO.ojo, "stroke-width": 2, opacity: .45, "stroke-linejoin": "round"}), p = svg("circle", {r: 7, fill: TONO.ojo}); s.append(cola, p); const l = [];
    return {caja: s, poner(g) { const x = Math.max(-60, Math.min(60, g[0] / 9.81 * 20)), y = Math.max(-60, Math.min(60, g[1] / 9.81 * 20)); l.push(`${x.toFixed(1)},${y.toFixed(1)}`); if (l.length > 14) l.shift(); cola.setAttribute("points", l.join(" ")); p.setAttribute("cx", x); p.setAttribute("cy", y); s.setAttribute("aria-label", `${num(Math.hypot(...g) / 9.81, 1)} G`); return Math.hypot(...g) / 9.81; }};
  }
  /** El coche desde arriba: por dónde ha recibido y si llevas a alguien al lado. */
  function coche() {
    const s = svg("svg", {viewBox: "0 0 150 300", role: "img", class: "mCoche"});
    // Un GT: morro ancho, cabina estrecha, aletas y alerón. Cada zona, una pieza que se tiñe.
    const Z = {delante: "M38 46Q42 24 75 20Q108 24 112 46L110 92Q92 82 75 82Q58 82 40 92Z", izquierda: "M39 96Q50 89 56 90L50 128V186L56 222Q46 226 36 222Q41 196 40 160Q41 124 36 100Z", derecha: "M111 96Q100 89 94 90L100 128V186L94 222Q104 226 114 222Q109 196 110 160Q109 124 114 100Z", centro: "M61 122Q75 116 89 122L92 178Q75 186 58 178Z", detras: "M36 227Q56 230 60 218Q75 224 90 218Q94 230 114 227L111 262Q75 272 39 262Z"};
    const P = Object.fromEntries(Object.entries(Z).map(([k, d]) => [k, svg("path", {d, "stroke-width": 1.5, stroke: "#6b7785", "stroke-linejoin": "round", class: "mTinta"})])), cristal = d => svg("path", {d, fill: "#0b0e12", stroke: "#465364", "stroke-width": 1.5, "stroke-linejoin": "round"});
    [[24, 50], [113, 50], [23, 218], [114, 218]].forEach(([x, y]) => s.append(svg("rect", {x, y, width: 13, height: 38, rx: 4, fill: "#0b0e12", stroke: "#6b7785", "stroke-width": 1.5})));
    s.append(svg("path", {d: "M34 38Q42 16 75 13Q108 16 116 38L112 42Q104 22 75 19Q46 22 38 42Z", fill: "#28313c", stroke: "#6b7785", "stroke-width": 1.2}), ...Object.values(P), cristal("M59 91Q75 85 91 91L89 117Q75 111 61 117Z"), cristal("M58 183Q75 191 92 183L89 213Q75 219 61 213Z"), cristal("M56 98L59 120L56 180L53 184V130Z"), cristal("M94 98L91 120L94 180L97 184V130Z"), svg("path", {d: "M38 106L28 101L30 97L40 101ZM112 106L122 101L120 97L110 101Z", fill: "#6b7785"}), svg("path", {d: "M32 268H118V280H32Z", fill: "#28313c", stroke: "#6b7785", "stroke-width": 1.5}), svg("path", {d: "M44 40Q49 31 58 29M106 40Q101 31 92 29", fill: "none", stroke: "#eef2f6", "stroke-width": 3, "stroke-linecap": "round"}), svg("path", {d: "M43 260L58 263M107 260L92 263", stroke: TONO.mal, "stroke-width": 3.5, "stroke-linecap": "round"}));
    const lados = [12, 138].map(x => { const e = svg("path", {d: x < 75 ? "M14 100Q4 155 14 208" : "M136 100Q146 155 136 208", fill: "none", stroke: TONO.mal, "stroke-width": 7, "stroke-linecap": "round", class: "mLado"}); s.append(e); return e; });
    return {caja: s, poner(d, l) { const hay = d && typeof d === "object"; for (const k in P) { const v = hay ? +d[k] || 0 : 0; pon(P[k], "fill", v > 40 ? TONO.mal : v >= 5 ? TONO.ojo : v > 0 ? "#a08a4c" : "#39434f"); } lados.forEach((e, i) => { e.style.opacity = l[i] ? 1 : 0; }); s.setAttribute("aria-label", T("El coche visto desde arriba")); }};
  }
  return {rueda, deposito, cuentavueltas, mandos, termometro, fuerzas, coche, tono, TONO, num, dice};
})();

// --- la pestaña ----------------------------------------------------------------------------------------
const Directo = {hecho: null, vivo: false, todo: false};
const BANDERA = {Yellow: ["Amarilla", "#ffd400"], Blue: ["Azul", "#2f7dff"], Black: ["Negra", "#000"], White: ["Blanca", "#f4f6f8"], Green: ["Verde", "#2fbf5b"], Orange: ["Naranja", "#ff8a00"], Checkered: ["A cuadros", "repeating-conic-gradient(#fff 0 25%,#111 0 50%) 0/14px 14px"], Red: ["Roja", "#e3261b"]};
function montarDirecto() {
  if (Directo.hecho) return Directo.hecho; const M = Medidores, d = Directo.hecho = {ruedas: [0, 1, 2, 3].map(M.rueda), tanque: M.deposito(), giro: M.cuentavueltas(), mandos: M.mandos(), g: M.fuerzas(), coche: M.coche(), agua: M.termometro("Agua", 30, 130, [[30, 60, "fria"], [60, 105, "bien"], [105, 113, "ojo"], [113, 130, "mal"]]), aceite: M.termometro("Aceite", 30, 155, [[30, 60, "fria"], [60, 125, "bien"], [125, 138, "ojo"], [138, 155, "mal"]]), aire: M.termometro("Aire", -5, 60, []), asfalto: M.termometro("Asfalto", -5, 60, [])};
  $("dirCuenta").append(d.giro.caja, d.mandos.caja); $("dirRuedas").append(d.ruedas[0].caja, d.coche.caja, d.ruedas[1].caja, d.ruedas[2].caja, d.ruedas[3].caja); $("dirTanque").append(d.tanque.caja); $("dirMotor").append(d.agua.caja, d.aceite.caja); $("dirPista").append(d.aire.caja, d.asfalto.caja); $("dirG").prepend(d.g.caja); return d;
}
const listaDeDanos = d => d === null || d === undefined ? "Este juego no da los daños." : (l => l.length ? l.join(" · ") : "Sin daños")(Object.entries(d).filter(([, v]) => v).map(([k, v]) => `${T({delante: "Delante", detras: "Detrás", izquierda: "Izquierda", derecha: "Derecha", centro: "Centro", motor: "Motor", aerodinamica: "Aerodinámica", frenos: "Frenos", suspension: "Suspensión", transmision: "Transmisión", ruedas_perdidas: "Rueda perdida", ruedas_pinchadas: "Pinchazo", carroceria: "Carrocería"}[k] || k)}${typeof v === "number" ? `: ${T(v < 10 ? "leve" : v < 40 ? "medio" : "fuerte")}` : Array.isArray(v) ? `: ${v.map(x => T(x.replace("_", " "))).join(", ")}` : `: ${T(String(v))}`}`));
function pintarDirecto(v) {
  $("dirSin").hidden = !!v; $("dirTablero").hidden = $("dirMas").hidden = !v; if (!v) return; const d = montarDirecto(), M = Medidores;
  d.giro.poner(v.motor); d.mandos.poner(v.pedales, v.giro); v.ruedas.forEach((r, i) => d.ruedas[i].poner(r)); d.coche.poner(v.danos, v.lados); d.tanque.poner(v.gasolina); $("dirG").parentElement.hidden = !v.g; if (v.g) poner("dirGvalor", `${M.num(d.g.poner(v.g), 1)} G`);
  const sinJuicio = v.ruedas.some(r => r.presion) && !v.ruedas.some(r => r.como); poner("dirPresion", v.ruedas.some(r => r.presion) ? sinJuicio ? "El color de la goma es su temperatura: este juego no da con qué saber si la presión es buena. Si una rueda pierde aire, se pone roja." : "El color de la goma es su presión: azul, baja; verde, bien; ámbar, alta; rojo, pierde aire." : "Este juego no da la presión: el color es la temperatura."); poner("dirDanos", listaDeDanos(v.danos));
  d.agua.poner(v.motor.agua, v.motor.tono_agua); d.aceite.poner(v.motor.aceite, v.motor.tono_aceite); $("dirMotorCaja").hidden = v.motor.agua === null && v.motor.aceite === null; d.aire.poner(v.pista.aire, "", "#4aa8ff"); d.asfalto.poner(v.pista.asfalto, "", "#ffb000"); $("dirPistaCaja").hidden = v.pista.aire === null && v.pista.asfalto === null && !v.pista.bandera;
  const b = BANDERA[v.pista.bandera]; $("dirBandera").hidden = !b; if (b) { $("dirBandera").firstChild.style.background = b[1]; Medidores.dice($("dirBandera").lastChild, T(b[0])); }
  const a = v.ayudas; for (const [id, k, act] of [["dirTc", a.tc, a.tc_actua], ["dirAbs", a.abs, a.abs_actua]]) { $(id).hidden = k === null; M.dice($(id).lastElementChild, k === null ? "" : k > 0 ? Math.round(k) : T("No")); $(id).classList.toggle("actua", !!act); } $("dirLimitador").hidden = !a.limitador;
  $("dirReparto").hidden = !a.reparto; if (a.reparto) { $("dirRepartoBarra").style.setProperty("--p", a.reparto + "%"); poner("dirDelante", `${M.num(a.reparto, 1)} %`); poner("dirDetras", `${M.num(100 - a.reparto, 1)} %`); } $("dirAyudasCaja").hidden = a.tc === null && a.abs === null && !a.reparto;
  if ($("dirMas").open) cambio("dirMasLista", [v.mas, IDIOMA], c => c.replaceChildren(...Object.entries(v.mas).map(([k, x]) => { const f = el("div", null, "par"); f.append(el("span", k), el("b", T(String(x)))); return f; })));
}
/** Doce veces por segundo, y solo con la pestaña delante. */
async function seguirDirecto() {
  if (Directo.vivo) return; Directo.vivo = true;
  try { while (pestana === "telemetria") { const t = performance.now(); if (!document.hidden) { const r = await fetch("/api/directo", {headers: {"X-Token": TOKEN}, signal: AbortSignal.timeout(4000)}); if (r.ok) pintarDirecto(await r.json()); } await new Promise(o => setTimeout(o, Math.max(20, 80 - (performance.now() - t)))); } }
  catch (e) { /* el motor se ha parado: lo avisa el resto de la pantalla */ } finally { Directo.vivo = false; }
}
