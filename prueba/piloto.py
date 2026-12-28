"""Lo que el ingeniero recuerda del piloto: sesiones, récords, notas, puntos débiles y evolución."""
import shutil
import sqlite3
import statistics
import threading
import time
from pathlib import Path

import mapa
import memoria
import rivales
import simhub
from tramo import coma, lugar

FACETAS = {
    "ritmo": ("Ritmo", "Tu mejor vuelta frente a la del más rápido de tu clase. Igualarlo es 100; a un 1 % de distancia, 90."),
    "consistencia": ("Consistencia", "Lo parecidas que son tus vueltas limpias entre sí."),
    "frenada": ("Frenada", "Si frenas siempre en el mismo sitio. Variar 5 metros es un 87; 20 metros, un 50."),
    "neumaticos": ("Neumáticos", "Cuánto ritmo pierdes a lo largo de una tanda de 6 vueltas o más."),
    "defensa": ("Defensa", "Veces que aguantas la posición con un rival a menos de un segundo detrás."),
    "adelantamientos": ("Adelantamientos", "Veces que completas el adelantamiento cuando tienes a un rival a menos de un segundo delante."),
}
DE_SESION = ("ritmo", "consistencia", "frenada", "neumaticos")
DUELOS = {"defensa": "defensa", "adelantamientos": "ataque"}
RECIENTES = 10
MINIMO_DUELOS = 3
MAXIMO_NOTAS = 30


def limitar(x):
    return max(0.0, min(100.0, x))


def clave_piloto(o):
    return o.get("Id") or o.get("CarNumber") or o.get("Name")


class Duelos:
    """Sigue los mano a mano con el rival del puesto de delante y el de detrás."""

    def __init__(self):
        self.abiertos = {}

    def seguir(self, lector, ahora):
        yo = next((o for o in lector.rivales if o.get("IsPlayer")), None)
        n = lector.datos["NewData"]
        if not yo or not yo.get("Position") or n.get("IsInPitLane") or n.get("IsInPit"):
            self.abiertos = {}
            return []
        por_clave = {clave_piloto(o): o for o in lector.rivales}
        for tipo, puesto in (("ataque", yo["Position"] - 1), ("defensa", yo["Position"] + 1)):
            rival = lector.rival_en_puesto(puesto)
            if rival and self._cerca(rival, 1.0) and (tipo, clave_piloto(rival)) not in self.abiertos:
                self.abiertos[tipo, clave_piloto(rival)] = {"desde": ahora, "lejos": None, "cambio": None}
        acabados = []
        for (tipo, clave), d in list(self.abiertos.items()):
            rival = por_clave.get(clave)
            if rival is None or rival.get("IsCarInPitLane") or rival.get("IsCarInPit"):
                del self.abiertos[tipo, clave]
                continue
            cambiado = (yo["Position"] < rival["Position"]) == (tipo == "ataque")
            d["cambio"] = (d["cambio"] or ahora) if cambiado else None
            d["lejos"] = (d["lejos"] or ahora) if not self._cerca(rival, 2.0) else None
            if d["cambio"] and ahora - d["cambio"] >= 2:
                ganado = tipo == "ataque"
            elif d["lejos"] and ahora - d["lejos"] >= 3 or tipo == "defensa" and ahora - d["desde"] >= 90:
                ganado = tipo == "defensa"
            else:
                continue
            del self.abiertos[tipo, clave]
            # Un roce de menos de tres segundos no es un duelo, salvo que cambie la posición.
            if d["cambio"] or ahora - d["desde"] >= 6:
                acabados.append((tipo, ganado, rival.get("Name") or ""))
        return acabados

    @staticmethod
    def _cerca(rival, segundos):
        hueco = rival.get("RelativeGapToPlayer")
        return hueco is not None and abs(hueco) <= segundos


def nota_ritmo(lector, mejor):
    yo = next((o for o in lector.rivales if o.get("IsPlayer")), None)
    if not yo or not mejor:
        return None
    otros = [simhub.segundos(o.get("BestLapTime")) for o in lector.rivales
             if not o.get("IsPlayer") and o.get("CarClass") == yo.get("CarClass")]
    otros = [t for t in otros if t > 0]
    return limitar(100 - (mejor / min(otros) - 1) * 1000) if len(otros) >= 2 else None


