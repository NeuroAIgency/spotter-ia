import os
import tempfile
import threading
import wave
from pathlib import Path

import numpy as np

POR_DEFECTO = "Hombre 1"

# nombre: (motor, modelo, tono, lentitud, temblor)
VOCES = {
    **{f"Hombre {i}": ("super", f"M{i}", 1.0, 1.0, 0.0) for i in range(1, 6)},
    **{f"Mujer {i}": ("super", f"F{i}", 1.0, 1.0, 0.0) for i in range(1, 6)},
    "Anciano": ("super", "M2", 0.88, 1.18, 0.03),
    "Anciana": ("super", "F2", 0.93, 1.18, 0.035),
    "Vozarrón": ("super", "M1", 0.82, 1.0, 0.0),
    "Ardilla": ("super", "M1", 1.45, 1.0, 0.0),
    "Mexicano (voz antigua)": ("piper", "es_MX-claude-high", 1.0, 1.0, 0.0),
    "Argentina (voz antigua)": ("piper", "es_AR-daniela-high", 1.0, 1.0, 0.0),
}
MIAS = "mis_voces"
NIVEL = 0.16

_cargado = {}
# Ninguno de los motores admite dos frases a la vez.
_turno = threading.Lock()


def lista(carpeta):
    mias = sorted(p.stem for p in (carpeta / MIAS).glob("*.safetensors") if not p.stem.endswith(".tmp"))
    return mias + list(VOCES)


def _buscar(carpeta, nombre):
    if nombre in VOCES:
        return VOCES[nombre]
    if (carpeta / MIAS / f"{nombre}.safetensors").exists():
        return ("mia", nombre, 1.0, 1.0, 0.0)
    return VOCES[POR_DEFECTO]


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


def _generar(carpeta, motor, modelo, tono, lentitud, texto):
    if motor == "super":
        tts = _super(carpeta)
        audio, _ = tts.synthesize(texto, voice_style=tts.get_voice_style(voice_name=modelo), lang="es",
                                  speed=1.05 / (tono * lentitud))
        return np.asarray(audio, dtype=np.float64).squeeze(), tts.sample_rate
    if motor == "mia":
        import clonar

        with tempfile.TemporaryDirectory() as temporal:
            return clonar.hablar(carpeta / MIAS / f"{modelo}.safetensors", texto, Path(temporal) / "voz.wav")
    trozos = list(_piper(carpeta, modelo).synthesize(texto))
    return np.concatenate([t.audio_float_array for t in trozos]).astype(np.float64), trozos[0].sample_rate


def preparar(carpeta, nombre=POR_DEFECTO):
    """Descarga y carga lo necesario para que la primera respuesta no espere."""
    with _turno:
        _generar(carpeta, *_buscar(carpeta, nombre)[:4], "Hola.")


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


def acabar(audio, frecuencia, radio):
    if not radio:
        return nivelar(audio)
    # Se nivela después de filtrar: así la radio cambia el timbre y no el volumen.
    return nivelar(efecto_radio(audio, frecuencia)) + np.random.default_rng().normal(0, 0.0025, len(audio))


def sintetizar(carpeta, nombre, radio, texto, destino):
    motor, modelo, tono, lentitud, temblor = _buscar(carpeta, nombre)
    with _turno:
        audio, frecuencia = _generar(carpeta, motor, modelo, tono, lentitud, texto)
    if tono != 1.0 or temblor:
        audio = cambiar_tono(audio, frecuencia, tono, temblor)
    guardar(acabar(audio, frecuencia, radio), frecuencia, destino)
