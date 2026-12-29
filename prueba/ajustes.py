"""Leer y guardar ajustes sin que un archivo a medias (un apagón, el disco lleno) impida arrancar."""
import json
import os
import threading
from pathlib import Path


_avisados = set()
_guardando = threading.Lock()


def _avisar(archivo, motivo):
    nombre = Path(archivo).name
    if nombre not in _avisados:
        _avisados.add(nombre)
        print(f"El ajuste {nombre} {motivo}. Uso el valor de fábrica.")


def leer(archivo, defecto=""):
    try:
        return Path(archivo).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return defecto
    except (OSError, UnicodeDecodeError) as e:
        _avisar(archivo, f"no se puede leer ({e})")
        return defecto


def leer_json(archivo, defecto, tipo=None):
    """tipo: la clase que debe tener lo leído; si no coincide, se usa el valor de fábrica."""
    texto = leer(archivo)
    if not texto:
        return defecto
    try:
        valor = json.loads(texto)
    except ValueError:
        valor = None
    if valor is None or tipo and not isinstance(valor, tipo):
        _avisar(archivo, "estaba dañado")
        return defecto
    return valor


def de_texto(texto, defecto, tipo):
    """JSON que llega de fuera: si no vale, el valor de fábrica."""
    try:
        valor = json.loads(texto)
    except ValueError:
        return defecto
    return valor if isinstance(valor, tipo) else defecto


def guardar(archivo, texto):
    """Escribe aparte y cambia de golpe: o queda el valor viejo o el nuevo, nunca medio."""
    archivo = Path(archivo)
    # Dos cambios a la vez, como dos mandos movidos seguidos, no deben pelearse por el mismo archivo a medias.
    with _guardando:
        temporal = archivo.with_name(archivo.name + ".tmp")
        temporal.write_text(texto, encoding="utf-8")
        os.replace(temporal, archivo)


def guardar_json(archivo, valor):
    guardar(archivo, json.dumps(valor, ensure_ascii=False))
