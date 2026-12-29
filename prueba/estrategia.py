"""Sigue la carrera vuelta a vuelta, calcula la estrategia y detecta lo que merece un comentario."""
import math

import lmu
import planes
import simhub

RUEDAS = ("FrontLeft", "FrontRight", "RearLeft", "RearRight")
GOMA_MINIMA = 25  # por debajo de este porcentaje restante, el neumático no debería llegar así a meta


class Carrera:
    def __init__(self):
        self.fiable = lambda dato: True   # si ese dato no llega a tirones
        self.reiniciar(None)

    def reiniciar(self, sesion):
        self.sesion = sesion
        self.vueltas = []
        self.plan = None
        self._previo = None
        self._posicion = None
        self._candidata = None
        self._dichos = {}
        self._cerca = {"delante": False, "detras": False}
        self._danos = None
        self._hubo_parada = False
        self._recordatorios = 0
        self.salida = None
        self._en_boxes = False  # si ha pisado boxes desde la última vez que cruzó la meta
        self.eleccion = None  # [{vuelta, gomas}]: las paradas que ha escogido el piloto en el esquema

    def resumen(self, posicion):
        """La carrera en números, para el informe del final."""
        tiempos = [simhub.segundos(v["tiempo"]) for v in self.vueltas]
        limpias = [t for t, v in zip(tiempos, self.vueltas) if t > 0 and not v["boxes"]]
        r = {"puesto_de_salida": self.salida, "puesto_final": posicion or None, "vueltas": len(self.vueltas),
             "paradas": sum(1 for a, b in zip([{"boxes": False}] + self.vueltas, self.vueltas) if b["boxes"] and not a["boxes"])}
        if self.salida and posicion:
            r["puestos_ganados"] = self.salida - posicion
        if limpias:
            normales = [t for t in limpias if t <= 1.07 * min(limpias)]
            r.update(mejor_vuelta=simhub.tiempo_de(min(limpias)), vuelta_media=simhub.tiempo_de(sum(normales) / len(normales)))
        return simhub.sin_vacios(r)

    def _una_vez(self, eventos, tipo, ahora, espera=1e9, clave=None, **datos):
        clave = clave or tipo
        if ahora - self._dichos.get(clave, -1e9) >= espera:
            self._dichos[clave] = ahora
            eventos.append({"tipo": tipo, "datos": datos})

    def ritmo_desgaste(self):
        """Porcentaje de goma que pierde por vuelta la rueda que más gasta."""
        caidas = []
        for antes, despues in zip(self.vueltas, self.vueltas[1:]):
            if antes["goma"] and despues["goma"] and not despues["boxes"]:
                caida = max(a - d for a, d in zip(antes["goma"], despues["goma"]))
                if 0 < caida < 20:
                    caidas.append(caida)
        return sum(caidas[-5:]) / len(caidas[-5:]) if caidas else None

    def consumo(self, lector):
        if lector.consumo:
            return lector.consumo
        gastos = [a["combustible"] - d["combustible"] for a, d in zip(self.vueltas, self.vueltas[1:]) if not d["boxes"]]
        gastos = [g for g in gastos if g > 0]
        return sum(gastos[-5:]) / len(gastos[-5:]) if gastos else None

    def elegir(self, paradas):
        """Las paradas que quiere hacer el piloto. Sin ninguna, manda el ingeniero."""
        self.eleccion = [{"vuelta": int(p["vuelta"]), "gomas": bool(p["gomas"])} for p in paradas] or None
        self._recordatorios = 0

    def planificar(self, lector, elegidas=None):
        n = lector.datos["NewData"]
        distancia, consumo = lector.distancia_restante(), self.consumo(lector)
        if "race" not in (n.get("SessionTypeName") or "").lower() or not distancia or not consumo or not self.fiable("gasolina"):
            return None
        hay, deposito = lmu.util(lector, consumo)
        hechas, avance = n.get("CompletedLaps", 0), n.get("TrackPositionPercent") or 0.0
        posicion, vuelta = hechas + avance, hechas + 1
        total = posicion + distancia
        margen = consumo * 0.7
        sobra = hay - distancia * consumo

        gomas = [n.get("TyreWear" + r) or 0 for r in RUEDAS]
        goma = min(gomas) if all(g > 0 for g in gomas) and self.fiable("desgaste") else None
        ritmo = self.ritmo_desgaste()
        goma_final = goma - ritmo * distancia if goma and ritmo else None
        por_gomas = goma_final is not None and goma_final < GOMA_MINIMA

        plan = {"vueltas_hasta_el_final": math.ceil(distancia)}
        if goma_final is not None:
            plan["goma_que_gasta_la_peor_rueda_por_vuelta"] = round(ritmo, 1)
            plan["goma_que_quedaria_en_meta_sin_cambiar"] = round(max(0, goma_final))
        ultima_vuelta = total - hechas <= 1.05
        # Lo elegido vale mientras se pueda: si se pasa de largo o no llega la gasolina, vuelve a mandar el ingeniero.
        # Dentro de boxes sigue valiendo, que ahí ya se ha cruzado la meta y es cuando se reposta.
        if elegidas:
            toca = elegidas[0]["vuelta"]
            a_tiempo = posicion < toca + (1 if n.get("IsInPitLane") or n.get("IsInPit") else 0.1)
            if ultima_vuelta or not a_tiempo or toca >= total or hay < (toca - posicion) * consumo:
                elegidas = None
        if elegidas:
            return {**plan, **self._con_lo_elegido(elegidas, posicion, total, hay, deposito, consumo, margen)}
        if (sobra >= 0 and not por_gomas) or ultima_vuelta:
            plan.update(hay_que_parar=False, combustible_que_sobra=round(sobra, 1))
            if sobra < margen:
                plan["vais_muy_justos_hay_que_ahorrar"] = True
            return plan
        falta = margen - sobra if sobra < 0 else 0

        # "Vuelta N" significa entrar a boxes al terminar la vuelta N.
        ultima = math.floor(posicion + hay / consumo - 0.3) if falta > 0 else math.floor(total) - 1
        if por_gomas:
            ultima = min(ultima, math.floor(posicion + max(0, goma - GOMA_MINIMA) / ritmo))
        ultima = max(vuelta, min(ultima, math.floor(total) - 1))
        paradas = max(1, math.ceil(falta / deposito)) if deposito > 0 and falta > 0 else 1
        primera = math.ceil(total - (deposito * paradas - margen) / consumo) if deposito > 0 else vuelta
        primera = max(vuelta, min(primera, ultima))
        ideal = max(primera, ultima - 1)
        al_llegar = max(0, hay - (ideal - posicion) * consumo)
        litros = max(0, (total - ideal) * consumo + margen - al_llegar) if falta > 0 else 0
        if deposito > 0:
            litros = min(litros, deposito - al_llegar)

        plan.update(hay_que_parar=True, motivo="combustible" if falta > 0 else "neumáticos",
                    parar_al_final_de_la_vuelta=ideal, ventana_de_parada=[primera, ultima],
                    repostar=math.ceil(litros), paradas_minimas=paradas)
        if falta > 0:
            plan["combustible_que_falta_para_acabar"] = round(-sobra, 1)
        if goma:
            en_meta = goma_final if goma_final is not None else goma
            if por_gomas or en_meta < 45:
                malas = [g < min(gomas) + 4 for g in gomas]
                plan["neumaticos"] = ("cambiar las delanteras" if all(malas[:2]) and not any(malas[2:]) and ritmo is None
                                      else "cambiar las cuatro")
            else:
                plan["neumaticos"] = "no hace falta cambiarlos"
        return plan

    @staticmethod
    def _con_lo_elegido(elegidas, posicion, total, hay, deposito, consumo, margen):
        vuelta, hasta = elegidas[0]["vuelta"], elegidas[1]["vuelta"] if len(elegidas) > 1 else total
        al_llegar = max(0, hay - (vuelta - posicion) * consumo)
        litros = max(0, (hasta - vuelta) * consumo + margen - al_llegar)
        return {"hay_que_parar": True, "motivo": "lo has elegido tú", "parar_al_final_de_la_vuelta": vuelta, "ventana_de_parada": [vuelta, vuelta],
                "repostar": math.ceil(min(litros, deposito - al_llegar) if deposito > 0 else litros), "paradas_minimas": len(elegidas),
                "neumaticos": "cambiar las cuatro" if elegidas[0]["gomas"] else "no hace falta cambiarlos", "elegido_por_el_piloto": True}

    def esquema(self, lector, pierde):
        """Los planes posibles para dibujarlos. pierde(gomas, litros): segundos que cuesta esa parada aquí."""
        plan, r = self.planificar(lector), planes.ritmo(self.vueltas)
        distancia, consumo = lector.distancia_restante(), self.consumo(lector)
        if not plan or not r or not distancia or not consumo:
            return None
        n = lector.datos["NewData"]
        hechas = n.get("CompletedLaps") or 0
        posicion = hechas + (n.get("TrackPositionPercent") or 0.0)
        gomas = [n.get("TyreWear" + x) or 0 for x in RUEDAS]
        edad = 0
        for v in reversed(self.vueltas):
            edad += 1   # la vuelta de salida de boxes también gasta
            if v["boxes"]:
                break
        lista = planes.opciones(plan, {"posicion": posicion, "total": posicion + distancia, "hechas": hechas, "edad": edad, "base": r[0], "frena": r[1], "goma": min(gomas) if all(gomas) else None,
                                       "desgaste": self.ritmo_desgaste(), "combustible": lmu.util(lector, consumo)[0], "consumo": consumo, "deposito": lmu.util(lector, consumo)[1], "pierde": pierde,
                                       "elegidas": self.eleccion if self.plan and self.plan.get("elegido_por_el_piloto") else None})
        paradas = [v["vuelta"] for v, antes in zip(self.vueltas, [{"boxes": False}] + self.vueltas) if v["boxes"] and not antes["boxes"]]
        return {"planes": lista, "posicion": round(posicion, 2), "total": round(posicion + distancia, 2), "hechas": paradas, "medido": r[2], "frena": round(r[1], 2)} if lista else None

    def seguir(self, lector, ahora):
        """Devuelve los sucesos nuevos. Se llama varias veces por segundo."""
        g = lector.datos
        if not lector.jugando():
            self.reiniciar(None)
            return []
        if lector.rally:
            self.reiniciar(None)  # en un tramo no hay vueltas, rivales ni paradas que planear
            return []
        if g.get("SessionId") != self.sesion:
            self.reiniciar(g.get("SessionId"))
        if g.get("GamePaused") or g.get("GameReplay") or g.get("GameInMenu"):
            return []
        n = g["NewData"]
        carrera = "race" in (n.get("SessionTypeName") or "").lower()
        boxes = bool(n.get("IsInPitLane") or n.get("IsInPit"))
        hechas = n.get("CompletedLaps", 0)
        previo, self._previo = self._previo, {"hechas": hechas, "boxes": boxes, "bandera": n.get("Flag_Checkered"),
                                              "velocidad": n.get("SpeedKmh") or 0}
        eventos = []
        if previo is None:
            self._posicion = n.get("Position")
            return []

        self._en_boxes |= boxes
        if hechas > previo["hechas"]:
            goma = [n.get("TyreWear" + r) or 0 for r in RUEDAS]
            ultima, mejor = n.get("LastLapTime"), n.get("BestLapTime")
            self.vueltas.append({"vuelta": hechas, "tiempo": ultima, "combustible": n.get("Fuel") or 0,
                                 "goma": goma if all(goma) else None, "posicion": n.get("Position"),
                                 "boxes": self._en_boxes or any(v["vuelta"] == hechas for v in self.vueltas)})
            self._en_boxes = boxes
            if hechas >= 2 and ultima and ultima == mejor and ultima != "00:00:00" and not boxes:
                self._una_vez(eventos, "mejor_vuelta", ahora, 20, tiempo=ultima)

        yo, delante, detras = lector.vecinos()
        if carrera:
            if self.salida is None and hechas == 0:
                self.salida = n.get("Position") or None
            if hechas == 0 and (n.get("SpeedKmh") or 0) > 40 >= previo["velocidad"]:
                self._una_vez(eventos, "salida", ahora)
            self._adelantamientos(eventos, lector, n, boxes, ahora)
            self._huecos(eventos, delante, detras, ahora)
            for lado, rival in (("delante", delante), ("detras", detras)):
                if rival and (rival.get("IsCarInPitLane") or rival.get("IsCarInPit")) and not boxes:
                    self._una_vez(eventos, "rival_a_boxes", ahora, clave=f"box:{rival.get('Name')}:{rival.get('PitCount')}",
                                  piloto=rival.get("Name"))
            if n.get("Flag_Checkered") and not previo["bandera"]:
                self._una_vez(eventos, "meta", ahora, posicion=n.get("Position"))
                return eventos
            distancia = lector.distancia_restante()
            if distancia and distancia <= 1.0 and hechas > 0:
                self._una_vez(eventos, "ultima_vuelta", ahora, posicion=n.get("Position"))

        if previo["boxes"] and not boxes and hechas > 0:
            self._recordatorios, self.eleccion = 0, (self.eleccion or [])[1:] or None
            self._una_vez(eventos, "salida_de_boxes", ahora, 30)

        goma = [n.get("TyreWear" + r) or 0 for r in RUEDAS]
        if all(goma) and min(goma) < 30 and self.fiable("desgaste"):
            self._una_vez(eventos, "gomas_gastadas", ahora, 600, porcentaje=round(min(goma)))
        danos = max((n.get(f"CarDamage{i}") or 0 for i in range(1, 6)), default=0)
        if (g.get("GameName") or "").lower() in ("assettocorsa", "automobilista2"):
            if self._danos is not None and danos - self._danos >= 5:
                self._una_vez(eventos, "golpe", ahora, 20)
            self._danos = danos

        self.plan = self.planificar(lector, self.eleccion)
        if self.eleccion and self.plan and not self.plan.get("elegido_por_el_piloto") and not boxes:
            self.eleccion = None
        if (self.plan and not self.plan["hay_que_parar"] and hechas >= 2 and not self._hubo_parada
                and "vais_muy_justos_hay_que_ahorrar" not in self.plan):
            self._una_vez(eventos, "plan_sin_paradas", ahora)
        if self.plan and self.plan.get("hay_que_parar") and not boxes and hechas >= 1:
            self._hubo_parada = True
            parada = self.plan["parar_al_final_de_la_vuelta"]
            clave = "plan_combustible" if self.plan["motivo"] == "combustible" else "plan_gomas"
            if not self.plan.get("elegido_por_el_piloto"):
                self._una_vez(eventos, clave, ahora, vuelta=parada, litros=self.plan["repostar"])
            # Si pasa de largo se le recuerda una vez más, no en cada vuelta.
            if (parada <= hechas + 1 and (n.get("TrackPositionPercent") or 0) > 0.6 and self._recordatorios < 2
                    and f"entra:{hechas}" not in self._dichos):
                self._recordatorios += 1
                self._una_vez(eventos, "entra_ya", ahora, clave=f"entra:{hechas}", litros=self.plan["repostar"])
        return eventos

    def olvidar_puestos(self, puesto):
        """Tras un percance se cuenta todo junto: que no los repita uno a uno."""
        self._posicion, self._candidata = puesto or self._posicion, None

    def _adelantamientos(self, eventos, lector, n, boxes, ahora):
        actual = n.get("Position") or 0
        if not actual or boxes or not self._posicion:
            self._posicion, self._candidata = actual or self._posicion, None
            return
        if actual == self._posicion:
            self._candidata = None
            return
        if not self._candidata or self._candidata[0] != actual:
            self._candidata = (actual, ahora)
            return
        if ahora - self._candidata[1] < 2.0:
            return
        gana = actual < self._posicion
        otro = lector.rival_en_puesto(actual + 1 if gana else actual - 1)
        self._posicion, self._candidata = actual, None
        if otro is None or otro.get("IsCarInPitLane") or otro.get("IsCarInPit"):
            return
        self._una_vez(eventos, "adelantamiento" if gana else "puesto_perdido", ahora, 8,
                      piloto=otro.get("Name"), posicion=actual)

    def _huecos(self, eventos, delante, detras, ahora):
        for lado, rival, tipo in (("delante", delante, "cazando"), ("detras", detras, "presion")):
            hueco = rival.get("RelativeGapToPlayer") if rival else None
            if hueco is None:
                continue
            hueco = abs(hueco)
            if hueco <= 1.0 and not self._cerca[lado]:
                self._cerca[lado] = True
                self._una_vez(eventos, tipo, ahora, 90, piloto=rival.get("Name"))
            elif hueco > 2.0:
                self._cerca[lado] = False
