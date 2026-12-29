"""Los números, en palabras y en los seis idiomas. Las voces con actores se inventan alguna cifra si las leen con dígitos."""
import re

U = {"es": "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve",
     "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen",
     "pt": "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove",
     "fr": "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf",
     "it": "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove",
     "de": "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn"}
D = {"es": "treinta cuarenta cincuenta sesenta setenta ochenta noventa", "en": "twenty thirty forty fifty sixty seventy eighty ninety", "pt": "vinte trinta quarenta cinquenta sessenta setenta oitenta noventa",
     "fr": "vingt trente quarante cinquante soixante", "it": "venti trenta quaranta cinquanta sessanta settanta ottanta novanta", "de": "zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig"}
C = {"es": "ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos", "pt": "cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos"}
U, D, C = ({k: v.split() for k, v in t.items()} for t in (U, D, C))
COMA = {"es": "coma", "en": "point", "pt": "vírgula", "fr": "virgule", "it": "virgola", "de": "Komma"}
MENOS = {"es": "menos", "en": "minus", "pt": "menos", "fr": "moins", "it": "meno", "de": "minus"}
SIGNOS = {"es": ("por ciento", "grados"), "en": ("percent", "degrees"), "pt": ("por cento", "graus"), "fr": ("pour cent", "degrés"), "it": ("per cento", "gradi"), "de": ("Prozent", "Grad")}


def _cien(n, l):
    u, d = U[l], D[l]
    if n < len(u):
        return u[n]
    if l == "fr" and n >= 60:
        base, resto = (60, n - 60) if n < 80 else (80, n - 80)
        cabeza = "soixante" if base == 60 else "quatre-vingt"
        if not resto:
            return cabeza + ("s" if base == 80 else "")
        return cabeza + (" et " if base == 60 and resto in (1, 11) else "-") + u[resto]
    diez, uno = d[n // 10 - (3 if l == "es" else 2)], n % 10
    if not uno:
        return diez
    if l == "de":
        return ("ein" if uno == 1 else u[uno]) + "und" + diez
    if l == "it":
        return (diez[:-1] if uno in (1, 8) else diez) + ("tré" if uno == 3 else u[uno])
    return diez + {"es": " y ", "en": "-", "pt": " e ", "fr": " et " if uno == 1 else "-"}[l] + u[uno]


def _mil(n, l):
    if n < 100:
        return _cien(n, l)
    c, r = divmod(n, 100)
    if l in C:
        if n == 100:
            return {"es": "cien", "pt": "cem"}[l]
        return C[l][c - 1] + ((" e " if l == "pt" else " ") + _cien(r, l) if r else "")
    uno = {"en": "one ", "fr": "", "it": "", "de": "ein"}[l]
    cabeza = (uno if c == 1 else U[l][c] + (" " if l in ("en", "fr") else "")) + {"en": "hundred", "fr": "cent" + ("s" if c > 1 and not r else ""), "it": "cento", "de": "hundert"}[l]
    return cabeza + ({"en": " and ", "fr": " ", "it": "", "de": ""}[l] + _cien(r, l) if r else "")


def entero(n, l):
    """Hasta 999.999, que aquí sobra. Más allá se deja como está."""
    if n > 999_999:
        return str(n)
    if n < 1000:
        return _mil(n, l)
    m, r = divmod(n, 1000)
    mil = {"es": "mil", "en": "one thousand", "pt": "mil", "fr": "mille", "it": "mille", "de": "eintausend"}[l] if m == 1 else _mil(m, l) + {"es": " mil", "en": " thousand", "pt": " mil", "fr": " mille", "it": "mila", "de": "tausend"}[l]
    return mil + (("" if l in ("it", "de") else " e " if l == "pt" and (r < 100 or r % 100 == 0) else " ") + _mil(r, l) if r else "")


def en_palabras(texto, l):
    if l not in U:
        return texto

    def uno(m):
        signo, cifra, decimales, unidad = m[1], m[2], m[3], m[4] or ""
        n = int(cifra)
        dicho = entero(n, l) if len(cifra) == 1 or cifra[0] != "0" else " ".join(U[l][int(x)] for x in cifra)
        if decimales:
            dicho += f" {COMA[l]} " + (entero(int(decimales), l) if len(decimales) < 3 and decimales[0] != "0" and l != "en" else " ".join(U[l][int(x)] for x in decimales))
        elif n % 10 == 1 and n % 100 != 11 and not unidad:
            # «una vuelta», «veintiún litros», «un segundo»: depende de lo que venga detrás.
            sigue = re.match(r"\s+([^\W\d]+)", texto[m.end():])
            if sigue and l == "es" and sigue[1].lower() not in ("con", "y", "a", "de", "en", "por", "o", "para", "que", "más"):
                dicho = dicho[:-3] + ("una" if re.search(r"as?$", sigue[1].lower()) else "ún" if n > 20 and n < 30 else "un")
            elif sigue and n == 1 and l in ("it", "de") and sigue[1].lower() not in ("e", "und", "a", "con", "mit"):
                dicho = {"it": "un", "de": "ein"}[l]
        return (MENOS[l] + " " if signo else "") + dicho + (" " + SIGNOS[l]["%°".index(unidad)] if unidad else "")

    return re.sub(r"(?<![\w.,])([-−]?)(\d+)(?:[.,](\d+))?\s?([%°]?)(?![\w])", uno, re.sub(r"(?<=\d)[.](?=\d{3}(?!\d))", "", texto) if l != "en" else re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", texto))
