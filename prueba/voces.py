import os
import re
import tempfile
import threading
import wave
from pathlib import Path

import numpy as np

import actores
import idioma

POR_DEFECTO = "Hombre 1"

# nombre: (motor, modelo, tono, lentitud, temblor)
VOCES = {
    **{f"Hombre {i}": ("super", f"M{i}", 1.0, 1.0, 0.0) for i in range(1, 6)},
    **{f"Mujer {i}": ("super", f"F{i}", 1.0, 1.0, 0.0) for i in range(1, 6)},
    # Mezclas de dos voces de serie: suenan a otra persona.
    **{f"Hombre {i}": ("super", m, 1.0, 1.0, 0.0) for i, m in ((6, "M1+M4"), (7, "M2+M5"), (8, "M3+M4"), (9, "M1+M5"))},
    **{f"Mujer {i}": ("super", m, 1.0, 1.0, 0.0) for i, m in ((6, "F1+F4"), (7, "F2+F5"), (8, "F3+F4"), (9, "F1+F5"))},
    # Con actores: una descarga aparte (actores.py).
    **{n: ("actor", n, 1.0, 1.0, 0.0) for n in actores.ACTORES},
    "Anciano": ("super", "M2", 0.88, 1.18, 0.03),
    "Anciana": ("super", "F2", 0.93, 1.18, 0.035),
    "Vozarrón": ("super", "M1", 0.82, 1.0, 0.0),
    "Ardilla": ("super", "M1", 1.45, 1.0, 0.0),
    "Mexicano (voz antigua)": ("piper", "es_MX-claude-high", 1.0, 1.0, 0.0),
    "Argentina (voz antigua)": ("piper", "es_AR-daniela-high", 1.0, 1.0, 0.0),
}
MIAS = "mis_voces"
NIVEL = 0.16
# Lo que una persona hace al hablar y no son palabras. En el texto va como [risa]; se oye, pero no se lee ni se enseña.
GESTOS = {"risa": "<laugh> <laugh>", "suspiro": "<sigh>", "aire": "<breath>"}
GESTO = re.compile(r"\[(risa|suspiro|aire)\]\s*")
PASOS = {"normal": 8, "alta": 16}   # más pasos, voz más limpia y el doble de espera
_calidad = {"cual": "normal"}

_cargado = {}
_sin_voz = set()  # voces propias que no se han podido pasar a un idioma
# Ninguno de los motores admite dos frases a la vez.
_turno = threading.Lock()
_de_actores = threading.Lock()   # va por su cuenta: mientras prepara una frase, las demás voces pueden hablar


def calidad(cual=None):
    if cual in PASOS:
        _calidad["cual"] = cual
    return _calidad["cual"]


def sin_gestos(texto):
    return GESTO.sub("", texto).strip() if isinstance(texto, str) else texto


def lista(carpeta):
    # Con un punto en el nombre son copias a medias o la misma voz aprendida para otro idioma.
    mias = sorted({p.stem for p in (carpeta / MIAS).glob("*.*") if p.suffix in (".safetensors", ".wav") and "." not in p.stem})
    con_actores = actores.ACTUAL.en(carpeta).listo()
    todas = [v for v, d in VOCES.items() if (d[0] != "piper" or idioma.codigo() == "es") and (d[0] != "actor" or con_actores)]
    return sorted(todas, key=lambda v: VOCES[v][0] != "actor") + mias if con_actores else mias + todas


def _buscar(carpeta, nombre):
    if nombre in VOCES and (VOCES[nombre][0] != "piper" or idioma.codigo() == "es"):
        if VOCES[nombre][0] != "actor" or actores.ACTUAL.en(carpeta).listo():
            return VOCES[nombre]
        return VOCES[actores.ACTORES[nombre]["respaldo"]]
    if nombre in lista(carpeta) and nombre not in VOCES and _en_este_idioma(carpeta / MIAS, nombre):
        return ("mia", nombre, 1.0, 1.0, 0.0)
    return VOCES[POR_DEFECTO]


def _archivo(carpeta, nombre):
    return carpeta / (f"{nombre}.safetensors" if idioma.codigo() == "es" else f"{nombre}.{idioma.codigo()}.safetensors")


def _en_este_idioma(carpeta, nombre):
    """Cada idioma tiene su modelo: la voz se aprende otra vez, de la misma grabación, la primera vez que hace falta."""
    if _archivo(carpeta, nombre).exists():
        return True
    clave = (nombre, idioma.codigo())
    if clave in _sin_voz:
        return False
    import clonar

    try:
        clonar.aprender(carpeta / f"{nombre}.wav", _archivo(carpeta, nombre))
        return True
    except (OSError, RuntimeError) as e:
        _sin_voz.add(clave)
        print("Esa voz se copió en otro idioma. Grábala de nuevo para usarla en este; mientras, uso otra.", str(e)[:200])
        return False


