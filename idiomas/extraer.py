"""Saca de los programas los textos que se ven o se oyen. Lo que varía queda como {0}, {1}... Uso: python extraer.py > textos.txt"""
import ast
import re
from html import unescape
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "prueba"
LETRAS = re.compile(r"[a-záéíóúñü]{2,}", re.I)
# Lo que lee la IA, las órdenes a la base de datos y los nombres de campos no se enseñan a nadie.
FUERA = re.compile(r"SELECT|INSERT|UPDATE |CREATE |DELETE FROM|ALTER |PRAGMA|^[\w./:%-]+$|^\\\\|^--|^\s*$|https?:|\\b|\(\?|DataCorePlugin|Software\\|^[a-z_]+=|#version|uniform |^data:|application/|text/|charset", re.S)
PARA_LA_IA = {"INSTRUCCIONES", "MEMORIA", "EDITAR_PARADA", "EN_RALLY", "MOTIVOS", "SIN_IA", "ANTIGUAS", "HABITOS"}
FUNCIONES_IA = {"para_la_ia", "pedido_de_banco", "datos_para_la_ia", "resumen", "_resumen_del_tramo", "_neumaticos", "_rivales", "_danos", "_combustible", "habitos", "_abrir", "csv", "repaso_de_tramo", "informe_de_carrera", "main"}
SOLO_REGISTRO = {"print"}
SUELTAS = {"No", "Sin", "Con"}


def de_python(archivo):
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    salida, saltar = [], set()

    def anular(n):
        for x in ast.walk(n):
            saltar.add(id(x))

    for n in ast.walk(arbol):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
            saltar.add(id(n.body[0].value))
        if isinstance(n, ast.FunctionDef) and n.name in FUNCIONES_IA:
            anular(n)
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in PARA_LA_IA for t in n.targets):
            anular(n)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in SOLO_REGISTRO:
            anular(n)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("compile", "search", "sub", "fullmatch", "match", "split", "get", "strftime", "add_argument"):
            for a in n.args[:1]:
                anular(a)
        if isinstance(n, ast.JoinedStr):
            for v in n.values:
                if isinstance(v, ast.Constant):
                    saltar.add(id(v))
        if isinstance(n, ast.Subscript) or isinstance(n, ast.Compare):
            for h in ast.iter_child_nodes(n):
                if isinstance(h, ast.Constant):
                    saltar.add(id(h))
        if isinstance(n, ast.Dict):
            for k in n.keys:
                if isinstance(k, ast.Constant):
                    saltar.add(id(k))
    for n in ast.walk(arbol):
        if id(n) in saltar:
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            salida.append((n.lineno, n.value))
        elif isinstance(n, ast.JoinedStr):
            k, t = 0, ""
            for v in n.values:
                if isinstance(v, ast.Constant):
                    t += v.value
                else:
                    t += "{%d}" % k
                    k += 1
            salida.append((n.lineno, t))
    return [t for _, t in sorted(salida)]


def de_js(codigo):
    salida, i = [], 0

    def plantilla(i):
        t, k = "", 0
        while codigo[i] != "`":
            if codigo[i] == "\\":
                t += {"n": "\n"}.get(codigo[i + 1], codigo[i + 1])
                i += 2
            elif codigo[i:i + 2] == "${":
                i, t, k = expresion(i + 2, "}"), t + "{%d}" % k, k + 1
            else:
                t += codigo[i]
                i += 1
        salida.append(t)
        return i + 1

    def expresion(i, fin):
        hondo = 0
        while i < len(codigo):
            c = codigo[i]
            if c == fin and not hondo:
                return i + 1
            if c in "{":
                hondo += 1
            elif c == "}":
                hondo -= 1
            if c == '"':
                j = i + 1
                while codigo[j] != '"':
                    j += 2 if codigo[j] == "\\" else 1
                salida.append(codigo[i + 1:j].replace('\\"', '"').replace("\\n", "\n"))
                i = j + 1
            elif c == "`":
                i = plantilla(i + 1)
            elif codigo[i:i + 2] == "//" and codigo[i - 1] in " \n;":
                i = codigo.find("\n", i) if "\n" in codigo[i:] else len(codigo)
            elif c == "/" and re.search(r"[(,=:?&|]\s*$", codigo[max(0, i - 3):i]):
                j = i + 1
                while codigo[j] != "/":
                    j += 2 if codigo[j] == "\\" else 1
                i = j + 1
            else:
                i += 1
        return i

    expresion(0, "\0")
    return salida


def todos():
    vistos = []

    def mete(textos, suelto=False):
        for t in textos:
            t = re.sub(r"[ \t]*\n[ \t]+", " ", t).strip() if suelto else t.strip()
            if t and t not in vistos and LETRAS.search(re.sub(r"\{\d\}", "", t)) and (" " in t or t[:1].isupper() or suelto) and not FUERA.search(t if " " in t or "{" in t else t + " " if suelto or t[:1].isupper() else t):
                vistos.append(t)

    html = (RAIZ / "panel.html").read_text(encoding="utf-8")
    cuerpo = html[html.index("<body"):html.index("<script")]
    mete([unescape(x) for x in re.findall(r">([^<>]+)<", cuerpo)] + [unescape(x) for x in re.findall(r'(?:placeholder|aria-label|title)="([^"]+)"', cuerpo)], True)
    for guion in re.findall(r"<script>(.*?)</script>", html, re.S):
        mete(de_js(guion))
    for f in ("vida.js", "piloto.js", "sesiones.js", "pintor.js", "equipo.js"):
        mete(de_js((RAIZ / f).read_text(encoding="utf-8")))
    for f in sorted(RAIZ.glob("*.py")):
        if f.stem not in ("arrancar", "ajustes", "clonador_proceso", "idioma"):
            mete(de_python(f))
    return vistos


if __name__ == "__main__":
    for i, t in enumerate(todos()):
        print(f"{i}|{t}".replace("\n", "\\n"))
