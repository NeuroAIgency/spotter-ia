"""Cómo suena cada uno por radio: su voz, su volumen, por qué lado se le oye y qué le hace la emisora a la voz.

Las interferencias tapan un instante, nunca una frase, y jamás tocan al spotter ni las notas del copiloto: ahí cada palabra cuenta."""
import re

import numpy as np

import ajustes

PAPELES = {"ingeniero": "Ingeniero", "spotter": "Spotter", "copiloto": "Copiloto", "comisario": "Comisarios", "equipo": "El resto del equipo"}
LIMPIOS = ("spotter", "copiloto")          # a estos no se les mete ruido
# Corte por abajo y por arriba en hercios, cuánto satura, cuánto ruido de fondo y qué clic hace al pulsar.
EMISORAS = {"moderna": ("Digital, de GT y prototipos", 250, 4200, 1.2, 0.0025, "digital"), "formula": ("De monoplaza, apretada y nerviosa", 420, 3400, 3.2, 0.004, "digital"),
            "clasica": ("Antigua, de los 80 y 90", 500, 2700, 4.5, 0.011, "soplido"), "interfono": ("Intercomunicador de rally", 200, 5200, 1.8, 0.0045, "nada"),
            "rally80": ("Rally de los 80", 480, 2500, 5.0, 0.013, "nada"), "rally90": ("Rally de los 90", 380, 3200, 3.6, 0.009, "nada"), "rally00": ("Rally de los 2000", 280, 4200, 2.4, 0.006, "nada")}
EPOCAS = {"actual": "La de ahora", "80": "Años 80", "90": "Años 90", "2000": "Años 2000"}
DE_EPOCA = {"80": "rally80", "90": "rally90", "2000": "rally00"}
CUANTAS = {"nunca": 0.0, "pocas": 0.07, "bastantes": 0.22}   # en cuántas frases
MONOPLAZAS = re.compile(r"formula|\bf[1-4]\b|\bf\d{4}|indy|super ?formula|\bsf\d{2}|\brss.?f|lotus.?(49|72|98)|\bfw\d{2}|tatuus|dallara.?(ir|f3)|open.?wheel", re.I)
CARACTERES = {"serio": "Serio, de reglamento", "seco": "Seco y con pocas palabras", "cercano": "Cercano"}
DE_SERIE = {"volumen": dict.fromkeys(PAPELES, 100), "lado": {**dict.fromkeys(PAPELES, 0)}, "voz": {k: "" for k in PAPELES if k not in ("ingeniero", "copiloto")}, "aparato": dict.fromkeys(PAPELES, ""), "efectos": 60, "emisora": "auto", "epoca": "actual",
            "interferencias": "pocas", "clic": True, "mono": False, "comisario": True, "caracter": "serio", "detalles": True, "celebrar": True, "cumple": ""}


