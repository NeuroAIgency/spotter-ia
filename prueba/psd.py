"""Leer las capas de un archivo de Photoshop: lo justo para las plantillas de Le Mans Ultimate (RGB de 8 bits). Solo lee, y comprueba cada tamaño: el archivo viene de fuera."""
import struct
import zlib

import numpy as np

LADO = 16384   # más grande que esto no es una plantilla


class NoVale(ValueError):
    pass


class Capa:
    def __init__(self, nombre, caja, canales, opacidad, visible, grupo, ajuste, caja_mascara, fondo_mascara, modo="norm"):
        self.modo = modo
        self.nombre, self.caja, self.canales, self.opacidad, self.visible = nombre, caja, canales, opacidad, visible
        self.grupo, self.ajuste, self.caja_mascara, self.fondo_mascara = grupo, ajuste, caja_mascara, fondo_mascara
        self.hijas = []

    def __repr__(self):
        return f"<{self.nombre!r} {'grupo ' + str(len(self.hijas)) if self.grupo else self.ajuste or self.caja}>"


class Psd:
    def __init__(self, datos):
        self.d = memoryview(datos)
        if len(self.d) < 40 or bytes(self.d[:4]) != b"8BPS":
            raise NoVale("No es un archivo de Photoshop.")
        version, _, self.alto, self.ancho, bits, modo = struct.unpack(">H6xHIIHH", self.d[4:26])
        if version != 1 or bits != 8 or modo != 3 or not 0 < self.alto <= LADO or not 0 < self.ancho <= LADO:
            raise NoVale("Esa plantilla no viene en RGB de 8 bits.")
        i = 26
        for _ in range(2):   # la paleta y los recursos no hacen falta
            i += 4 + self._u32(i)
        self.capas = self._leer_capas(i + 4, self._u32(i))

    def _u32(self, i):
        return struct.unpack_from(">I", self.d, i)[0]

    def _leer_capas(self, i, largo):
        if largo < 6:
            return []
        i += 4
        cuantas = abs(struct.unpack_from(">h", self.d, i)[0])
        i += 2
        fichas = []
        for _ in range(cuantas):
            arriba, izq, abajo, der, n = struct.unpack_from(">iiiiH", self.d, i)
            i += 18
            canales = [struct.unpack_from(">hI", self.d, i + 6 * k) for k in range(n)]
            i += 6 * n
            if bytes(self.d[i:i + 4]) != b"8BIM":
                raise NoVale("La plantilla está dañada.")
            modo_c, opacidad, marcas = bytes(self.d[i + 4:i + 8]).decode("latin-1"), self.d[i + 8], self.d[i + 10]
            extra = self._u32(i + 12)
            i += 16
            fin = i + extra
            m = self._u32(i)
            caja_m, fondo_m = None, 0
            if m >= 18:
                a, b, c, e, fondo_m, marcas_m = struct.unpack_from(">iiiiBB", self.d, i + 4)
                caja_m = None if marcas_m & 2 else (a, b, c, e)
            j = i + 4 + m
            j += 4 + self._u32(j)
            largo_n = self.d[j]
            nombre = bytes(self.d[j + 1:j + 1 + largo_n]).decode("mac_roman", "replace")
            j += (1 + largo_n + 3) // 4 * 4
            grupo, ajuste = 0, ""
            while j + 12 <= fin:
                clave, tam = bytes(self.d[j + 4:j + 8]).decode("latin-1"), self._u32(j + 8)
                cuerpo = self.d[j + 12:j + 12 + tam]
                if clave == "luni" and tam >= 4:
                    nombre = bytes(cuerpo[4:4 + 2 * struct.unpack(">I", cuerpo[:4])[0]]).decode("utf-16-be", "replace").rstrip("\0")
                elif clave in ("lsct", "lsdk") and tam >= 4:
                    grupo = struct.unpack(">I", cuerpo[:4])[0]
                elif clave in ("levl", "curv", "hue2", "brit", "expA", "blnc", "selc", "mixr", "phfl", "CgEd", "vibA"):
                    ajuste = clave
                    if clave == "levl":
                        ajuste = ("levl", *struct.unpack_from(">HHHHH", cuerpo, 2)) if tam >= 12 else ""
                j += 12 + (tam + 1) // 2 * 2
            i = fin
            fichas.append((nombre, (arriba, izq, abajo, der), canales, opacidad, not marcas & 2, grupo, ajuste, caja_m, fondo_m, modo_c))
        capas, pila = [], [[]]
        for nombre, caja, canales, opacidad, visible, grupo, ajuste, caja_m, fondo_m, modo_c in fichas:
            sitios = {}
            for cual, largo_c in canales:
                sitios[cual] = (i, largo_c)
                i += largo_c
            if i > len(self.d):
                raise NoVale("La plantilla está dañada.")
            capa = Capa(nombre, caja, sitios, opacidad, visible, grupo in (1, 2), ajuste, caja_m, fondo_m, modo_c)
            if grupo == 3:          # el fondo de un grupo: lo que viene después va dentro
                pila.append([])
            elif grupo in (1, 2):   # su cabecera
                capa.hijas = pila.pop() if len(pila) > 1 else []
                pila[-1].append(capa)
            else:
                pila[-1].append(capa)
        for suelto in pila:
            capas += suelto
        return capas

    # --- los puntos ---------------------------------------------------------------------------
    def canal(self, capa, cual):
        """Ese canal de la capa, del tamaño de su caja, o None. cual: 0, 1 y 2 el color, -1 la transparencia y -2 la máscara."""
        if cual not in capa.canales:
            return None
        arriba, izq, abajo, der = capa.caja_mascara or (0, 0, 0, 0) if cual == -2 else capa.caja
        alto, ancho = abajo - arriba, der - izq
        if alto <= 0 or ancho <= 0 or alto > LADO * 2 or ancho > LADO * 2:
            return None
        i, largo = capa.canales[cual]
        if largo < 2:
            return None
        como, crudo = struct.unpack_from(">H", self.d, i)[0], self.d[i + 2:i + largo]
        if como == 0:
            datos = np.frombuffer(crudo[:alto * ancho], np.uint8)
        elif como == 1:
            datos = self._packbits(crudo, alto, ancho)
        elif como in (2, 3):
            datos = np.frombuffer(zlib.decompressobj().decompress(bytes(crudo), alto * ancho), np.uint8)
        else:
            raise NoVale("La plantilla está dañada.")
        if len(datos) != alto * ancho:
            raise NoVale("La plantilla está dañada.")
        datos = datos.reshape(alto, ancho)
        return np.cumsum(datos, axis=1, dtype=np.uint8) if como == 3 else datos

    @staticmethod
    def _packbits(crudo, alto, ancho):
        largos = struct.unpack_from(f">{alto}H", crudo, 0)
        salida, i, b = np.zeros(alto * ancho, np.uint8), 2 * alto, bytes(crudo)
        vista, hechas = memoryview(salida), {}
        for y, largo in enumerate(largos):
            fila = b[i:i + largo]
            i += largo
            if fila not in hechas:   # en una plantilla hay miles de filas iguales
                r, k, n = bytearray(), 0, len(fila)
                while k < n:
                    c = fila[k]
                    if c < 128:
                        r += fila[k + 1:k + 2 + c]
                        k += 2 + c
                    elif c > 128:
                        r += fila[k + 1:k + 2] * (257 - c)
                        k += 2
                    else:
                        k += 1
                if len(r) != ancho:
                    raise NoVale("La plantilla está dañada.")
                if len(hechas) > 64:
                    hechas.clear()
                hechas[fila] = r
            vista[y * ancho:(y + 1) * ancho] = hechas[fila]
        return salida

    def pintar(self, capa):
        """(color de 0 a 255, transparencia de 0 a 1) de una capa, a tamaño completo, o None si está vacía."""
        r = [self.canal(capa, k) for k in (0, 1, 2)]
        if any(c is None for c in r):
            return None
        a = self.canal(capa, -1)
        alfa = np.ones(r[0].shape, np.float32) if a is None else a.astype(np.float32) / 255
        color, tapa = np.zeros((self.alto, self.ancho, 3), np.uint8), np.zeros((self.alto, self.ancho), np.float32)
        arriba, izq, abajo, der = capa.caja
        y0, x0, y1, x1 = max(0, arriba), max(0, izq), min(self.alto, abajo), min(self.ancho, der)
        if y0 >= y1 or x0 >= x1:
            return None
        dentro = (slice(y0 - arriba, y1 - arriba), slice(x0 - izq, x1 - izq))
        color[y0:y1, x0:x1] = np.dstack([c[dentro] for c in r])
        tapa[y0:y1, x0:x1] = alfa[dentro]
        return color, tapa * self.mascara(capa) * (capa.opacidad / 255)

    def mascara(self, capa):
        """Lo que deja ver su máscara, de 0 a 1. Sin máscara, todo."""
        m = self.canal(capa, -2) if capa.caja_mascara else None
        if m is None:
            return 1.0 if capa.caja_mascara is None else capa.fondo_mascara / 255
        r = np.full((self.alto, self.ancho), capa.fondo_mascara / 255, np.float32)
        arriba, izq, abajo, der = capa.caja_mascara
        y0, x0, y1, x1 = max(0, arriba), max(0, izq), min(self.alto, abajo), min(self.ancho, der)
        if y0 < y1 and x0 < x1:
            r[y0:y1, x0:x1] = m[y0 - arriba:y1 - arriba, x0 - izq:x1 - izq].astype(np.float32) / 255
        return r

    def componer(self, capas, sobre=None):
        """Unas capas encima de otras, como en Photoshop, con los modos normal, multiplicar y trama. Devuelve (color, transparencia)."""
        color, tapa = sobre or (np.zeros((self.alto, self.ancho, 3), np.float32), np.zeros((self.alto, self.ancho), np.float32))
        for c in capas:
            if not c.visible:
                continue
            if c.grupo:
                p, a = self.componer(c.hijas)
                a = a * self.mascara(c) * (c.opacidad / 255)
            elif c.ajuste:
                if isinstance(c.ajuste, tuple):   # niveles: el juego los usa para dejar aire por arriba y por abajo
                    _, e0, e1, s0, s1, gamma = c.ajuste
                    x = np.clip((color - e0) / max(1, e1 - e0), 0, 1) ** (100 / max(1, gamma))
                    color = s0 + x * (float(s1) - s0)
                continue
            else:
                pintada = self.pintar(c)
                if pintada is None:
                    continue
                p, a = pintada
            if c.modo in ("mul ", "scrn"):   # sombras y brillos dibujados encima
                mezcla = p * color / 255 if c.modo == "mul " else 255 - (255 - p) * (255 - color) / 255
                p = p * (1 - tapa[..., None]) + mezcla * tapa[..., None]
            total = a + tapa * (1 - a)
            k = np.divide(a, total, out=np.zeros_like(total), where=total > 0)[..., None]
            color, tapa = p * k + color * (1 - k), total
        return color, tapa
