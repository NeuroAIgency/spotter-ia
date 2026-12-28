// Prueba a ciegas de un reglaje. Hasta el final no se enseña nada que diga cuál lleva puesto.
const mandarCiego = datos => enviar("/api/ciego", datos);
function pintarCiego(c, coche) {
  const lista = !!(coche.propuesta && coche.propuesta.aplicable && coche.conectado && !coche.impuesto);
  cambio("ciego", [c, lista, coche.conectado], e => {
    const boton = (t, d, clase) => { const b = el("button", t, "boton" + (clase ? " " + clase : "")); b.onclick = () => mandarCiego(d); return b; }, fila = (...x) => { const f = el("div", null, "fila"); f.append(...x); return f; };
    if (c.fase === "nada") {
      const s = document.createElement("select"), empezar = el("button", "Empezar la prueba", "boton principal"); s.style.width = "auto"; s.setAttribute("aria-label", T("Vueltas por tanda")); [3, 4, 5].forEach(n => { const o = el("option", `${n} vueltas por tanda`); o.value = n; s.append(o); });
      empezar.disabled = !lista; empezar.onclick = () => mandarCiego({que: "empezar", vueltas: +s.value});
      const p = el("p", "¿Ese cambio es mejor, o solo lo parece? Te pone el reglaje de antes y el nuevo en cuatro tandas, sin decirte cuál llevas. Tú ruedas y le pones nota; al final te enseña los tiempos."); p.style.maxWidth = "80ch";
      return e.replaceChildren(p, fila(s, empezar), el("p", lista ? "Hazla en práctica, con el mismo combustible y sin tráfico." : coche.conectado ? "Pide antes un cambio con «¿Qué le toco?» o «Créame un reglaje»." : "Necesita Assetto Corsa con la app Spotter IA: es el único juego donde puede cambiarlo sin que lo veas.", "nota"));
    }
    if (c.fase !== "fin") {
      const pasos = el("div", null, "ciegoPasos"); for (let i = 1; i <= c.tandas; i++) { const x = document.createElement("i"), b = document.createElement("b"); b.style.width = (i < c.tanda ? 100 : i === c.tanda ? 100 * c.llevas / c.vueltas : 0) + "%"; x.append(b); pasos.append(x); }
      const que = {boxes: "Entra en boxes y abre el menú de reglajes. Lo pone solo; no mires los números.", rodando: `Da ${c.vueltas} vueltas limpias. Llevas ${c.llevas}.`, nota: "¿Cómo lo has notado? También puedes decírselo por radio.", volviendo: "Entra en boxes y abre el menú de reglajes, y te deja el que llevabas."}[c.fase];
      e.replaceChildren(el("div", c.fase === "volviendo" ? "Cancelando" : `Tanda ${c.tanda} de ${c.tandas}`, "medio"), pasos, el("p", que));
      if (c.fase === "nota") { const f = fila(...[1, 2, 3, 4, 5].map(n => boton(n, {que: "nota", nota: n}))); f.classList.add("notas"); e.append(f, el("p", "1, muy mal. 5, perfecto.", "nota")); }
      if (c.fase !== "volviendo") e.append(fila(boton("Cancelar la prueba", {que: "cancelar"}, "fantasma")));
      return;
    }
    const lados = el("div", null, "ciegoLados"), todos = [...c.lados.A.tiempos, ...c.lados.B.tiempos], min = Math.min(...todos), max = Math.max(...todos);
    [["A", "El de antes", ANTES], ["B", "El nuevo", AHORA]].forEach(([k, t, color]) => {
      const l = c.lados[k], d = el("div"), s = svg("svg", {viewBox: "0 0 400 34", role: "img", "aria-label": T("Cada punto es una vuelta: a la izquierda, las rápidas")}); s.style.cssText = "width:100%;height:auto;display:block;margin:8px 0";
      s.append(svg("line", {x1: 10, x2: 390, y1: 17, y2: 17, stroke: "#28313c", "stroke-width": 2})); l.tiempos.forEach(v => { const p = svg("circle", {cx: 10 + 380 * (v - min) / (max - min || 1), cy: 17, r: 6, fill: color, "fill-opacity": .85, stroke: "#141920", "stroke-width": 2}), q = svg("title", {}); q.textContent = v.toFixed(3); p.append(q); s.append(p); });
      d.append(el("h2", t), el("div", l.media, "medio"), el("div", "de media", "nota"), s, parDe("Mejor vuelta", l.mejor), parDe("Tu nota", `${l.nota.toFixed(1).replace(".", ",").replace(",0", "")} / 5`), c.elegido === k ? el("p", "Este es el que te quedas.", "ok") : fila(boton("Quedarme con este", {que: "quedarse", cual: k}))); lados.append(d);
    });
    const orden = el("p", null, "nota"); orden.textContent = `${T("Llevabas:")} ${c.orden.map((x, i) => `${i + 1}, ${T(x === "A" ? "el de antes" : "el nuevo")}`).join(" · ")}`;
    const f = el("p", c.frase); f.style.cssText = "font-size:17px;max-width:75ch"; e.replaceChildren(f, lados, el("p", c.detalle, "nota"), orden, fila(boton("Cerrar", {que: "olvidar"}, "fantasma")));
  });
}
