// Hacer un vídeo corto en bucle desde un lienzo, sin programas aparte: el navegador lo comprime y aquí se mete en su envoltorio.
// Se hacen dos: WebM, que es el que usa SimHub, y MP4, para los móviles que no abren WebM.
const Video = (() => {
  const juntar = l => { const n = l.reduce((a, x) => a + x.length, 0), r = new Uint8Array(n); let i = 0; for (const x of l) { r.set(x, i); i += x.length; } return r; }, letras = t => Uint8Array.from(t, c => c.charCodeAt(0));

  async function comprimir(lienzo, pintar, cuadros, porSegundo, opciones) {
    const trozos = []; let extra = null, fallo = null;
    const e = new VideoEncoder({output: (t, m) => { const d = new Uint8Array(t.byteLength); t.copyTo(d); trozos.push({d, clave: t.type === "key"}); if (m?.decoderConfig?.description) extra = new Uint8Array(m.decoderConfig.description.buffer ? m.decoderConfig.description.buffer.slice(m.decoderConfig.description.byteOffset, m.decoderConfig.description.byteOffset + m.decoderConfig.description.byteLength) : m.decoderConfig.description); }, error: x => { fallo = x; }});
    e.configure({width: lienzo.width, height: lienzo.height, framerate: porSegundo, bitrate: 4_200_000, latencyMode: "quality", ...opciones});
    for (let i = 0; i < cuadros; i++) {
      if (fallo) throw fallo; await pintar(i / cuadros, i); const f = new VideoFrame(lienzo, {timestamp: Math.round(i * 1e6 / porSegundo), duration: Math.round(1e6 / porSegundo)}); e.encode(f, {keyFrame: i % (porSegundo * 2) === 0}); f.close();
      while (e.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 2));
    }
    await e.flush(); e.close(); if (fallo) throw fallo; return {trozos, extra};
  }

  // --- WebM ------------------------------------------------------------------------------------
  const numero = n => { const b = []; do { b.unshift(n % 256); n = Math.floor(n / 256); } while (n); return new Uint8Array(b); }, largo = n => { for (let k = 1; k <= 8; k++) if (n < 2 ** (7 * k) - 1) { const b = new Uint8Array(k); for (let i = k - 1, x = n; i >= 0; i--) { b[i] = x % 256; x = Math.floor(x / 256); } b[0] |= 1 << (8 - k); return b; } };
  const el_ = (id, ...c) => { const d = juntar(c.map(x => typeof x === "number" ? numero(x) : typeof x === "string" ? letras(x) : x)); return juntar([numero(id), largo(d.length), d]); }, doble = x => { const b = new Uint8Array(8); new DataView(b.buffer).setFloat64(0, x); return b; };
  function webm(trozos, ancho, alto, porSegundo, codec) {
    const ms = i => Math.round(i * 1000 / porSegundo), info = el_(0x1549A966, el_(0x2AD7B1, 1000000), el_(0x4489, doble(trozos.length * 1000 / porSegundo)), el_(0x4D80, "Spotter IA"), el_(0x5741, "Spotter IA"));
    const pista = el_(0x1654AE6B, el_(0xAE, el_(0xD7, 1), el_(0x73C5, 1), el_(0x9C, 0), el_(0x86, codec), el_(0x83, 1), el_(0x23E383, Math.round(1e9 / porSegundo)), el_(0xE0, el_(0xB0, ancho), el_(0xBA, alto))));
    const grupos = []; trozos.forEach((t, i) => { if (t.clave) grupos.push({desde: i, bloques: []}); const g = grupos.at(-1), r = ms(i) - ms(g.desde); g.bloques.push(el_(0xA3, new Uint8Array([0x81, r >> 8 & 255, r & 255, t.clave ? 0x80 : 0]), t.d)); });
    const G = grupos.map(g => el_(0x1F43B675, el_(0xE7, ms(g.desde)), ...g.bloques)), fijo = (id, n) => { const b = new Uint8Array(4); new DataView(b.buffer).setUint32(0, n); return el_(id, b); };
    // Dónde empieza cada parte: sin esto, algunos reproductores no saben volver al principio.
    const buscar = p => el_(0x114D9B74, ...[[0x1549A966, p[0]], [0x1654AE6B, p[1]], [0x1C53BB6B, p[2]]].map(([id, x]) => el_(0x4DBB, el_(0x53AB, numero(id)), fijo(0x53AC, x)))), s = buscar([0, 0, 0]).length, indice = s + info.length + pista.length;
    const puntos = d => el_(0x1C53BB6B, ...grupos.map((g, i) => el_(0xBB, el_(0xB3, ms(g.desde)), el_(0xB7, el_(0xF7, 1), fijo(0xF1, d[i])))));
    const vacio = puntos(grupos.map(() => 0)).length, donde = []; let x = indice + vacio; G.forEach(g => { donde.push(x); x += g.length; });
    return juntar([el_(0x1A45DFA3, el_(0x4286, 1), el_(0x42F7, 1), el_(0x42F2, 4), el_(0x42F3, 8), el_(0x4282, "webm"), el_(0x4287, 2), el_(0x4285, 2)), el_(0x18538067, buscar([s, s + info.length, indice]), info, pista, puntos(donde), ...G)]);
  }

  // --- MP4 --------------------------------------------------------------------------------------
  const u32 = (...n) => { const b = new Uint8Array(n.length * 4), d = new DataView(b.buffer); n.forEach((x, i) => d.setUint32(i * 4, x)); return b; }, u16 = (...n) => { const b = new Uint8Array(n.length * 2), d = new DataView(b.buffer); n.forEach((x, i) => d.setUint16(i * 2, x)); return b; }, caja_ = (t, ...c) => { const d = juntar(c); return juntar([u32(d.length + 8), letras(t), d]); };
  function mp4(trozos, extra, ancho, alto, porSegundo) {
    const n = trozos.length, matriz = u32(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000), tipo = caja_("ftyp", letras("isom"), u32(512), letras("isomiso2avc1mp41")), claves = trozos.map((t, i) => t.clave ? i + 1 : 0).filter(Boolean);
    const avc1 = caja_("avc1", new Uint8Array(6), u16(1), new Uint8Array(16), u16(ancho, alto), u32(0x480000, 0x480000, 0), u16(1), new Uint8Array(32), u16(24, 65535), caja_("avcC", extra));
    const moov = donde => caja_("moov", caja_("mvhd", u32(0, 0, 0, porSegundo, n, 0x10000), u16(0x100, 0), u32(0, 0), matriz, new Uint8Array(24), u32(2)), caja_("trak", caja_("tkhd", u32(3, 0, 0, 1, 0, n, 0, 0), u16(0, 0, 0, 0), matriz, u32(ancho * 65536, alto * 65536)),
      caja_("mdia", caja_("mdhd", u32(0, 0, 0, porSegundo, n), u16(0x55C4, 0)), caja_("hdlr", u32(0, 0), letras("vide"), new Uint8Array(12), letras("Spotter\0")), caja_("minf", caja_("vmhd", u32(1), u16(0, 0, 0, 0)), caja_("dinf", caja_("dref", u32(0, 1), caja_("url ", u32(1)))),
        caja_("stbl", caja_("stsd", u32(0, 1), avc1), caja_("stts", u32(0, 1, n, 1)), caja_("stss", u32(0, claves.length, ...claves)), caja_("stsc", u32(0, 1, 1, n, 1)), caja_("stsz", u32(0, 0, n, ...trozos.map(t => t.d.length))), caja_("stco", u32(0, 1, donde)))))));
    return juntar([tipo, moov(tipo.length + moov(0).length + 8), caja_("mdat", ...trozos.map(t => t.d))]);
  }

  /** {webm, mp4}: el MP4 puede faltar si este PC no sabe hacerlo. */
  async function hacer(lienzo, pintar, segundos, avisar = () => {}, porSegundo = 30) {
    if (!window.VideoEncoder) throw Error("Este navegador no puede hacer el vídeo. Abre el programa con Edge o Chrome."); const n = Math.round(segundos * porSegundo), W = lienzo.width, H = lienzo.height, vale = async o => { try { return (await VideoEncoder.isConfigSupported({width: W, height: H, framerate: porSegundo, bitrate: 4_200_000, ...o})).supported; } catch (e) { return false; } }; let r = {};
    for (const [codec, nombre] of [["vp09.00.31.08", "V_VP9"], ["vp8", "V_VP8"]]) if (await vale({codec})) { const x = await comprimir(lienzo, (u, i) => { avisar(i / n * .5); return pintar(u); }, n, porSegundo, {codec}); r.webm = webm(x.trozos, W, H, porSegundo, nombre); break; }
    if (!r.webm) throw Error("Este PC no puede hacer el vídeo del fondo.");
    try { for (const codec of ["avc1.4d401f", "avc1.42e01f"]) if (await vale({codec, avc: {format: "avc"}})) { const x = await comprimir(lienzo, (u, i) => { avisar(.5 + i / n * .5); return pintar(u); }, n, porSegundo, {codec, avc: {format: "avc"}, latencyMode: "realtime"}); if (x.extra) r.mp4 = mp4(x.trozos, x.extra, W, H, porSegundo); break; } } catch (e) { console.log("Sin MP4:", e.message); }
    avisar(1); return r;
  }
  return {hacer};
})();
