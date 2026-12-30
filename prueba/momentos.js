// Clips: qué programa graba, con qué tecla y en qué momentos se guarda solo.
const PASOS_CLIP = {
  propio: "No hay que instalar ni activar nada. Mientras corres, el programa lleva en la memoria el último minuto de la pantalla del juego, con su sonido. Al disco solo va lo que se guarda: queda en tu carpeta Vídeos, dentro de «Spotter IA».",
  nvidia: "En la app de NVIDIA, activa la repetición instantánea (Alt+Z) y pon su duración en 1 minuto.",
  amd: "En AMD Software, activa la repetición instantánea y pon su duración en 1 minuto. Comprueba allí que la tecla sea esta.",
  windows: "Ya viene con Windows, no hay que instalar nada. Ábrelo aquí abajo, activa «Grabar lo que ha ocurrido» (en Windows 10, «Grabar en segundo plano») y pon 1 minuto.",
  otro: "Pon la combinación que use tu programa para guardar la repetición. Vale la de OBS, por ejemplo."};
function pintarMomentos(m) {
  if ($("clipPrograma") !== document.activeElement) $("clipPrograma").value = m.programa;
  if ($("clipTecla") !== document.activeElement) $("clipTecla").value = m.tecla || m.de_serie;
  poner("clipConsejo", m.programa !== "no" ? " " : "Lo más fácil es «Spotter IA»: graba él solo, sin instalar nada.");
  const p = m.propia, mio = m.programa === "propio"; $("clipTeclaCaja").hidden = mio; $("clipEstado").hidden = !mio;
  if (mio) { poner("clipEstado", p.error ? p.error : p.negro ? "Solo veo la pantalla en negro. Pon el juego en ventana sin bordes." : p.graba ? `Grabando: tengo los últimos ${p.tiene} segundos (${p.medida}).` : "Se enciende solo al salir a pista."); $("clipEstado").className = p.error || p.negro ? "aviso" : p.graba ? "ok" : "nota"; }
  $("clipAbrir").hidden = m.programa !== "windows"; $("clipMas").hidden = m.programa === "no"; poner("clipPasos", PASOS_CLIP[m.programa] || " ");
  cambio("clipCuando", m.cuando, c => c.replaceChildren(...Object.entries(m.todas).map(([k, n]) => { const l = el("label", null, "marca"), i = document.createElement("input"); i.type = "checkbox"; i.checked = m.cuando.includes(k);
    i.onchange = () => mandarClip({cuando: Object.keys(m.todas).filter(x => x === k ? i.checked : m.cuando.includes(x))}); l.append(i, el("span", n)); return l; })));
  if (m.error || m.aviso) { poner("clipMensaje", m.error || m.aviso); $("clipMensaje").className = m.error || m.aviso.startsWith("No veo") ? "aviso" : m.aviso.startsWith("Vídeo") ? "ok" : "nota"; }
  $("clipVer").hidden = !m.video;
}
async function mandarClip(datos, bien) {
  const r = await enviar("/api/revision", {que: "clips", ...datos}), x = await r.json().catch(() => ({})); poner("clipMensaje", x.error || bien || " "); $("clipMensaje").className = x.error ? "aviso" : "nota";
}
addEventListener("DOMContentLoaded", () => {
  $("clipPrograma").onchange = e => { mandarClip({programa: e.target.value}); e.target.blur(); };
  $("clipTecla").onchange = e => { mandarClip({tecla: e.target.value}); e.target.blur(); }; $("clipTecla").onkeydown = e => e.key === "Enter" && e.target.blur();
  $("clipAbrir").onclick = () => enviar("/api/accion", {que: "enlace", cual: "capturas"});
  $("clipProbar").onclick = () => mandarClip({probar: true}, $("clipPrograma").value === "propio" ? "Guardando el vídeo..." : "Tecla pulsada. Espero a ver si aparece el vídeo..."); $("clipVer").onclick = () => mandarClip({ver: true});
});
