// De la plantilla en plano a sus piezas. Sin nada de la página: solo cuentas sobre los puntos.
const Piezas = (() => {
  /** Une lo que se toca. entra(i): si ese punto cuenta. Escribe en m la etiqueta de cada punto y devuelve cuántas hay. */
  function juntar(L, m, cola, entra, ocho) {
    const total = L * L; let k = 0;
    for (let s = 0; s < total; s++) { if (m[s] || !entra(s)) continue; m[s] = ++k; let n = 0; cola[n++] = s;
      for (let q = 0; q < n; q++) { const i = cola[q], x = i % L, a = x > 0, b = x < L - 1, c = i >= L, d = i < total - L; let j;
        if (a && !m[j = i - 1] && entra(j)) { m[j] = k; cola[n++] = j; } if (b && !m[j = i + 1] && entra(j)) { m[j] = k; cola[n++] = j; } if (c && !m[j = i - L] && entra(j)) { m[j] = k; cola[n++] = j; } if (d && !m[j = i + L] && entra(j)) { m[j] = k; cola[n++] = j; }
        if (ocho) { if (a && c && !m[j = i - L - 1] && entra(j)) { m[j] = k; cola[n++] = j; } if (b && c && !m[j = i - L + 1] && entra(j)) { m[j] = k; cola[n++] = j; } if (a && d && !m[j = i + L - 1] && entra(j)) { m[j] = k; cola[n++] = j; } if (b && d && !m[j = i + L + 1] && entra(j)) { m[j] = k; cola[n++] = j; } } } }
    return k;
  }
  /** raya: cuánto de línea tiene cada punto (0 a 255). dentro: 255 si es carrocería, 0 si no; o null si la plantilla no lo dice.
   *  Cada pieza es una malla: sus líneas se tocan entre sí y nunca con las de al lado, aunque los márgenes de las dos sí se toquen. Por eso mandan las líneas,
   *  y la silueta solo sirve para rellenar hasta el borde. Devuelve la pieza de cada punto (0, el fondo) en un cuadro de N. */
  function separar(raya, dentro, L, N = L >> 1) {
    const T = L * L, TOPE = 60, CHICA = 40 * L / 2048, m = new Int32Array(T), hue = new Int32Array(T), cola = new Int32Array(T);
    const nl = juntar(L, m, cola, i => raya[i] > TOPE, true), nh = juntar(L, hue, cola, i => raya[i] <= TOPE, false), de = new Int32Array(nh + 1), mide = new Int32Array(nh + 1), largo = new Int32Array(nl + 1);
    for (let i = 0; i < T; i++) if (m[i]) largo[m[i]]++; else mide[hue[i]]++;
    // Los huecos de la malla son de su pieza. Los que tocan varias, el fondo.
    const mira = (h, l) => { if (h && l && largo[l] > CHICA) { if (!de[h]) de[h] = l; else if (de[h] !== l) de[h] = -1; } };
    for (let y = 0; y < L; y++) for (let x = 0; x < L; x++) { const i = y * L + x; if (x < L - 1) { mira(hue[i], m[i + 1]); mira(hue[i + 1], m[i]); } if (y < L - 1) { mira(hue[i], m[i + L]); mira(hue[i + L], m[i]); } }
    let n = 0; for (let i = 0; i < T; i++) { if (m[i]) { if (largo[m[i]] <= CHICA) m[i] = 0; } else { const h = hue[i]; if (de[h] > 0 && mide[h] < .05 * T) m[i] = de[h]; } if (m[i] && (!dentro || dentro[i] > 127)) cola[n++] = i; }
    // Y crece hasta el borde: por la silueta, o un pequeño margen si no se sabe.
    const paso = new Uint8Array(T), fin = dentro ? 60 : Math.max(2, L >> 10); for (let q = 0; q < n; q++) { const i = cola[q], p = paso[i]; if (p >= fin) continue; const x = i % L, va = j => { if (!m[j] && (!dentro || dentro[j] > 127)) { m[j] = m[i]; paso[j] = p + 1; cola[n++] = j; } }; if (x) va(i - 1); if (x < L - 1) va(i + 1); if (i >= L) va(i - L); if (i < T - L) va(i + L); }
    // Al tamaño pedido, y sin las motas.
    const K = L / N | 0, Q = [[K >> 1, K >> 1], [0, 0], [K - 1, 0], [0, K - 1], [K - 1, K - 1]], r = new Int32Array(N * N), cuenta = new Map(); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let v = 0; for (const [a, b] of Q) if ((v = m[(K * y + b) * L + K * x + a])) break; r[y * N + x] = v; if (v) cuenta.set(v, (cuenta.get(v) || 0) + 1); }
    const orden = new Map([...cuenta].filter(([, a]) => a >= 14).map(([v], k) => [v, k + 1])), mapa = new Uint16Array(N * N); for (let i = 0; i < r.length; i++) mapa[i] = orden.get(r[i]) || 0;
    return {mapa, cuantas: orden.size, N};
  }
  return {separar};
})();
if (typeof module !== "undefined") module.exports = Piezas;
