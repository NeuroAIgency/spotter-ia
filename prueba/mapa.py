"""El dibujo de cada circuito o tramo, sacado de una vuelta del propio piloto. Vale para cualquier coche."""
import hashlib
from pathlib import Path

import numpy as np

PUNTOS = 500


def forma(vuelta, largo, cerrado):
    """(x, y, aproximado) en metros, con y hacia abajo, como en la pantalla. None si no hay de dónde sacarlo."""
    c, pos = vuelta.crudo, np.linspace(0, 1, PUNTOS)
    if "x" in c:
        x, y = np.interp(pos, c["pos"], c["x"]), np.interp(pos, c["pos"], c["z"])
        recorrido = float(np.hypot(np.diff(x), np.diff(y)).sum())
        if recorrido > 100 and (not largo or 0.7 < recorrido / largo < 1.3):
            return x, y, False
    # Sin coordenadas: se reconstruye con la velocidad y lo que va girando el coche.
    guinada = c["guinada"] / 57.3 if np.percentile(np.abs(c["guinada"]), 95) > 3 else c["guinada"]
    if np.abs(guinada).max() < 0.01:
        return None
    paso, v = np.diff(c["t"], prepend=c["t"][0]), c["v"] / 3.6
    rumbo = np.cumsum(guinada * paso)
    if cerrado:
        vueltas = round(rumbo[-1] / (2 * np.pi))  # una, o ninguna si se cruza sobre sí mismo, como Suzuka
        rumbo = rumbo - (rumbo[-1] - vueltas * 2 * np.pi) * c["pos"]
    x, y = np.cumsum(v * np.cos(rumbo) * paso), np.cumsum(v * np.sin(rumbo) * paso)
    x, y = np.interp(pos, c["pos"], x), np.interp(pos, c["pos"], y)
    if cerrado:
        # Lo que falte para cerrar se reparte por toda la vuelta.
        x, y = x - (x[-1] - x[0]) * pos, y - (y[-1] - y[0]) * pos
    return x, y, True


class Mapas:
    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)

    def _archivo(self, juego, circuito):
        return self.carpeta / (hashlib.sha1(f"{juego}|{circuito}".encode("utf-8")).hexdigest()[:16] + ".npz")

    def aprender(self, juego, circuito, vuelta, largo, cerrado):
        """Con una vuelta limpia basta. Uno aproximado se cambia en cuanto haya uno bueno."""
        try:
            archivo = self._archivo(juego, circuito)
            if archivo.exists():
                with np.load(archivo) as d:
                    if not bool(d["aproximado"]) or "x" not in vuelta.crudo:
                        return
            f = forma(vuelta, largo, cerrado)
            if f:
                self.carpeta.mkdir(exist_ok=True)
                temporal = self.carpeta / "guardando.tmp"
                with open(temporal, "wb") as a:
                    np.savez_compressed(a, x=f[0].astype(np.float32), y=f[1].astype(np.float32), aproximado=f[2], cerrado=cerrado)
                temporal.replace(archivo)
        except Exception as e:
            # Sin dibujo todo lo demás sigue igual.
            print("No he podido dibujar este sitio:", repr(e))

    def leer(self, juego, circuito, espejo=False):
        """Encajado en un lienzo de 1000 de ancho como mucho."""
        try:
            with np.load(self._archivo(juego, circuito)) as d:
                x, y, aproximado, cerrado = d["x"].astype(float), d["y"].astype(float), bool(d["aproximado"]), bool(d["cerrado"])
        except Exception:
            return None
        x = -x if espejo else x
        x, y = x - x.min(), y - y.min()
        escala = min(1000 / max(x.max(), 1), 620 / max(y.max(), 1))
        return {"x": [round(v, 1) for v in (x * escala).tolist()], "y": [round(v, 1) for v in (y * escala).tolist()], "ancho": round(float(x.max() * escala)), "alto": round(float(y.max() * escala)),
                "aproximado": aproximado, "cerrado": cerrado}