def _una_vez(clave, crear):
    if clave not in _cargado:
        _cargado[clave] = crear()
    return _cargado[clave]


def _super(carpeta):
    def crear():
        destino = carpeta / "supertonic"
        if not destino.exists():
            print("Descargando las voces nuevas, unos 400 MB (solo la primera vez)...")
        os.environ["SUPERTONIC_CACHE_DIR"] = str(destino)
        from supertonic import TTS

        # Con dos hilos tarda lo mismo y deja libre el procesador para el juego.
        return TTS(intra_op_num_threads=2)

    return _una_vez("super", crear)


def _piper(carpeta, modelo):
    def crear():
        from piper_tts import PiperVoice
        from piper_tts.download_voices import download_voice

        listo = carpeta / (modelo + ".ok")
        if not listo.exists():
            print("Descargando la voz (solo la primera vez)...")
            carpeta.mkdir(parents=True, exist_ok=True)
            download_voice(modelo, carpeta, force_redownload=True)
            listo.write_text("ok")
        return PiperVoice.load(str(carpeta / (modelo + ".onnx")))

    return _una_vez(modelo, crear)


def _estilo(tts, modelo):
    """Una voz de serie o la mezcla a medias de dos."""
    def crear():
        partes = [tts.get_voice_style(voice_name=m) for m in modelo.split("+")]
        if len(partes) == 1:
            return partes[0]
        from supertonic.core import Style

        return Style(*(sum(getattr(p, campo) for p in partes).astype(np.float32) / len(partes) for campo in ("ttl", "dp")))

    return _una_vez("estilo " + modelo, crear)


def _recortar(audio, frecuencia, margen=0.04):
    fuerte = np.flatnonzero(np.abs(audio) > 0.03 * (np.abs(audio).max() + 1e-9))
    m = int(margen * frecuencia)
    return audio[max(0, fuerte[0] - m):fuerte[-1] + m] if len(fuerte) else audio


def _con_gestos(tts, estilo, texto, velocidad):
    """Cada gesto se hace aparte y sin idioma: metido en la frase, en español lo leería como una palabra."""
    decir = lambda que, lengua, ritmo: np.asarray(tts.synthesize(que, voice_style=estilo, lang=lengua, speed=ritmo, total_steps=PASOS[_calidad["cual"]])[0], dtype=np.float64).squeeze()
    trozos = GESTO.split(texto)
    if len(trozos) == 1:
        return decir(texto, idioma.codigo(), velocidad)
    hechos = []
    for i, trozo in enumerate(trozos):
        if i % 2:
            gesto = _recortar(decir(GESTOS[trozo], "na", 1.0), tts.sample_rate)
            hechos.append(gesto * NIVEL * 0.8 / potencia(gesto))
        elif trozo.strip():
            habla = _recortar(decir(trozo.strip(), idioma.codigo(), velocidad), tts.sample_rate)
            hechos.append(habla * NIVEL / potencia(habla))
    pausa = np.zeros(int(0.12 * tts.sample_rate))
    return np.concatenate([x for h in hechos for x in (h, pausa)])


def estirar(audio, frecuencia, ritmo):
    """Más deprisa o más despacio sin cambiar el tono, juntando trozos donde la onda encaja."""
    if abs(ritmo - 1) < 0.02:
        return audio
    trozo, busca = int(0.03 * frecuencia) * 2, int(0.008 * frecuencia)
    salto, ventana = trozo // 2, np.hanning(trozo)
    total = int(len(audio) / ritmo)
    fuera, peso = np.zeros(total + trozo * 2), np.zeros(total + trozo * 2)
    dentro, previo = np.concatenate([audio, np.zeros(trozo * 2 + busca)]), None
    for k in range(0, total, salto):
        centro = int(k * ritmo)
        if previo is not None:
            desde = max(0, centro - busca)
            zona = dentro[desde:centro + busca + salto]
            objetivo = dentro[previo + salto:previo + 2 * salto]
            if len(zona) > salto and len(objetivo) == salto:
                centro = desde + int(np.argmax(np.correlate(zona, objetivo, "valid")))
        parte = dentro[centro:centro + trozo]
        if len(parte) < trozo:
            break
        fuera[k:k + trozo] += parte * ventana
        peso[k:k + trozo] += ventana
        previo = centro
    return fuera[:total] / np.maximum(peso[:total], 1e-3)


