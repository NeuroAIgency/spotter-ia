// Clips: qué programa graba, con qué tecla y en qué momentos se guarda solo.
const PASOS_CLIP = {
  nvidia: "En la app de NVIDIA, activa la repetición instantánea (Alt+Z) y pon su duración en 1 minuto.",
  amd: "En AMD Software, activa la repetición instantánea y pon su duración en 1 minuto. Comprueba allí que la tecla sea esta.",
  windows: "Ya viene con Windows, no hay que instalar nada. Ábrelo aquí abajo, activa «Grabar lo que ha ocurrido» (en Windows 10, «Grabar en segundo plano») y pon 1 minuto.",
  otro: "Pon la combinación que use tu programa para guardar la repetición. Vale la de OBS, por ejemplo."};
function pintarMomentos(m) {
  if ($("clipPrograma") !== document.activeElement) $("clipPrograma").value = m.programa;
  if ($("clipTecla") !== document.activeElement) $("clipTecla").value = m.tecla || m.de_serie;
  poner("clipConsejo", m.programa !== "no" ? " " : m.instalado === "nvidia" ? "Tienes la app de NVIDIA en este PC: elige NVIDIA." : m.instalado === "amd" ? "Tienes AMD Software en este PC: elige AMD." : "¿No tienes ningún grabador? No hace falta: Windows trae uno gratis. Elige «Windows».");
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
  $("clipProbar").onclick = () => mandarClip({probar: true}, "Tecla pulsada. Espero a ver si aparece el vídeo..."); $("clipVer").onclick = () => mandarClip({ver: true});
});
