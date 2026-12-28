"""Junta las traducciones en prueba/idiomas.json. textos.txt es la lista con la que se tradujo t1 y t2; sueltos.txt lleva el texto en español en la primera columna."""
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LENGUAS = ["en", "pt", "fr", "it", "de"]


def huecos(t):
    return sorted(re.findall(r"\{\w+#?\}", t))


def main():
    originales = {}
    for linea in (AQUI / "textos.txt").read_text(encoding="utf-8").splitlines():
        n, _, t = linea.partition("|")
        originales[n] = t.replace("\\n", "\n")
    tabla, mal = {}, []
    for archivo in ("t1.txt", "t2.txt", "sueltos.txt"):
        for linea in (AQUI / archivo).read_text(encoding="utf-8").splitlines():
            if not linea.strip():
                continue
            clave, *resto = linea.split("|")
            origen = originales[clave] if archivo != "sueltos.txt" else clave
            if len(resto) != 5:
                mal.append(f"{archivo}: {len(resto)} columnas: {linea[:70]}")
                continue
            # En la traducción, {0#} exige que ahí vaya un número: también en el original.
            for h in set(re.findall(r"\{(\d)#\}", resto[0])):
                origen = origen.replace("{%s}" % h, "{%s#}" % h)
            for l, t in zip(LENGUAS, resto):
                if huecos(t) != huecos(origen):
                    mal.append(f"{l}: {origen[:60]!r} -> {t[:60]!r}")
            tabla[origen] = resto
            if origen.endswith(":"):
                tabla.setdefault(origen + " {0}", [t + " {0}" for t in resto])
    # Muchas veces el programa junta frases sueltas: las de varias frases sirven también de una en una.
    corte = re.compile(r"(?<=[.!?…])\s+(?=[¡¿«\"“„A-ZÁÉÍÓÚÑÄÖÜÇÀÈÊ0-9{])")
    for origen, traducciones in list(tabla.items()):
        partes = corte.split(origen)
        otras = [corte.split(t) for t in traducciones]
        if len(partes) > 1 and all(len(o) == len(partes) and all(huecos(a) == huecos(b) for a, b in zip(partes, o)) for o in otras):
            for i, p in enumerate(partes):
                if len(re.sub(r"\{\w+#?\}", "", p)) > 6:
                    tabla.setdefault(p, [o[i] for o in otras])
    print("\n".join(mal) or "todo cuadra")
    (AQUI.parent / "prueba" / "idiomas.json").write_text(json.dumps({"lenguas": LENGUAS, "textos": tabla}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(tabla), "textos en", len(LENGUAS), "idiomas")


main()