def _generar(carpeta, motor, modelo, tono, lentitud, texto, ritmo=1.0, estilo=""):
    if motor == "super":
        tts = _super(carpeta)
        # El tono se cambia después acelerando la grabación: aquí se compensa.
        return _con_gestos(tts, _estilo(tts, modelo), texto, min(1.9, max(0.7, 1.05 * ritmo / (tono * lentitud)))), tts.sample_rate
    texto = sin_gestos(texto)
    if motor == "actor":
        return actores.ACTUAL.hablar(modelo, texto, ritmo, estilo)
    if motor == "mia":
        import clonar

        with tempfile.TemporaryDirectory() as temporal:
            return clonar.hablar(_archivo(carpeta / MIAS, modelo), texto, Path(temporal) / "voz.wav")
    trozos = list(_piper(carpeta, modelo).synthesize(texto))
    return np.concatenate([t.audio_float_array for t in trozos]).astype(np.float64), trozos[0].sample_rate


def preparar(carpeta, nombre=POR_DEFECTO):
    """Descarga y carga lo necesario para que la primera respuesta no espere."""
    voz = _buscar(carpeta, nombre)
    if voz[0] == "actor":
        with _de_actores:
            _generar(carpeta, *voz[:4], "Hola.")
        voz = VOCES[actores.ACTORES[nombre]["respaldo"]]
    with _turno:
        _generar(carpeta, *voz[:4], "Hola.")


def cambiar_tono(audio, frecuencia, tono, temblor):
    posiciones = np.arange(int(len(audio) / tono)) * tono
    if temblor:
        # Una oscilación lenta del tono suena a voz de persona mayor.
        posiciones += temblor * frecuencia / (2 * np.pi * 6) * np.sin(2 * np.pi * 6 * posiciones / frecuencia)
    return np.interp(posiciones, np.arange(len(audio)), audio)


def potencia(audio):
    return np.sqrt(np.mean(audio ** 2)) + 1e-9


def nivelar(audio):
    """Deja cualquier voz al mismo volumen, redondeando los picos que no caben."""
    ganancia = NIVEL / potencia(audio)
    for _ in range(12):
        nivelado = 0.95 * np.tanh(audio * ganancia / 0.95)
        ganancia *= NIVEL / potencia(nivelado)
    return nivelado


def efecto_radio(audio, frecuencia):
    espectro = np.fft.rfft(audio)
    hz = np.fft.rfftfreq(len(audio), 1 / frecuencia)
    espectro[(hz < 250) | (hz > 4200)] = 0
    return np.fft.irfft(espectro, len(audio))


def guardar(audio, frecuencia, destino):
    with wave.open(str(destino), "wb") as w:
        w.setparams((1, 2, frecuencia, 0, "NONE", "not compressed"))
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


emisora = None   # la pone radio.py: devuelve la voz filtrada y su ruido de fondo


def acabar(audio, frecuencia, radio):
    if not radio:
        return nivelar(audio)
    if emisora:
        voz, ruido = emisora(audio, frecuencia)
        return nivelar(voz) + ruido
    # Se nivela después de filtrar: así la radio cambia el timbre y no el volumen.
    return nivelar(efecto_radio(audio, frecuencia)) + np.random.default_rng().normal(0, 0.0025, len(audio))


def sintetizar(carpeta, nombre, radio, texto, destino, ritmo=1.0, mas_tono=1.0, estilo="", rapidez=1.0):
    """ritmo: el del momento, que en los actores también dice con qué ánimo va. rapidez: la que ha elegido el piloto, que no cambia el ánimo."""
    motor, modelo, tono, lentitud, temblor = _buscar(carpeta, nombre)
    tono *= mas_tono
    hecho, ella = None, min(rapidez, max(1.0, 1.25 / ritmo))   # más deprisa, el motor se come palabras: lo que falte, estirando
    if motor == "actor":
        with _de_actores:
            hecho = _generar(carpeta, motor, modelo, tono, lentitud, texto, ritmo, estilo)
        if hecho is None:
            motor, modelo, tono, lentitud, temblor = VOCES[actores.ACTORES[modelo]["respaldo"]]
            tono *= mas_tono
    if hecho is None:
        with _turno:
            hecho = _generar(carpeta, motor, modelo, tono, lentitud, texto, ritmo * ella)
    audio, frecuencia = hecho
    # Las demás voces no saben ir más deprisa.
    audio = estirar(audio, frecuencia, rapidez / ella if motor == "super" else ritmo * rapidez / mas_tono)
    if tono != 1.0 or temblor:
        audio = cambiar_tono(audio, frecuencia, tono, temblor)
    guardar(acabar(audio, frecuencia, radio), frecuencia, destino)
