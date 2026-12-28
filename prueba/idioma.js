// Lo mismo que idioma.py, para la pantalla. El servidor pone antes IDIOMA, LENGUAS y TEXTOS: {español: traducción}.
const T = (() => {
  if (IDIOMA === "es") return s => s; const FRASE = /(?<=[.!?…])\s+(?=[¡¿«"“A-ZÁÉÍÓÚÑ0-9▲▼])/, NUM = "[\\d.,:+−-]+", huecos = /(\{\w+#?\})/, exactas = new Map(), patrones = [], hechas = new Map();
  for (const [de, a] of Object.entries(TEXTOS)) {
    if (!huecos.test(de) || de.includes("{equipo}")) { exactas.set(de, a); continue; } const trozos = de.split(huecos), fijos = trozos.filter(x => !huecos.test(x));
    patrones.push([fijos.join("").length + (de[0] === "{" ? 0 : 1e4), fijos.reduce((x, y) => y.length > x.length ? y : x, ""), new RegExp("^" + trozos.map(x => huecos.test(x) ? `(?<h${x.slice(1, -1).replace("#", "")}>${x.endsWith("#}") ? NUM : "[^]+?"})` : x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("") + "$"), a.replace(/#\}/g, "}")]);
  }
  patrones.sort((a, b) => b[0] - a[0]); const numeros = s => IDIOMA === "en" ? s.replace(/(?<=\d),(?=\d)/g, ".") : s, soloNum = new RegExp(`^${NUM}$`), medida = new RegExp(`^${NUM}\\s?(km/h|km|s|GB|MB|[%°])?$`), Y = {en: " and ", pt: " e ", fr: " et ", it: " e ", de: " und "}[IDIOMA];
  function entera(s, n, suelta) {
    if (exactas.has(s)) return exactas.get(s);
    for (const [, letras, re, a] of patrones) {
      if (!s.includes(letras)) continue; const m = re.exec(s); if (!m || !suelta && Object.values(m.groups).some(g => FRASE.test(g))) continue;
      const d = Object.fromEntries(Object.entries(m.groups).map(([k, g]) => [k.slice(1), soloNum.test(g) ? numeros(g) : buscar(g, n + 1)[0]])); return a.replace(/\{(\w+)\}/g, (h, k) => d[k] ?? h);
    }
    return null;
  }
  function buscar(s, n = 0) {
    const nucleo = s.trim(); if (medida.test(nucleo) || !/[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2}/.test(nucleo)) return [numeros(s), true]; const i = s.indexOf(nucleo), antes = s.slice(0, i), despues = s.slice(i + nucleo.length); let r = entera(nucleo, n, false);
    if (r === null && n < 5) {
      for (const sep of [FRASE, /\n/, / · /]) { const p = nucleo.split(sep); if (p.length > 1) { const cortes = nucleo.match(new RegExp(sep.source, "g")), h = p.map(x => buscar(x, n + 1)); if (h.some(x => x[1])) return [antes + h.map((x, k) => x[0] + (cortes[k] || "")).join("") + despues, h.every(x => x[1])]; } }
      r = entera(nucleo, n, true);
    }
    if (r === null && n < 5) for (const c of ["; ", ", ", " y "]) { const p = nucleo.split(c); if (p.length > 1) { const h = p.map(x => buscar(x, n + 1)); if (h.every(x => x[1])) return [antes + h.map(x => x[0]).join(c === " y " ? Y : c) + despues, true]; } }
    return r !== null ? [antes + r + despues, true] : [nucleo.length <= 14 ? numeros(s) : s, false];
  }
  const t = s => { if (typeof s !== "string" || !s) return s; let r = hechas.get(s); if (r === undefined) { if (hechas.size > 4000) hechas.clear(); const x = buscar(s); hechas.set(s, r = x[0]); if (!x[1]) t.faltan.add(s); } return r; };
  t.faltan = new Set(); return t;
})();
const LOCAL = {es: "es-ES", en: "en-GB", pt: "pt-BR", fr: "fr-FR", it: "it-IT", de: "de-DE"}[IDIOMA];
// Lo escrito en la página se cambia una vez, antes de que arranque nada.
function traducirPagina(raiz) {
  if (IDIOMA === "es") return; const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT); let n; while (n = w.nextNode()) if (n.nodeValue.trim() && !["SCRIPT", "STYLE"].includes(n.parentElement.tagName)) { const limpio = n.nodeValue.replace(/\s*\n\s*/g, " "); n.nodeValue = T(limpio); }
  raiz.querySelectorAll("[placeholder],[aria-label],[title]").forEach(e => ["placeholder", "aria-label", "title"].forEach(a => e.hasAttribute(a) && e.setAttribute(a, T(e.getAttribute(a)))));
}
document.documentElement.lang = IDIOMA; traducirPagina(document.body);
