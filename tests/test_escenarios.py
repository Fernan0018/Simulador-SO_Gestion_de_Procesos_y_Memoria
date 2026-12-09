import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from kernel.simulacion import construir
from processes.pcb import PCB
from scenarios import (Configuracion, ConfiguracionInvalida, EscenarioInvalido,
                       cargar_escenario, ejecutar_escenario, escenario_desde_dict,
                       listar_escenarios)


def esc(procesos, **extra):
    return escenario_desde_dict({"procesos": procesos, **extra})


def proc(pid=1, llegada=0, rafaga=3, **kw):
    return {"pid": pid, "llegada": llegada, "rafaga": rafaga, **kw}


class TestConfiguracion(unittest.TestCase):
    def test_valores_por_defecto_acordados(self):
        c = Configuracion()
        self.assertEqual((c.frames, c.tamano_frame, c.frames_so, c.costo_carga, c.cpus),
                         (16, 4, 2, 2, 1))
        self.assertEqual((c.algoritmo, c.reemplazo, c.quantum), ("FCFS", "FIFO", None))

    def test_rr_sin_quantum_usa_2(self):
        self.assertEqual(Configuracion(algoritmo="rr").quantum, 2)

    def test_quantum_se_ignora_fuera_de_rr(self):
        self.assertIsNone(Configuracion(algoritmo="SJF", quantum=5).quantum)

    def test_con_vuelve_a_validar_y_normaliza(self):
        c = Configuracion(algoritmo="RR", quantum=4).con(algoritmo="fcfs")
        self.assertEqual((c.algoritmo, c.quantum), ("FCFS", None))
        with self.assertRaises(ConfiguracionInvalida):
            Configuracion().con(reemplazo="OPT")

    def test_valores_invalidos(self):
        for kw in ({"algoritmo": "SRTF"}, {"quantum": 0, "algoritmo": "RR"},
                   {"frames": 2, "frames_so": 2}, {"cpus": 2}, {"costo_carga": 0},
                   {"tamano_frame": 0}, {"frames": True}, {"reemplazo": "x"}):
            with self.subTest(kw=kw), self.assertRaises(ConfiguracionInvalida):
                Configuracion(**kw)


class TestExpropiativo(unittest.TestCase):
    """SJF expropiativo (SRTF) como parte de la configuración."""

    def test_solo_aplica_a_sjf(self):
        self.assertTrue(Configuracion(algoritmo="SJF", expropiativo=True).expropiativo)
        self.assertFalse(Configuracion(algoritmo="RR", expropiativo=True).expropiativo)
        self.assertFalse(Configuracion(algoritmo="FCFS", expropiativo=True).expropiativo)
        self.assertEqual(Configuracion(algoritmo="SJF", expropiativo=True).nombre_algoritmo, "SRTF")
        with self.assertRaises(ConfiguracionInvalida):
            Configuracion(algoritmo="SJF", expropiativo="si")

    def test_json_ida_y_vuelta(self):
        e = escenario_desde_dict({"configuracion": {"algoritmo": "SJF", "expropiativo": True},
                                  "procesos": [{"pid": 1, "llegada": 0, "rafaga": 3}]})
        self.assertTrue(e.configuracion.expropiativo)
        self.assertTrue(e.configuracion.como_dict()["expropiativo"])
        self.assertNotIn("expropiativo", e.configuracion.con(algoritmo="RR").como_dict())

    def test_ejecutar_con_srtf_expropia(self):
        e = escenario_desde_dict({"configuracion": {"algoritmo": "SJF", "expropiativo": True},
                                  "procesos": [{"pid": 1, "llegada": 0, "rafaga": 7},
                                               {"pid": 2, "llegada": 2, "rafaga": 4},
                                               {"pid": 3, "llegada": 4, "rafaga": 1},
                                               {"pid": 4, "llegada": 5, "rafaga": 4}]})
        r = ejecutar_escenario(e)
        self.assertEqual(r.razon, "TERMINADO")
        exp = [x for x in r.log.entries if x.evento == "SCHED_EXPROPIACION"]
        self.assertEqual(len(exp), 2)
        sin = ejecutar_escenario(e, expropiativo=False)
        self.assertFalse(any(x.evento == "SCHED_EXPROPIACION" for x in sin.log.entries))