class Radio:
    def __init__(self, archivo):
        self.archivo = archivo
        self.a = {k: dict(v) if isinstance(v, dict) else v for k, v in DE_SERIE.items()}
        self._mezclar(ajustes.leer_json(archivo, {}, dict))
        self.coche, self.rally = "", False
        self.azar = np.random.default_rng()

    def _mezclar(self, d):
        for k, a, b in (("volumen", 0, 150), ("lado", -100, 100)):
            for papel, x in (d.get(k) if isinstance(d.get(k), dict) else {}).items():
                if papel in PAPELES and isinstance(x, (int, float)) and not isinstance(x, bool):
                    self.a[k][papel] = int(min(b, max(a, x)))
        for k in ("voz", "aparato"):
            for papel, x in (d.get(k) if isinstance(d.get(k), dict) else {}).items():
                if papel in self.a[k] and isinstance(x, str):
                    self.a[k][papel] = x[:120]
        if isinstance(d.get("efectos"), (int, float)) and not isinstance(d["efectos"], bool):
            self.a["efectos"] = int(min(100, max(0, d["efectos"])))
        for k, posibles in (("emisora", ("auto", *EMISORAS)), ("epoca", EPOCAS), ("interferencias", CUANTAS), ("caracter", CARACTERES)):
            if d.get(k) in posibles:
                self.a[k] = d[k]
        for k in ("clic", "mono", "comisario", "detalles", "celebrar"):
            if isinstance(d.get(k), bool):
                self.a[k] = d[k]
        if isinstance(d.get("cumple"), str) and re.fullmatch(r"|\d{2}-\d{2}", d["cumple"]):
            self.a["cumple"] = d["cumple"]

    def poner(self, d):
        self._mezclar(d)
        ajustes.guardar_json(self.archivo, self.a)

    def estado(self):
        return {**self.a, "papeles": PAPELES, "emisoras": {k: v[0] for k, v in EMISORAS.items()}, "caracteres": CARACTERES, "epocas": EPOCAS, "suena": self.emisora()}

    def seguir(self, coche, rally):
        self.coche, self.rally = coche or self.coche, rally

    def emisora(self):
        """La elegida o, en automático, la que pega con lo que se está corriendo."""
        if self.a["emisora"] != "auto":
            return self.a["emisora"]
        return DE_EPOCA.get(self.a["epoca"], "interfono") if self.rally else "formula" if MONOPLAZAS.search(self.coche) else "moderna"

    # --- lo que le hace la emisora a la voz -----------------------------------------------
    def filtrar(self, audio, frecuencia):
        """El timbre: se quitan graves y agudos, se aprieta la voz y se le echa el fondo."""
        _, grave, agudo, aprieta, ruido, _ = EMISORAS[self.emisora()]
        espectro, hz = np.fft.rfft(audio), np.fft.rfftfreq(len(audio), 1 / frecuencia)
        # Los cortes no son de golpe: así no suena a teléfono de juguete.
        espectro *= 1 / np.sqrt(1 + (grave / np.maximum(hz, 1)) ** 8) / np.sqrt(1 + (hz / agudo) ** 10)
        voz = np.fft.irfft(espectro, len(audio))
        voz = np.tanh(voz / (np.abs(voz).max() + 1e-9) * aprieta) / np.tanh(aprieta)
        return voz, self.azar.normal(0, ruido, len(audio)) * self.a["efectos"] / 60

    def clic(self, frecuencia, fin=False):
        cual, n = EMISORAS[self.emisora()][5], int(0.09 * frecuencia)
        if cual == "nada" or not self.a["clic"] or not self.a["efectos"]:
            return np.zeros(0, dtype=np.int16)
        t = np.arange(n) / frecuencia
        if cual == "digital":
            tono = np.sin(2 * np.pi * (1250 if not fin else 950) * t) * np.minimum(1, np.minimum(t, t[::-1]) / 0.004) * (t < 0.05)
        else:
            tono = self.azar.normal(0, 0.35, n) * np.exp(-t * (28 if fin else 45))
        return (np.concatenate([tono * 0.22 * self.a["efectos"] / 100, np.zeros(int(0.05 * frecuencia))]) * 32767).astype(np.int16)

    def interferencia(self, onda, frecuencia, papel, con_radio):
        """La misma onda, con un chisporroteo corto si toca. La voz baja, pero no desaparece."""
        if not con_radio or papel in LIMPIOS or not self.a["efectos"] or len(onda) < 1.2 * frecuencia or self.azar.random() >= CUANTAS[self.a["interferencias"]]:
            return onda
        x = onda.astype(np.float32) / 32768
        for _ in range(int(self.azar.integers(1, 3))):
            n = int(self.azar.uniform(0.09, 0.26) * frecuencia)
            i = int(self.azar.integers(int(0.2 * frecuencia), max(int(0.2 * frecuencia) + 1, len(x) - n - 1)))
            n = min(n, len(x) - i)
            sube = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (0.012 * frecuencia))
            rota = np.repeat(self.azar.random(n // 220 + 1) > 0.35, 220)[:n]
            x[i:i + n] = x[i:i + n] * (1 - 0.55 * sube) + self.azar.normal(0, 0.10, n).astype(np.float32) * sube * rota * self.a["efectos"] / 60
        return (np.clip(x, -1, 1) * 32767).astype(np.int16)

    # --- la mezcla ------------------------------------------------------------------------
    def ganancia(self, papel):
        return self.a["volumen"].get(papel, 100) / 100

    def canales(self, papel):
        return 1 if self.a["mono"] or not self.a["lado"].get(papel) else 2

    def repartir(self, trozo, papel):
        """De una columna a dos, según por qué lado se le oiga. El otro oído nunca se queda sin nada."""
        if self.canales(papel) == 1:
            return trozo
        lado = self.a["lado"][papel] / 100
        izquierda, derecha = (1 - 0.85 * max(0, lado)), (1 - 0.85 * max(0, -lado))
        x = trozo.astype(np.float32)
        return np.concatenate([x * izquierda, x * derecha], axis=1).astype(np.int16)