def nota_consistencia(tiempos):
    if len(tiempos) < 4:
        return None
    buenos = [t for t in tiempos if t <= 1.07 * min(tiempos)]
    if len(buenos) < 4:
        return None
    return limitar(100 - 30 * 100 * statistics.pstdev(buenos) / statistics.mean(buenos))


def nota_frenada(metros):
    return None if metros is None else limitar(100 - 2.5 * metros)


def nota_neumaticos(tanda):
    if len(tanda) < 6:
        return None
    # Pendiente robusta: una vuelta mala suelta no debe hundir la nota.
    pendientes = [(b - a) / (j - i) for i, a in enumerate(tanda) for j, b in enumerate(tanda) if j > i]
    return limitar(90 - 200 * 100 * statistics.median(pendientes) / statistics.mean(tanda))


class Piloto:
    def __init__(self, archivo):
        self.cerrojo = threading.RLock()
        archivo = Path(archivo)
        self.copia = archivo.with_name(archivo.stem + "_copia.db")
        try:
            self._abrir(archivo)
        except sqlite3.DatabaseError as e:
            if type(e) is not sqlite3.DatabaseError:
                raise  # ocupada o sin permiso: el archivo está bien
            self._recuperar(archivo)
        self.actual = None
        self.memoria = memoria.Memoria(self._sql, self._cambiar, self._varios)
        self.rivales = rivales.Rivales(self._sql, self._cambiar, self._varios)
        self.mapas = mapa.Mapas(archivo.with_name("mapas"))
        self.duelos = Duelos()
        self.a_ciegas = lambda: False   # en una prueba a ciegas, las vueltas no son de ningún reglaje del historial
        self.nombre_juego = ""
        self._cache = None
        self._copiar()

    def _recuperar(self, archivo):
        """Si se ha dañado, se aparta y se sigue con la última copia, o con una nueva."""
        self.base.close()
        for resto in ("-wal", "-shm"):
            Path(str(archivo) + resto).unlink(missing_ok=True)
        archivo.replace(archivo.with_name(f"{archivo.stem}_danado_{time.strftime('%Y%m%d_%H%M%S')}.db"))
        if self.copia.exists():
            shutil.copy2(self.copia, archivo)
        print("El historial del piloto estaba dañado." + (" He recuperado la última copia." if self.copia.exists() else " Empiezo uno nuevo."))
        try:
            self._abrir(archivo)
        except sqlite3.DatabaseError:
            self.base.close()
            archivo.unlink()
            self._abrir(archivo)

    def _copiar(self):
        if self.copia.exists() and time.time() - self.copia.stat().st_mtime < 86400:
            return
        try:
            temporal = self.copia.with_suffix(".tmp")
            temporal.unlink(missing_ok=True)
            destino = sqlite3.connect(str(temporal))
            self.base.backup(destino)
            destino.close()
            temporal.replace(self.copia)
        except (OSError, sqlite3.Error) as e:
            print("No he podido copiar el historial del piloto:", e)

    def _abrir(self, archivo):
        self.base = sqlite3.connect(str(archivo), check_same_thread=False, isolation_level=None)
        self.base.row_factory = sqlite3.Row
        self.base.executescript("""
            PRAGMA journal_mode = WAL;
            CREATE TABLE IF NOT EXISTS sesiones (id INTEGER PRIMARY KEY, hora REAL, juego TEXT, coche TEXT, circuito TEXT, tipo TEXT,
                ritmo REAL, consistencia REAL, frenada REAL, neumaticos REAL, puesto INTEGER, coches INTEGER, acabada INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS vueltas (id INTEGER PRIMARY KEY, sesion INTEGER, hora REAL, tiempo REAL, valida INTEGER);
            CREATE TABLE IF NOT EXISTS perdidas (sesion INTEGER, curva INTEGER, segundos REAL);
            CREATE TABLE IF NOT EXISTS curvas (sesion INTEGER, metros INTEGER, sitio INTEGER, vueltas INTEGER, segundos REAL, trompos INTEGER, tarde REAL, antes REAL, lento REAL,
                PRIMARY KEY (sesion, metros)) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS rivales (sesion INTEGER, clave TEXT, nombre TEXT, coche TEXT, clase TEXT, puesto INTEGER, mio INTEGER, mejor REAL, mi_mejor REAL, ritmo INTEGER, regularidad INTEGER, irating INTEGER,
                PRIMARY KEY (sesion, clave)) WITHOUT ROWID;
            CREATE INDEX IF NOT EXISTS por_rival ON rivales (clave);
            CREATE TABLE IF NOT EXISTS nombres (juego TEXT, circuito TEXT, metros INTEGER, nombre TEXT);
            CREATE TABLE IF NOT EXISTS duelos (id INTEGER PRIMARY KEY, sesion INTEGER, hora REAL, tipo TEXT, ganado INTEGER, rival TEXT);
            CREATE TABLE IF NOT EXISTS reglajes (id INTEGER PRIMARY KEY, hora REAL, juego TEXT, coche TEXT, circuito TEXT, texto TEXT,
                antes REAL, despues REAL);
            CREATE TABLE IF NOT EXISTS paradas (hora REAL, juego TEXT, circuito TEXT, transito REAL, parado REAL, mia INTEGER);
            CREATE TABLE IF NOT EXISTS notas (id INTEGER PRIMARY KEY, hora REAL, texto TEXT);
            CREATE TABLE IF NOT EXISTS ajustes (nombre TEXT PRIMARY KEY, valor TEXT);
            CREATE INDEX IF NOT EXISTS por_sesion ON vueltas (sesion);""")
        for tabla, columna in (("sesiones", "salida INTEGER"), ("sesiones", "informe TEXT"), ("sesiones", "largo REAL"), ("sesiones", "archivo TEXT"), ("curvas", "entrada REAL DEFAULT 0"), ("vueltas", "puesto INTEGER"),
                               ("reglajes", "vueltas INTEGER"), ("reglajes", "aire INTEGER"), ("reglajes", "pista INTEGER"), ("reglajes", "sensacion TEXT")):
            if columna.split()[0] not in [f["name"] for f in self.base.execute(f"PRAGMA table_info({tabla})")]:
                self.base.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna}")

    def _sql(self, orden, *datos):
        with self.cerrojo:
            return self.base.execute(orden, datos).fetchall()

    def _cambiar(self, orden, *datos):
        with self.cerrojo:
            self._cache = None
            return self.base.execute(orden, datos).lastrowid

    def _varios(self, orden, filas):
        """Todas de una vez: una a una, cada vuelta haría esperar al disco veinte veces."""
        with self.cerrojo:
            self._cache = None
            self.base.execute("BEGIN")
            try:
                self.base.executemany(orden, filas)
            finally:
                self.base.execute("COMMIT")

    # --- mientras se conduce ----------------------------------------------------
    def muestra(self, lector, vuelta, conduccion, ahora):
        """Devuelve lo que merece decirse: [("reencuentro" | "record", texto)]."""
        if not lector.jugando():
            return []
        g, n = lector.datos, lector.datos["NewData"]
        if g.get("GameReplay") or g.get("GamePaused") or n.get("Spectating"):
            return []
        self.nombre_juego = n.get("PlayerName") or self.nombre_juego
        if lector.rally:
            return self._muestra_de_rally(lector, vuelta, conduccion)
        circuito = " ".join(x for x in (n.get("TrackName"), n.get("TrackConfig")) if x)
        clave = (g.get("SessionId"), g.get("GameName"), n.get("CarModel"), circuito, n.get("SessionTypeName"))
        decir = []
        if self.actual is None or self.actual["clave"] != clave:
            nuevo_sitio = self.actual is None or self.actual["clave"][1:4] != clave[1:4]
            self.actual = {"clave": clave, "id": None, "tiempos": [], "tanda": []}
            self.duelos = Duelos()
            conduccion.nombres = self.memoria.nombres(clave[1], circuito)
            if nuevo_sitio and n.get("CarModel") and circuito:
                texto = self.reencuentro(*clave[1:4])
                if texto:
                    decir.append(("reencuentro", texto))
        carrera = "race" in (n.get("SessionTypeName") or "").lower()
        if n.get("IsInPitLane") or n.get("IsInPit"):
            self.actual["tanda"] = []
        if vuelta:
            decir += self._vuelta(lector, vuelta, conduccion)
        if carrera:
            r = self.rivales
            r.seguir(lector, self.actual["id"], ahora)
            # En la parrilla o nada más verlos, pero nunca con la carrera ya lanzada.
            if not r.presentado and len(lector.rivales) > 1 and not n.get("CompletedLaps"):
                r.presentado = True
                texto = r.presentacion(lector, circuito, self.actual["id"], time.time()) if (n.get("SpeedKmh") or 0) < 60 else ""
                if texto:
                    decir.append(("rivales", texto))
            for tipo, ganado, rival in self.duelos.seguir(lector, ahora):
                self._cambiar("INSERT INTO duelos (sesion, hora, tipo, ganado, rival) VALUES (?,?,?,?,?)",
                              self._sesion(), time.time(), tipo, int(ganado), rival)
            if n.get("Flag_Checkered") and self.actual["id"]:
                self._cambiar("UPDATE sesiones SET puesto=?, coches=?, acabada=1 WHERE id=? AND acabada=0",
                              n.get("Position"), len(lector.rivales), self.actual["id"])
        return decir

    def _muestra_de_rally(self, lector, pasada, conduccion):
        """Todas las pasadas seguidas al mismo tramo con el mismo coche son una sesión, aunque el juego abra otra en cada salida."""
        t, decir = lector.tramo, []
        clave = (None, *t.clave, "Rally")
        if self.actual is None or self.actual["clave"] != clave:
            self.actual = {"clave": clave, "id": None, "tiempos": [], "tanda": [], "anterior": None}
            self.duelos = Duelos()
        if "llegada" in t.sucesos:
            decir.append(("reencuentro", self.presentar(t)))
        if pasada:
            decir += self._vuelta(lector, pasada, conduccion)
        return decir

    def presentar(self, t):
        texto = t.corto + ("." if t.corto.startswith("Tramo de") or not t.largo else f", {coma(t.largo / 1000)} kilómetros.")
        record = self.record(*t.clave)
        if not record:
            return texto
        recuerdo = self.memoria.al_llegar(t.clave, time.time())
        sitio = None if recuerdo else self.curva_debil(*t.clave)
        return texto + f" Tu mejor tiempo es {simhub.hablado(record)}." + (" " + recuerdo if recuerdo else f" Se te suele ir hacia el {lugar(sitio, True)}." if sitio else "")

    def _sesion(self):
        if self.actual["id"] is None:
            _, juego, coche, circuito, tipo = self.actual["clave"]
            self.actual["id"] = self._cambiar("INSERT INTO sesiones (hora, juego, coche, circuito, tipo) VALUES (?,?,?,?,?)",
                                              time.time(), juego, coche, circuito, tipo)
        return self.actual["id"]

    def _vuelta(self, lector, vuelta, conduccion):
        a = self.actual
        # El tiempo oficial del juego manda; el medido solo lo sustituye si aún no ha llegado.
        oficial = simhub.segundos(lector.datos["NewData"].get("LastLapTime"))
        tiempo = oficial if abs(oficial - vuelta.tiempo) < 1.5 and not lector.rally else vuelta.tiempo
        _, juego, coche, circuito, _ = a["clave"]
        # Solo es récord si mejora lo de otros días; si no, en un circuito nuevo lo sería cada vuelta.
        anterior, hoy = self.record(juego, coche, circuito, salvo=a["id"]), min(a["tiempos"], default=1e9)
        a["anterior"] = min(anterior or 1e9, hoy) if anterior or a["tiempos"] else None
        self._cambiar("INSERT INTO vueltas (sesion, hora, tiempo, valida, puesto) VALUES (?,?,?,?,?)", self._sesion(), time.time(), tiempo,
                      int(vuelta.valida), lector.datos["NewData"].get("Position") or None)
        for curva, segundos, *_ in conduccion.perdidas(vuelta)[:3]:
            if segundos > 0.05:
                self._cambiar("INSERT INTO perdidas VALUES (?,?,?)", a["id"], curva, segundos)
        self.memoria.apuntar(a["id"], conduccion.medidas(vuelta), conduccion.largo, conduccion.archivo())
        if vuelta.crudo is not None:
            self.mapas.aprender(juego, circuito, vuelta, conduccion.largo, not lector.rally)
        a["tiempos"].append(tiempo)
        a["tanda"].append(tiempo)
        notas = {"ritmo": nota_ritmo(lector, min(a["tiempos"])), "consistencia": nota_consistencia(a["tiempos"]),
                 "frenada": nota_frenada(conduccion.variacion_de_frenada(lector.datos["NewData"].get("TrackLength") or 0)),
                 "neumaticos": None if lector.rally else nota_neumaticos(a["tanda"])}
        for faceta, nota in notas.items():
            if nota is not None:
                self._cambiar(f"UPDATE sesiones SET {faceta}=? WHERE id=?", nota, a["id"])
        if vuelta.valida and not self.a_ciegas():
            # Con el mejor tiempo se guarda el calor que hacía: sin eso, dos reglajes de días distintos no se comparan bien.
            n = lector.datos["NewData"]
            self._cambiar("UPDATE reglajes SET vueltas=COALESCE(vueltas, 0)+1, aire=CASE WHEN ?1 < COALESCE(despues, 1e9) THEN ?2 ELSE aire END, "
                          "pista=CASE WHEN ?1 < COALESCE(despues, 1e9) THEN ?3 ELSE pista END, despues=MIN(COALESCE(despues, 1e9), ?1) "
                          "WHERE id=(SELECT MAX(id) FROM reglajes) AND juego=?4 AND coche=?5 AND circuito=?6 AND hora > ?7",
                          tiempo, round(n.get("AirTemperature") or 0) or None, round(n.get("RoadTemperature") or 0) or None, juego, coche, circuito, time.time() - 7200)
        decir = []
        # Con unas vueltas ya se puede comparar con la otra vez. En carrera no: bastante tiene.
        if len(a["tiempos"]) == (2 if lector.rally else 5) and "race" not in (a["clave"][4] or "").lower():
            texto = self.memoria.balance(a["clave"][1:4])
            if texto:
                decir.append(("memoria", texto))
        # En rally el récord ya se cuenta con el tiempo del tramo.
        if not lector.rally and vuelta.valida and anterior and tiempo < min(anterior, hoy) - 0.001:
            decir.insert(0, ("record", f"¡Récord personal en {circuito} con este coche! Bajas {self._diferencia(anterior - tiempo)}."))
        return decir

    @staticmethod
    def _diferencia(s):
        if s >= 1:
            return f"{s:.1f} segundos".replace(".", ",")
        decimas = round(s * 10)
        return "una décima" if decimas == 1 else f"{decimas} décimas" if decimas else f"{max(1, round(s * 1000))} milésimas"

    def anotar_parada(self, juego, circuito, transito, parado, mia):
        self._cambiar("INSERT INTO paradas VALUES (?,?,?,?,?,?)", time.time(), juego, circuito, transito, parado, int(mia))

    def paradas_vistas(self, juego, circuito):
        return [f["transito"] for f in self._sql("SELECT transito FROM paradas WHERE juego=? AND circuito=? ORDER BY hora DESC LIMIT 30", juego, circuito)]

    def anotar_reglaje(self, texto):
        texto = " ".join(str(texto).split())[:600]
        if self.actual and texto:
            _, juego, coche, circuito, _ = self.actual["clave"]
            antes = self._sql("SELECT MIN(tiempo) m FROM vueltas WHERE sesion IS ? AND valida", self.actual["id"])[0]["m"]
            self._cambiar("INSERT INTO reglajes (hora, juego, coche, circuito, texto, antes, vueltas) VALUES (?,?,?,?,?,?,0)", time.time(), juego, coche, circuito, texto, antes)

    def notar_reglaje(self, cual, texto):
        self._cambiar("UPDATE reglajes SET sensacion=? WHERE id=?", " ".join(str(texto).split())[:300], int(cual))

    def evolucion_de_reglajes(self, cuantos=12):
        """De cada coche y circuito, la mejor vuelta con cada reglaje, desde el de partida."""
        grupos = {}
        for f in self._sql("SELECT * FROM (SELECT * FROM reglajes ORDER BY id DESC LIMIT 400) ORDER BY id"):
            grupos.setdefault((f["juego"], f["coche"], f["circuito"]), []).append(f)
        r = []
        for (juego, coche, circuito), filas in grupos.items():
            filas = filas[-15:]
            versiones = [{"nombre": "Base", "tiempo": filas[0]["antes"]}] + [
                {"nombre": f"V{i}", "tiempo": f["despues"], "id": f["id"], "hora": f["hora"], "texto": f["texto"], "sensacion": f["sensacion"] or "", "vueltas": f["vueltas"],
                 "aire": f["aire"], "pista": f["pista"]} for i, f in enumerate(filas, 1)]
            medidas = [v["tiempo"] for v in versiones if v["tiempo"]]
            r.append({"juego": juego, "coche": coche, "circuito": circuito, "hora": filas[-1]["hora"], "probadas": sum(bool(v["tiempo"]) for v in versiones[1:]),
                      "mejora": round(medidas[0] - min(medidas), 3) if len(medidas) > 1 else None,
                      "versiones": [{**v, "escrito": self.escrito(v["tiempo"])} for v in versiones]})
        return sorted(r, key=lambda x: -x["hora"])[:cuantos]

    # --- historial de sesiones ----------------------------------------------------
    def anotar_informe(self, sesion, salida, texto):
        self._cambiar("UPDATE sesiones SET salida=?, informe=? WHERE id=?", salida, texto, sesion)

    def sesiones(self, cuantas=40):
        filas = self._sql("SELECT s.id, s.hora, s.juego, s.coche, s.circuito, s.tipo, s.puesto, s.coches, s.salida, s.acabada, COUNT(v.id) vueltas, "
                          "MIN(CASE WHEN v.valida THEN v.tiempo END) mejor FROM sesiones s JOIN vueltas v ON v.sesion=s.id GROUP BY s.id ORDER BY s.id DESC LIMIT ?", cuantas)
        return [{**dict(f), "mejor": self.escrito(f["mejor"])} for f in filas]

    def sesion(self, cual):
        filas = self._sql("SELECT * FROM sesiones WHERE id=?", int(cual))
        if not filas:
            return None
        vueltas = [dict(f) for f in self._sql("SELECT tiempo, valida, puesto FROM vueltas WHERE sesion=? ORDER BY id", int(cual))]
        return {**dict(filas[0]), "vueltas": [{**v, "escrito": self.escrito(v["tiempo"])} for v in vueltas]}

    def csv(self, cual):
        s = self.sesion(cual)
        filas = ["vuelta;tiempo;segundos;valida;puesto"] + [
            f"{i};{v['escrito']};{v['tiempo']:.3f};{'si' if v['valida'] else 'no'};{v['puesto'] or ''}".replace(".", ",") for i, v in enumerate(s["vueltas"], 1)]
        return s, "\n".join(filas) + "\n"

    # --- lo que recuerda ----------------------------------------------------------
    def record(self, juego, coche, circuito, salvo=None):
        return self._sql("SELECT MIN(tiempo) m FROM vueltas v JOIN sesiones s ON s.id=v.sesion WHERE valida=1 AND juego=? AND coche=? "
                         "AND circuito=? AND s.id != ?", juego, coche, circuito, salvo or -1)[0]["m"]

    def ultimo_tiempo(self):
        return self.escrito(self.actual["tiempos"][-1]) if self.actual and self.actual["tiempos"] else None

    def record_actual(self):
        return self.escrito(self.record(*self.actual["clave"][1:4])) if self.actual else None

    def curva_debil(self, juego, coche, circuito):
        filas = self._sql("SELECT curva, COUNT(*) n, SUM(segundos) t FROM perdidas p JOIN sesiones s ON s.id=p.sesion WHERE juego=? "
                          "AND coche=? AND circuito=? GROUP BY curva HAVING n >= 3 ORDER BY t DESC LIMIT 1", juego, coche, circuito)
        return filas[0]["curva"] if filas else None

    def _punto_debil(self, juego, coche, circuito, rally):
        sitio = self.curva_debil(juego, coche, circuito)
        return lugar(sitio, rally).capitalize() if sitio is not None else None

    def reencuentro(self, juego, coche, circuito):
        n = self._sql("SELECT COUNT(*) n FROM vueltas v JOIN sesiones s ON s.id=v.sesion WHERE juego=? AND coche=? AND circuito=?",
                      juego, coche, circuito)[0]["n"]
        record = self.record(juego, coche, circuito)
        if n < 5 or not record:
            return None
        texto = f"Otra vez en {circuito} con el {coche}. Tu récord aquí es {simhub.hablado(record)}."
        recuerdo = self.memoria.al_llegar((juego, coche, circuito), time.time())
        curva = None if recuerdo else self.curva_debil(juego, coche, circuito)
        return texto + (" " + recuerdo if recuerdo else f" La última vez se te iba el tiempo en la curva {curva}." if curva else "")

    @staticmethod
    def escrito(t):
        return simhub.tiempo_de(t) if t else None

    def notas_personales(self):
        return [dict(f) for f in self._sql("SELECT id, hora, texto FROM notas ORDER BY id DESC")]

    def recordar(self, texto):
        texto = " ".join(str(texto).split())[:200]
        if not texto or any(texto.lower() == n["texto"].lower() for n in self.notas_personales()):
            return
        self._cambiar("INSERT INTO notas (hora, texto) VALUES (?,?)", time.time(), texto)
        self._cambiar("DELETE FROM notas WHERE id NOT IN (SELECT id FROM notas ORDER BY id DESC LIMIT ?)", MAXIMO_NOTAS)

    def olvidar(self, nota):
        self._cambiar("DELETE FROM notas WHERE id=?", int(nota))

    @property
    def nombre(self):
        filas = self._sql("SELECT valor FROM ajustes WHERE nombre='piloto'")
        return filas[0]["valor"] if filas and filas[0]["valor"] else self.nombre_juego

    def poner_nombre(self, nombre):
        self._cambiar("INSERT INTO ajustes VALUES ('piloto', ?) ON CONFLICT(nombre) DO UPDATE SET valor=excluded.valor", str(nombre).strip()[:40])

    # --- notas y evolución ----------------------------------------------------------
    def _faceta(self, faceta, salto):
        """Nota de las sesiones recientes (salto=0) o de las anteriores (salto=1). Lo último pesa más."""
        if faceta in DUELOS:
            ganados = [f["ganado"] for f in self._sql("SELECT ganado FROM duelos WHERE tipo=? ORDER BY id DESC LIMIT 20 OFFSET ?",
                                                      DUELOS[faceta], 20 * salto)]
            # Con pocos duelos se acerca a 50 para no dar un 100 o un 0 por casualidad.
            return 100 * (sum(ganados) + 2) / (len(ganados) + 4) if len(ganados) >= MINIMO_DUELOS else None
        notas = [f[faceta] for f in self._sql(f"SELECT {faceta} FROM sesiones WHERE {faceta} IS NOT NULL ORDER BY id DESC LIMIT ? OFFSET ?",
                                              RECIENTES, RECIENTES * salto)]
        pesos = [0.85 ** i for i in range(len(notas))]
        return sum(x * p for x, p in zip(notas, pesos)) / sum(pesos) if notas else None

    def perfil(self):
        with self.cerrojo:
            if self._cache is None:
                self._cache = self._calcular()
            return self._cache

    def _calcular(self):
        ahora = {f: self._faceta(f, 0) for f in FACETAS}
        antes = {f: self._faceta(f, 1) for f in FACETAS}
        media = lambda notas: round(statistics.mean(notas)) if len(notas) >= 3 else None
        con_nota = {f: x for f, x in ahora.items() if x is not None}
        evolucion = []
        for s in self._sql("SELECT * FROM sesiones ORDER BY id DESC LIMIT 60"):
            notas = [s[f] for f in DE_SESION if s[f] is not None]
            if len(notas) >= 2:
                evolucion.append({"hora": s["hora"], "nota": round(statistics.mean(notas)), "circuito": s["circuito"], "coche": s["coche"],
                                  "partes": {FACETAS[f][0]: round(s[f]) for f in DE_SESION if s[f] is not None}})
        totales = self._sql("SELECT COUNT(*) v, COUNT(DISTINCT sesion) s FROM vueltas")[0]
        agrupar = lambda campo: [dict(f) for f in self._sql(
            f"SELECT {campo} nombre, COUNT(*) vueltas FROM vueltas v JOIN sesiones s ON s.id=v.sesion GROUP BY {campo} ORDER BY vueltas DESC LIMIT 5")]
        records = [{"juego": f["juego"], "coche": f["coche"], "circuito": f["circuito"], "tiempo": self.escrito(f["m"]), "vueltas": f["n"], "hora": f["h"],
                    "debil": self._punto_debil(f["juego"], f["coche"], f["circuito"], f["rally"])}
                   for f in self._sql("SELECT juego, coche, circuito, MIN(CASE WHEN valida THEN tiempo END) m, COUNT(*) n, MAX(v.hora) h, MAX(tipo='Rally') rally FROM vueltas v "
                                      "JOIN sesiones s ON s.id=v.sesion GROUP BY juego, coche, circuito ORDER BY h DESC LIMIT 50")]
        carreras = self._sql("SELECT COUNT(*) n, SUM(puesto=1) v, SUM(puesto<=3) p FROM sesiones WHERE acabada=1")[0]
        return {
            "nota": media(list(con_nota.values())), "nota_antes": media([x for x in antes.values() if x is not None]),
            "facetas": [{"id": f, "nombre": n, "que_es": q, "nota": None if ahora[f] is None else round(ahora[f]),
                         "antes": None if antes[f] is None else round(antes[f])} for f, (n, q) in FACETAS.items()],
            "punto_fuerte": FACETAS[max(con_nota, key=con_nota.get)][0] if len(con_nota) >= 3 else None,
            "punto_debil": FACETAS[min(con_nota, key=con_nota.get)][0] if len(con_nota) >= 3 else None,
            "evolucion": evolucion[::-1], "vueltas": totales["v"], "sesiones": totales["s"], "carreras": carreras["n"],
            "victorias": carreras["v"] or 0, "podios": carreras["p"] or 0, "circuitos": agrupar("circuito"), "coches": agrupar("coche"), "records": records,
            "reglajes": [{**dict(f), "antes": self.escrito(f["antes"]), "despues": self.escrito(f["despues"]),
                          "mejora": round(f["antes"] - f["despues"], 2) if f["antes"] and f["despues"] else None}
                         for f in self._sql("SELECT * FROM reglajes ORDER BY id DESC LIMIT 20")]}

    def para_la_ia(self, lector=None):
        """Resumen corto para que el ingeniero hable sabiendo con quién trata."""
        p = self.perfil()
        r = {"nombre": self.nombre, "cosas_que_me_ha_contado": [n["texto"] for n in self.notas_personales()[:15]]}
        if p["vueltas"]:
            r.update({"vueltas_juntos": p["vueltas"], "carreras_acabadas": p["carreras"], "victorias": p["victorias"], "podios": p["podios"],
                      "nota_como_piloto_sobre_100": p["nota"], "nota_hace_unas_sesiones": p["nota_antes"],
                      "notas": {f["nombre"]: f["nota"] for f in p["facetas"] if f["nota"] is not None},
                      "circuito_favorito": p["circuitos"][0]["nombre"], "coche_favorito": p["coches"][0]["nombre"]})
        if self.actual:
            _, juego, coche, circuito, tipo = self.actual["clave"]
            if lector is not None and lector.jugando() and not lector.rally:
                r["rivales_de_hoy_que_ya_conozco"] = self.rivales.para_la_ia(lector, self.actual["id"], time.time(), circuito)
            r["aqui_con_este_coche"] = simhub.sin_vacios({
                "record": self.escrito(self.record(juego, coche, circuito)), "donde_suele_perder": self._punto_debil(juego, coche, circuito, tipo == "Rally"),
                "memoria_de_este_sitio": self.memoria.para_la_ia((juego, coche, circuito), time.time()),
                "ultimos_reglajes": [f"{x['texto']} (mejor vuelta {x['antes']} -> {x['despues']})" + (f". Lo que notó: {x['sensacion']}" if x["sensacion"] else "") for x in p["reglajes"]
                                     if (x["juego"], x["coche"], x["circuito"]) == (juego, coche, circuito) and x["despues"]][:3]})
        return simhub.sin_vacios(r)