class TestCargador(unittest.TestCase):
    def assertInvalido(self, datos, fragmento):
        with self.assertRaises(EscenarioInvalido) as cm:
            escenario_desde_dict(datos)
        self.assertIn(fragmento, str(cm.exception))

    def test_escenario_completo(self):
        e = escenario_desde_dict({
            "nombre": "x", "descripcion": "d",
            "configuracion": {"algoritmo": "RR", "quantum": 3,
                              "memoria": {"frames": 8, "reemplazo": "lru", "costo_carga": 3}},
            "procesos": [proc(1, 0, 6, paginas=3, prioridad=1,
                              eventos_es=[{"tick_cpu": 2, "duracion": 4}, [4, 1]],
                              referencias=[0, 1, 2], error={"tick_cpu": 5}),
                         proc(2, 1, 2)],
            "senales": [{"tick": 5, "pid": 2, "senal": "stop"}]})
        p = e.procesos[0]
        self.assertEqual(p.eventos_es, ((2, 4), (4, 1)))
        self.assertEqual((p.referencias, p.error_en, p.prioridad), ((0, 1, 2), 5, 1))
        self.assertEqual(e.senales[0].senal, "STOP")
        c = e.configuracion
        self.assertEqual((c.algoritmo, c.quantum, c.frames, c.reemplazo, c.costo_carga),
                         ("RR", 3, 8, "LRU", 3))

    def test_pcb_nuevos_en_cada_corrida(self):
        e = esc([proc(1, 0, 3, eventos_es=[[1, 2]], referencias=[0], error={"tick_cpu": 3})])
        a, b = e.crear_pcbs()[0], e.crear_pcbs()[0]
        self.assertIsNot(a, b)
        self.assertEqual((a.eventos_es, a.referencias, a.error_en), ([(1, 2)], [0], 3))

    def test_claves_desconocidas(self):
        self.assertInvalido({"procesos": [proc()], "proceso": []}, "claves desconocidas")
        self.assertInvalido({"procesos": [proc(rafga=3)]}, "claves desconocidas")
        self.assertInvalido({"procesos": [proc()], "configuracion": {"quantun": 2}}, "quantun")

    def test_claves_con_guion_bajo_son_comentarios(self):
        e = esc([proc(_nota="ok")], _comentario="x")
        self.assertEqual(len(e.procesos), 1)

    def test_procesos(self):
        self.assertInvalido({"procesos": []}, "al menos un proceso")
        self.assertInvalido({}, "procesos")
        self.assertInvalido({"procesos": [proc(1), proc(1)]}, "repetido")
        self.assertInvalido({"procesos": [proc(0)]}, "pid")
        self.assertInvalido({"procesos": [proc(rafaga=0)]}, "rafaga")
        self.assertInvalido({"procesos": [proc(llegada=-1)]}, "llegada")
        self.assertInvalido({"procesos": [proc(rafaga=True)]}, "entero")
        self.assertInvalido({"procesos": [{"pid": 1, "llegada": 0}]}, "falta la clave")

    def test_eventos_es(self):
        self.assertInvalido({"procesos": [proc(rafaga=3, eventos_es=[[3, 1]])]}, "tick_cpu")
        self.assertInvalido({"procesos": [proc(rafaga=3, eventos_es=[[0, 1]])]}, "tick_cpu")
        self.assertInvalido({"procesos": [proc(rafaga=3, eventos_es=[[1, 0]])]}, "duracion")
        self.assertInvalido({"procesos": [proc(rafaga=5, eventos_es=[[1, 1], [1, 2]])]}, "ya hay")

    def test_referencias_y_error(self):
        self.assertInvalido({"procesos": [proc(paginas=2, referencias=[0, 2])]}, "referencias[1]")
        self.assertInvalido({"procesos": [proc(rafaga=3, error={"tick_cpu": 4})]}, "tick_cpu")
        self.assertInvalido({"procesos": [proc(error={"tick_cpu": 1, "tipo": "PAGE_FAULT"})]},
                            "DIV_ZERO")

    def test_senales(self):
        self.assertInvalido({"procesos": [proc()],
                             "senales": [{"tick": 1, "pid": 9, "senal": "KILL"}]}, "no existe")
        self.assertInvalido({"procesos": [proc()],
                             "senales": [{"tick": 1, "pid": 1, "senal": "TERM"}]}, "senal")
        self.assertInvalido({"procesos": [proc()],
                             "senales": [{"tick": -1, "pid": 1, "senal": "KILL"}]}, "tick")

    def test_configuracion_invalida_se_reporta_como_escenario_invalido(self):
        self.assertInvalido({"procesos": [proc()],
                             "configuracion": {"algoritmo": "XYZ"}}, "algoritmo")
        self.assertInvalido({"procesos": [proc()],
                             "configuracion": {"memoria": {"frames": 2, "frames_so": 2}}},
                            "frames_so")

    def test_matriz(self):
        self.assertInvalido({"procesos": [proc()], "matriz": {"algoritmos": ["XYZ"]}}, "inválidos")
        self.assertInvalido({"procesos": [proc()], "matriz": {"frames": []}}, "vacía")

    def test_archivo(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "mi_escenario.json"
            ruta.write_text(json.dumps({"procesos": [proc()]}), encoding="utf-8")
            self.assertEqual(cargar_escenario(ruta).nombre, "mi_escenario")
            ruta.write_text("{ no es json", encoding="utf-8")
            with self.assertRaises(EscenarioInvalido) as cm:
                cargar_escenario(ruta)
            self.assertIn("mal formado", str(cm.exception))
            with self.assertRaises(EscenarioInvalido):
                cargar_escenario(Path(d) / "no_existe.json")


class TestEscenariosIncluidos(unittest.TestCase):
    def test_todos_cargan_y_terminan(self):
        rutas = listar_escenarios(RAIZ / "escenarios")
        self.assertGreaterEqual(len(rutas), 5)
        for ruta in rutas:
            with self.subTest(ruta=ruta.name):
                r = ejecutar_escenario(cargar_escenario(ruta))
                self.assertEqual(r.razon, "TERMINADO")


class TestEjecucion(unittest.TestCase):
    def test_instruccion_de_error_termina_el_proceso_y_libera_memoria(self):
        e = esc([proc(1, 0, 6, paginas=2, error={"tick_cpu": 3})])
        r = ejecutar_escenario(e)
        pcb = r.reloj.s.procesos[1]
        self.assertEqual(r.razon, "TERMINADO")
        self.assertEqual(r.metricas["procesos"][0]["causa_fin"], "DIV_ZERO")
        self.assertEqual(pcb.rafaga_cpu - pcb.rafaga_restante, 3)
        self.assertTrue(all(f["proceso"] != "P1" for f in r.reloj.s.memoria.mapa_frames()))
        self.assertEqual(r.metricas["globales"]["terminados_por_error"], 1)

    def test_error_gana_sobre_el_fin_de_rafaga(self):
        r = ejecutar_escenario(esc([proc(1, 0, 3, error={"tick_cpu": 3})]))
        self.assertEqual(r.metricas["procesos"][0]["causa_fin"], "DIV_ZERO")

    def test_referencias_definen_la_pagina_de_cada_tick(self):
        e = esc([proc(1, 0, 4, paginas=3, referencias=[2, 2, 0, 1])])
        reloj = construir(e.crear_pcbs(), echo=False)
        pcb = reloj.s.procesos[1]
        vistas = []
        for rest in (4, 3, 2, 1):
            pcb.rafaga_restante = rest
            vistas.append(reloj.s.pagina_de(pcb))
        self.assertEqual(vistas, [2, 2, 0, 1])

    def test_sin_referencias_se_recorren_las_paginas_en_ciclo(self):
        reloj = construir([PCB(pid=1, llegada=0, rafaga_cpu=5, paginas=2)], echo=False)
        pcb = reloj.s.procesos[1]
        vistas = []
        for rest in (5, 4, 3, 2):
            pcb.rafaga_restante = rest
            vistas.append(reloj.s.pagina_de(pcb))
        self.assertEqual(vistas, [0, 1, 0, 1])

    def test_anomalia_de_belady(self):
        e = cargar_escenario(RAIZ / "escenarios" / "belady.json")
        fallos = {(rep, n): ejecutar_escenario(e, reemplazo=rep, frames=n)
                  .metricas["globales"]["fallos_pagina"]
                  for rep in ("FIFO", "LRU") for n in (5, 6)}
        self.assertEqual(fallos, {("FIFO", 5): 9, ("FIFO", 6): 10,
                                  ("LRU", 5): 10, ("LRU", 6): 8})

    def test_senales_del_escenario(self):
        r = ejecutar_escenario(cargar_escenario(RAIZ / "escenarios" / "es_y_senales.json"))
        causas = {p["pid"]: p["causa_fin"] for p in r.metricas["procesos"]}
        self.assertEqual(causas, {1: "PROCESS_END", 2: "PROCESS_END", 3: "KILL"})
        self.assertEqual(r.metricas["globales"]["interrupciones"]["SIGNAL"], 3)

    def test_los_cambios_de_parametros_no_modifican_el_escenario(self):
        e = cargar_escenario(RAIZ / "escenarios" / "basico.json")
        a = ejecutar_escenario(e).metricas
        ejecutar_escenario(e, algoritmo="RR", quantum=2, frames=6)
        b = ejecutar_escenario(e).metricas
        self.assertEqual(a, b)
        self.assertEqual(e.configuracion.algoritmo, "FCFS")

    def test_las_corridas_son_deterministas(self):
        e = cargar_escenario(RAIZ / "escenarios" / "memoria_justa.json")
        self.assertEqual(ejecutar_escenario(e, frames=6).metricas,
                         ejecutar_escenario(e, frames=6).metricas)

    def test_pocos_frames_hacen_mas_fallos_y_tardan_mas(self):
        e = cargar_escenario(RAIZ / "escenarios" / "memoria_justa.json")
        amplio = ejecutar_escenario(e, frames=16).metricas["globales"]
        justo = ejecutar_escenario(e, frames=8).metricas["globales"]
        self.assertGreater(justo["fallos_pagina"], amplio["fallos_pagina"])
        self.assertGreater(justo["tiempo_total"], amplio["tiempo_total"])
        self.assertEqual(amplio["reemplazos"], 0)
        self.assertGreater(justo["reemplazos"], 0)


if __name__ == "__main__":
    unittest.main()


class TestSimularConsola(unittest.TestCase):
    def correr(self, *args):
        import contextlib, io
        import simular
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            codigo = simular.main([str(RAIZ / "escenarios" / "srtf_clasico.json"), "--sin-linea-tiempo",
                                   *args])
        self.assertEqual(codigo, 0)
        return next(l for l in salida.getvalue().splitlines() if l.startswith("Configuración"))

    def test_srtf_desde_la_consola(self):
        self.assertIn("SRTF", self.correr())                       # lo trae el escenario
        self.assertIn("SJF |", self.correr("--no-expropiativo"))
        self.assertIn("RR q=2", self.correr("--algoritmo", "RR"))
        self.assertIn("SRTF", self.correr("--algoritmo", "srtf"))
