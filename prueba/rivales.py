"""Contra quién ha corrido: quién era, cómo de bueno, y cómo quedaron las otras veces. Todo se queda en este PC."""
import re
import statistics

import simhub
from memoria import hace

CADA = 20          # segundos entre apuntes durante la carrera
MINIMO = 2         # vueltas de carrera para que cuente


# Nombres que pone el juego cuando no sabe quién es: no son nadie.
NADIE = re.compile(r"(player|driver|car|opponent|unknown|ai|bot|jugador|piloto|coche)?[\s#_-]*\d*")


def clave_de(nombre):
    k = " ".join(str(nombre or "").split()).casefold()
    return "" if NADIE.fullmatch(k) else k


def de_cien(x):
    return round(max(0.0, min(100.0, x)))


def notas_de(mejor, la_mejor, tiempos):
    """(ritmo, regularidad) de 0 a 100, con la misma vara que el piloto: su mejor vuelta frente a la más rápida de su clase y lo que varían."""
    buenos = [t for t in tiempos if t <= 1.07 * min(tiempos)] if tiempos else []
    return (de_cien(100 - (mejor / la_mejor - 1) * 1000) if mejor and la_mejor else None,
            de_cien(100 - 3000 * statistics.pstdev(buenos) / statistics.mean(buenos)) if len(buenos) >= 4 else None)


def media(valores):
    valores = [v for v in valores if v is not None]
    return round(statistics.mean(valores)) if valores else None


