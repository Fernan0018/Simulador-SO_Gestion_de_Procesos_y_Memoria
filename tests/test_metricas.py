import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from metrics import (RecolectorMetricas, formatear_globales, formatear_linea_tiempo,
                     formatear_tabla_procesos)
from scenarios import cargar_escenario, ejecutar_escenario, escenario_desde_dict


def simple():
    """P1 (llega 0, ráfaga 3) y P2 (llega 1, ráfaga 2), FCFS, memoria amplia.

    Traza a mano (cada primera página genera un fallo de 2 ticks):
      t0 P1 en CPU, fallo -> bloqueado 1..3      t1 P2 en CPU, fallo -> bloqueado 2..4
      t2 CPU libre                               t3 P1 vuelve y corre 3,4,5 -> fin 6
      t4 P2 listo (espera 4,5)                   t6 P2 corre 6,7 -> fin 8
    """
    return escenario_desde_dict({"procesos": [
        {"pid": 1, "llegada": 0, "rafaga": 3}, {"pid": 2, "llegada": 1, "rafaga": 2}]})


class TestMetricas(unittest.TestCase):
    def setUp(self):
        self.r = ejecutar_escenario(simple())
        self.g = self.r.metricas["globales"]
        self.p = {f["pid"]: f for f in self.r.metricas["procesos"]}

    def test_por_proceso(self):
        self.assertEqual((self.p[1]["fin"], self.p[1]["espera"], self.p[1]["retorno"],
                          self.p[1]["respuesta"]), (6, 0, 6, 0))
        self.assertEqual((self.p[2]["fin"], self.p[2]["espera"], self.p[2]["retorno"],
                          self.p[2]["respuesta"]), (8, 2, 7, 0))
        self.assertEqual((self.p[1]["fallos_pagina"], self.p[2]["fallos_pagina"]), (1, 1))

    def test_promedios(self):
        self.assertEqual(self.g["espera_promedio"], 1.0)
        self.assertEqual(self.g["retorno_promedio"], 6.5)
        self.assertEqual(self.g["respuesta_promedio"], 0.0)

    def test_globales(self):
        g = self.g
        self.assertEqual((g["tiempo_total"], g["cpu_util"], g["uso_cpu"]), (8, 5, 0.625))
        self.assertEqual((g["ticks_perdidos"], g["ticks_ociosos"], g["ticks_cpu_ocupada"]),
                         (2, 1, 7))
        self.assertEqual((g["completados"], g["rendimiento"]), (2, 0.25))
        self.assertEqual((g["cambios_contexto"], g["fallos_pagina"], g["reemplazos"]), (3, 2, 0))
        self.assertEqual(g["razon"], "TERMINADO")

    def test_la_cpu_se_reparte_en_util_perdido_y_ocioso(self):
        for ruta in sorted((RAIZ / "escenarios").glob("*.json")):
            with self.subTest(ruta=ruta.name):
                g = ejecutar_escenario(cargar_escenario(ruta)).metricas["globales"]
                self.assertEqual(g["cpu_util"] + g["ticks_perdidos"] + g["ticks_ociosos"],
                                 g["tiempo_total"])

    def test_cada_fallo_pierde_un_tick(self):
        e = cargar_escenario(RAIZ / "escenarios" / "memoria_justa.json")
        g = ejecutar_escenario(e, frames=6).metricas["globales"]
        self.assertEqual(g["ticks_perdidos"], g["fallos_pagina"])

    def test_la_cpu_util_es_la_suma_de_las_rafagas_de_procesos_completados(self):
        g = ejecutar_escenario(cargar_escenario(RAIZ / "escenarios" / "basico.json")
                               ).metricas["globales"]
        self.assertEqual(g["cpu_util"], 8 + 4 + 9 + 5)

    def test_proceso_terminado_por_kill(self):
        r = ejecutar_escenario(cargar_escenario(RAIZ / "escenarios" / "es_y_senales.json"))
        g = r.metricas["globales"]
        self.assertEqual((g["completados"], g["terminados_por_kill"]), (2, 1))
        p3 = [p for p in r.metricas["procesos"] if p["pid"] == 3][0]
        self.assertEqual((p3["fin"], p3["causa_fin"]), (12, "KILL"))

    def test_proceso_que_no_termina_queda_sin_retorno(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 4}],
                                  "senales": [{"tick": 2, "pid": 1, "senal": "STOP"}]})
        r = ejecutar_escenario(e)
        self.assertEqual(r.razon, "ESTANCADO")
        p = r.metricas["procesos"][0]
        self.assertIsNone(p["fin"])
        self.assertIsNone(p["retorno"])
        self.assertIsNone(r.metricas["globales"]["retorno_promedio"])
        self.assertEqual(r.metricas["globales"]["sin_terminar"], 1)

    def test_recolector_desde_el_log_da_lo_mismo_que_en_vivo(self):
        r = ejecutar_escenario(cargar_escenario(RAIZ / "escenarios" / "memoria_justa.json"),
                               frames=8)
        otro = RecolectorMetricas.desde_log(r.log)
        procesos = list(r.reloj.s.procesos.values())
        res = otro.resumen(procesos, r.reloj.s.dispatcher.cambios_contexto,
                           r.reloj.tick, r.razon)
        self.assertEqual(res, r.metricas)

    def test_formatos(self):
        tabla = formatear_tabla_procesos(self.r.metricas)
        self.assertIn("espera", tabla)
        self.assertEqual(len(tabla.splitlines()), 3)
        self.assertIn("Cambios de contexto        : 3", formatear_globales(self.r.metricas))


