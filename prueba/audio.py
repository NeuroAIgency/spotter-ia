"""Por dónde entra y sale el sonido. Todo el programa abre el audio desde aquí."""
import contextlib
import threading
import time

import numpy as np
import sounddevice as sd

import ajustes

DEFECTO = ""  # el que tenga puesto Windows
SENTIDOS = {"entrada": "max_input_channels", "salida": "max_output_channels"}


class Audio:
    def __init__(self, archivo):
        self.archivo = archivo
        self.elegidos = {"entrada": DEFECTO, "salida": DEFECTO}
        guardado = ajustes.leer_json(archivo, {}, dict)
        self.elegidos.update({s: guardado[s] for s in SENTIDOS if isinstance(guardado.get(s), str)})
        self.reintento = 0.0
        self.abiertos = 0
        self.cerrojo = threading.Lock()
        self.avisado = set()
        self.listas = {s: self._buscar(s) for s in SENTIDOS}

    def _buscar(self, sentido):
        """Nombre completo -> número. Windows repite cada aparato una vez por sistema de sonido: se usa solo el principal."""
        canales = SENTIDOS[sentido]
        try:
            todos, sistema = list(sd.query_devices()), sd.default.hostapi
        except sd.PortAudioError:
            return {}
        largos = [d["name"] for d in todos if d["hostapi"] != sistema and d[canales] > 0]
        lista = {}
        for i, d in enumerate(todos):
            if d["hostapi"] != sistema or d[canales] <= 0 or "Sound Mapper" in d["name"] or "Asignador de sonido" in d["name"]:
                continue
            nombre = d["name"]
            if len(nombre) >= 31:
                # El sistema principal de Windows corta los nombres a 31 letras; los otros los dan enteros.
                nombre = next((n for n in largos if n.startswith(nombre)), nombre)
            base, n = nombre, 2
            while nombre in lista:
                nombre, n = f"{base} ({n})", n + 1
            lista[nombre] = i
        return lista

    def elegir(self, sentido, nombre):
        if nombre != DEFECTO and nombre not in self.listas[sentido]:
            raise ValueError("Ese aparato ya no está conectado.")
        self.elegidos[sentido] = nombre
        self.avisado.discard(sentido)
        ajustes.guardar_json(self.archivo, self.elegidos)

    def refrescar(self):
        """Vuelve a mirar qué hay enchufado. La librería solo lo hace al arrancar, y sin nada sonando."""
        with self.cerrojo:
            if self.abiertos:
                raise RuntimeError("Ahora mismo se está usando el sonido. Vuelve a pulsar en un momento.")
            self._releer()
            self.avisado.clear()

    def _releer(self):
        sd._terminate()
        sd._initialize()
        self.listas = {s: self._buscar(s) for s in SENTIDOS}

    def _buscar_enchufados(self):
        """Unos cascos que se encienden con el programa ya abierto no salen hasta releer la lista. No más de una vez cada 15 segundos."""
        if self.abiertos or time.monotonic() - self.reintento < 15:
            return False
        self.reintento = time.monotonic()
        self._releer()
        return True

    def _abrir(self, crear, sentido, opciones, aparato=""):
        nombre = aparato if aparato in self.listas[sentido] else self.elegidos[sentido]
        if nombre != DEFECTO and nombre not in self.listas[sentido]:
            self._buscar_enchufados()
        numero = self.listas[sentido].get(nombre)
        if nombre != DEFECTO:
            try:
                if numero is None:
                    raise sd.PortAudioError("no está conectado")
                flujo = crear(device=numero, **opciones)
                flujo.start()
                self.avisado.discard(sentido)
                return flujo
            except sd.PortAudioError as e:
                # Mejor oír al ingeniero por otro sitio que quedarse sin él en carrera.
                if sentido not in self.avisado:
                    self.avisado.add(sentido)
                    print(f"No puedo usar «{nombre}» ({e}). Uso el que tiene puesto Windows.")
        try:
            flujo = crear(**opciones)
            flujo.start()
        except sd.PortAudioError:
            # El de Windows también cambia al enchufar o desenchufar algo.
            if not self._buscar_enchufados():
                raise
            flujo = crear(**opciones)
            flujo.start()
        return flujo

    @contextlib.contextmanager
    def _flujo(self, crear, sentido, opciones, aparato=""):
        with self.cerrojo:
            flujo = self._abrir(crear, sentido, opciones, aparato)
            self.abiertos += 1
        try:
            yield flujo
            flujo.stop()
        finally:
            flujo.close()
            with self.cerrojo:
                self.abiertos -= 1

    def salida(self, frecuencia, latencia="high", canales=1, aparato=""):
        return self._flujo(sd.OutputStream, "salida",
                           {"samplerate": frecuencia, "channels": canales, "dtype": "int16", "latency": latencia}, aparato)

    def entrada(self, frecuencia, al_recibir):
        return self._flujo(sd.InputStream, "entrada",
                           {"samplerate": frecuencia, "channels": 1, "dtype": "float32", "callback": al_recibir})

    def estado(self):
        return {s: {"elegido": self.elegidos[s], "lista": list(self.listas[s]),
                    "falta": self.elegidos[s] != DEFECTO and self.elegidos[s] not in self.listas[s]} for s in SENTIDOS}


CUADROS, BANDAS = 30, 8


def huella(onda, frecuencia):
    """Cómo suena la voz, 30 veces por segundo: el volumen y ocho bandas, de 0 a 100. Es lo que mueve la onda de la pantalla."""
    paso = frecuencia // CUADROS
    n = len(onda) // paso
    if not n:
        return []
    trozos = onda[:n * paso].reshape(n, paso).astype(np.float32) / 32768
    espectro = np.abs(np.fft.rfft(trozos * np.hanning(paso), n=1024))
    limites = np.geomspace(110, 5000, BANDAS + 1) * 1024 / frecuencia
    bandas = np.stack([espectro[:, int(a):max(int(b), int(a) + 1)].mean(axis=1) for a, b in zip(limites, limites[1:])], axis=1)
    # Los agudos llevan mucha menos energía: cada banda se compara consigo misma para que se muevan todas.
    bandas = np.sqrt(bandas / (np.percentile(bandas, 97, axis=0) + 1e-6))
    fuerza = np.sqrt(np.mean(trozos ** 2, axis=1))
    fuerza = np.sqrt(fuerza / (np.percentile(fuerza, 97) + 1e-6))
    callado = fuerza[:, None] < 0.12
    todo = np.concatenate([fuerza[:, None], np.where(callado, 0, bandas)], axis=1)
    return np.clip(todo * 100, 0, 100).astype(int).tolist()


def pico(datos):
    return float(np.abs(datos).max()) if len(datos) else 0.0