class Rivales:
    def __init__(self, sql, cambiar, varios):
        self._sql, self._cambiar, self._varios = sql, cambiar, varios
        self.reiniciar(None)

    def reiniciar(self, sesion):
        self.sesion, self.tiempos, self._ultimas, self._apuntado, self.presentado, self._cache, self._cerrada = sesion, {}, {}, -1e9, False, {}, False

    # --- mientras se corre --------------------------------------------------------------
    def seguir(self, lector, ident, ahora):
        """Solo en carrera. ident: la sesión guardada del piloto, cuando ya hay alguna vuelta suya."""
        g, n = lector.datos, lector.datos["NewData"]
        if g.get("SessionId") != self.sesion:
            self.reiniciar(g.get("SessionId"))
        yo = next((o for o in lector.rivales if o.get("IsPlayer")), None)
        for o in lector.rivales:
            k, t = clave_de(o.get("Name")), o.get("LastLapTime")
            if k and t != self._ultimas.get(k):
                self._ultimas[k] = t
                s = simhub.segundos(t)
                if s > 0 and not o.get("IsCarInPitLane") and not o.get("IsCarInPit"):
                    self.tiempos.setdefault(k, []).append(s)
        meta = bool(n.get("Flag_Checkered"))
        if not ident or not yo or self._cerrada or not meta and ahora - self._apuntado < CADA or (n.get("CompletedLaps") or 0) < MINIMO:
            return
        self._apuntado, self._cerrada = ahora, meta   # con la bandera de cuadros, la clasificación ya no se toca
        mejores = {}
        for o in lector.rivales:
            t = simhub.segundos(o.get("BestLapTime"))
            if t > 0:
                mejores[o.get("CarClass")] = min(t, mejores.get(o.get("CarClass"), 1e9))
        filas = {}
        for o in lector.rivales:
            k, t = clave_de(o.get("Name")), simhub.segundos(o.get("BestLapTime"))
            if not k or o.get("IsPlayer") or not o.get("Position") or k == clave_de(yo.get("Name")):
                continue
            suyas = self.tiempos.get(k, [])
            filas[k] = (ident, k, " ".join(o["Name"].split()), o.get("CarName") or "", o.get("CarClass") or "", o["Position"], yo.get("Position"), t if t > 0 else None,
                        simhub.segundos(yo.get("BestLapTime")) or None, *notas_de(t if t > 0 else None, mejores.get(o.get("CarClass")), suyas), o.get("IRacing_IRating") or None)
        if filas:
            self._varios("INSERT OR REPLACE INTO rivales (sesion, clave, nombre, coche, clase, puesto, mio, mejor, mi_mejor, ritmo, regularidad, irating) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", list(filas.values()))

    def olvidar(self, clave=None):
        self._cambiar("DELETE FROM rivales" + (" WHERE clave=?" if clave else ""), *([clave] if clave else []))
        self._cache = {}

    # --- lo que se sabe de cada uno ----------------------------------------------------------
    def ficha(self, nombre, salvo=None):
        """salvo: la carrera de ahora, que todavía no es pasado. Quién quedó por delante solo cuenta en las que se acabaron."""
        k = clave_de(nombre)
        filas = self._sql("SELECT r.*, s.hora, s.circuito, s.juego, s.coche mi_coche, s.acabada FROM rivales r JOIN sesiones s ON s.id=r.sesion WHERE r.clave=? AND r.sesion IS NOT ? ORDER BY s.hora DESC", k, salvo)
        if not filas:
            return None
        carreras = [dict(f) for f in filas]
        ritmo, regularidad = (media([c[x] for c in carreras][:6]) for x in ("ritmo", "regularidad"))
        difs = [c["mejor"] - c["mi_mejor"] for c in carreras if c["mejor"] and c["mi_mejor"]]
        duelos = self._sql("SELECT SUM(ganado) g, COUNT(*) n FROM duelos WHERE rival=? AND sesion IS NOT ?", carreras[0]["nombre"], salvo)[0]
        return {"clave": k, "nombre": carreras[0]["nombre"], "veces": len(carreras), "le_gano": sum(bool(c["acabada"] and c["mio"] and c["mio"] < c["puesto"]) for c in carreras),
                "me_gana": sum(bool(c["acabada"] and c["mio"] and c["mio"] > c["puesto"]) for c in carreras),
                "nivel": media([ritmo, regularidad]), "ritmo": ritmo, "regularidad": regularidad, "dif": round(statistics.median(difs), 2) if difs else None, "irating": next((c["irating"] for c in carreras if c["irating"]), None),
                "duelos": duelos["n"] or 0, "duelos_ganados": duelos["g"] or 0, "carreras": carreras}

    def en_pista(self, lector, ident):
        """Las fichas de los conocidos que corren ahora, sin preguntar a la base en cada lectura."""
        nombres = {clave_de(o.get("Name")): o.get("Name") for o in lector.rivales if not o.get("IsPlayer") and o.get("Name")}
        firma, cache = (ident, tuple(sorted(nombres))), self._cache
        if cache.get("firma") != firma:
            self._cache = cache = {"firma": firma, "fichas": {k: f for k, v in nombres.items() if k and (f := self.ficha(v, ident))}}
        return cache["fichas"]

    def conocidos(self, cuantos=60, salvo=None):
        return [self.ficha(f["nombre"], salvo) for f in self._sql("SELECT nombre, COUNT(*) n, MAX(sesion) u FROM rivales GROUP BY clave ORDER BY n DESC, u DESC LIMIT ?", cuantos)]

    # --- por radio -------------------------------------------------------------------------
    @staticmethod
    def _coche(c):
        return f" con el {c['coche']}" if c["coche"] else ""

    def presentacion(self, lector, circuito, ident, ahora):
        """En la parrilla, una vez: el conocido que más importa y qué pasó la última vez."""
        fichas = list(self.en_pista(lector, ident).values())
        if not fichas:
            return ""
        aqui = lambda f: next((c for c in f["carreras"] if c["circuito"] == circuito and c["mejor"]), None)
        # Pesa más quien ha corrido aquí, quien más se ha cruzado y quien suele acabar cerca.
        f = max(fichas, key=lambda f: (aqui(f) is not None) * 2 + min(f["veces"], 5) + 3 / (1 + min(abs((c["mio"] or 99) - c["puesto"]) for c in f["carreras"][:5])))
        u = f["carreras"][0]
        texto = f"Hoy corre {f['nombre'].replace('.', ' ').strip()}. " + (f"Os habéis visto {f['veces']} veces" if f["veces"] > 1 else "Ya os habéis visto una vez")
        if f["veces"] > 1 and f["le_gano"] + f["me_gana"]:
            texto += f": has quedado por delante en {f['le_gano']} y por detrás en {f['me_gana']}"
        cuando = f"{hace(ahora - u['hora'])} en {u['circuito']}"
        texto += f". La última, {cuando}: " + ("no la acabaste." if not u["acabada"] else f"su puesto, el {u['puesto']}; el tuyo, el {u['mio']}." if u["mio"] else f"su puesto, el {u['puesto']}.")
        a = aqui(f)
        if a:
            texto += f" Aquí su mejor vuelta fue {simhub.hablado(a['mejor'])}{self._coche(a)}."
        otros = len(fichas) - 1
        return texto + (f" Y hay {otros} conocidos más." if otros > 1 else " Y hay otro conocido." if otros else "")

    def para_la_ia(self, lector, ident, ahora, circuito):
        def una(f):
            r = {"piloto": f["nombre"], "carreras_juntos": f["veces"], "veces_que_quede_por_delante": f["le_gano"], "veces_que_quede_por_detras": f["me_gana"], "nivel_sobre_100": f["nivel"], "irating": f["irating"],
                 "mano_a_mano": f"{f['duelos_ganados']} ganados de {f['duelos']}" if f["duelos"] else None,
                 "ultimas": [f"{hace(ahora - c['hora'])} en {c['circuito']}: su puesto {c['puesto']}" + (f", el mío {c['mio']}" if c["mio"] else "") + ("" if c["acabada"] else " (no la acabé)") + (f", su mejor vuelta {simhub.tiempo_de(c['mejor'])}{self._coche(c)}" if c["mejor"] else "") for c in f["carreras"][:3]]}
            a = next((c for c in f["carreras"] if c["circuito"] == circuito and c["mejor"]), None)
            if a:
                r["en_este_circuito"] = f"{simhub.tiempo_de(a['mejor'])}{self._coche(a)}, {hace(ahora - a['hora'])}"
            return {k: v for k, v in r.items() if v is not None}
        return [una(f) for f in sorted(self.en_pista(lector, ident).values(), key=lambda f: -f["veces"])[:10]]