class TestLineaDeTiempo(unittest.TestCase):
    def test_estados_por_tick(self):
        lt = ejecutar_escenario(simple()).linea_tiempo
        letras = {pid: "".join(s[0] for s in est) for pid, est in lt["estados"].items()}
        self.assertEqual(letras[1], "EBBEEETTT")
        self.assertEqual(letras[2], "NEBBLLEET")
        self.assertEqual(lt["cpu"], [1, 2, None, 1, 1, 1, 2, 2, None])
        self.assertEqual(lt["ticks"], list(range(9)))

    def test_interrupciones_por_tick(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 5}],
                                  "senales": [{"tick": 4, "pid": 1, "senal": "KILL"}]})
        lt = ejecutar_escenario(e).linea_tiempo
        self.assertEqual(lt["interrupciones"][0], [{"tipo": "PROCESS_ARRIVAL", "pid": 1}])
        self.assertIn({"tipo": "SIGNAL", "pid": 1, "senal": "KILL"}, lt["interrupciones"][4])

    def test_texto(self):
        texto = formatear_linea_tiempo(ejecutar_escenario(simple()).linea_tiempo)
        self.assertIn("EBBEEE...", texto)
        self.assertIn("Interrupciones atendidas", texto)

    def test_texto_en_bloques(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 30}]})
        texto = formatear_linea_tiempo(ejecutar_escenario(e).linea_tiempo, ancho=10)
        self.assertGreater(texto.count("tick "), 2)


class TestEnVivo(unittest.TestCase):
    def test_la_linea_crece_durante_la_simulacion(self):
        vistos = []

        def en_vivo(e, rec):
            if e.evento == "TICK":
                vistos.append(len(rec.linea_tiempo()["ticks"]))

        r = ejecutar_escenario(simple(), en_vivo=en_vivo)
        self.assertEqual(vistos, list(range(1, len(vistos) + 1)))
        self.assertEqual(len(vistos), len(r.linea_tiempo["ticks"]))
        self.assertEqual(r.recolector.linea_tiempo(), r.linea_tiempo)

    def test_estados_totales(self):
        g = ejecutar_escenario(simple()).metricas["globales"]
        self.assertEqual((g["ticks_listo_total"], g["ticks_bloqueado_total"],
                          g["ticks_suspendido_total"]), (2, 4, 0))

    def test_cada_proceso_tiene_un_estado_por_tick(self):
        for ruta in sorted((RAIZ / "escenarios").glob("*.json")):
            with self.subTest(ruta=ruta.name):
                lt = ejecutar_escenario(cargar_escenario(ruta)).linea_tiempo
                for pid, est in lt["estados"].items():
                    self.assertEqual(len(est), len(lt["ticks"]))

    def test_la_espera_es_lo_mismo_que_los_ticks_en_listo(self):
        for ruta in sorted((RAIZ / "escenarios").glob("*.json")):
            with self.subTest(ruta=ruta.name):
                r = ejecutar_escenario(cargar_escenario(ruta))
                for p in r.metricas["procesos"]:
                    self.assertEqual(p["espera"], p["ticks_listo"], f"P{p['pid']}")


if __name__ == "__main__":
    unittest.main()
