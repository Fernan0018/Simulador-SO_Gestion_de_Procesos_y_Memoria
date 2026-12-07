"""Pruebas del controlador de la interfaz en vivo (no necesitan pantalla) y una
prueba de humo de la ventana (se salta si no hay pantalla disponible)."""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from scenarios import (Configuracion, ConfiguracionInvalida, cargar_escenario,
                       ejecutar_escenario, escenario_desde_dict, listar_escenarios)
from ui.controlador import SimulacionEnVivo, configuracion_desde_formulario

ESCENARIOS = listar_escenarios(RAIZ / "escenarios")


def correr_todo(sim: SimulacionEnVivo) -> int:
    pasos = 0
    while sim.paso():
        pasos += 1
    return pasos


def esc(procesos, **extra):
    return escenario_desde_dict({"procesos": procesos, **extra})


class TestSimulacionEnVivo(unittest.TestCase):
    def test_da_lo_mismo_que_ejecutar_escenario(self):
        """Avanzar tick a tick da exactamente las mismas métricas que correr todo junto."""
        for ruta in ESCENARIOS:
            with self.subTest(escenario=ruta.name):
                e = cargar_escenario(ruta)
                sim = SimulacionEnVivo(e)
                correr_todo(sim)
                r = ejecutar_escenario(e)
                self.assertEqual(sim.razon, r.razon)
                m = sim.metricas()
                self.assertEqual(m["procesos"], r.metricas["procesos"])
                self.assertEqual(m["globales"], r.metricas["globales"])
                self.assertEqual(sim.linea_tiempo(), r.linea_tiempo)

    def test_antes_de_empezar(self):
        sim = SimulacionEnVivo(cargar_escenario(ESCENARIOS[0]))
        self.assertIsNone(sim.tick_actual)
        self.assertFalse(sim.finalizada)
        self.assertIsNone(sim.cpu()["pid"])
        self.assertEqual(sim.linea_tiempo()["ticks"], [])

    def test_paso_avanza_un_tick_y_para_al_terminar(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 2}]))
        self.assertTrue(sim.paso())
        self.assertEqual(sim.tick_actual, 0)
        correr_todo(sim)
        self.assertEqual(sim.razon, "TERMINADO")
        tick = sim.tick_actual
        self.assertFalse(sim.paso())
        self.assertEqual(sim.tick_actual, tick)

    def test_eventos_nuevos_llegan_por_subscribe_y_se_vacian(self):
        sim = SimulacionEnVivo(cargar_escenario(ESCENARIOS[0]))
        sim.paso()
        eventos = sim.eventos_nuevos()
        self.assertTrue(any(e.evento == "TICK" for e in eventos))
        self.assertEqual(sim.eventos_nuevos(), [])
        self.assertEqual(len(eventos), len(sim.log.entries))

    def test_cpu_y_colas(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 5},
                                    {"pid": 2, "llegada": 0, "rafaga": 3}],
                                   configuracion={"algoritmo": "RR", "quantum": 2}))
        for _ in range(4):      # deja pasar el fallo de página inicial
            sim.paso()
        cpu, colas = sim.cpu(), sim.colas()
        self.assertEqual(cpu["quantum"], 2)
        en_cpu = [p for p in sim.filas_pcb() if p["estado"] == "EJECUCION"]
        self.assertEqual([cpu["pid"]] if cpu["pid"] else [], [p["pid"] for p in en_cpu])
        todos = set(colas["listos"]) | set(colas["bloqueados"]) | set(colas["suspendidos"])
        self.assertNotIn(cpu["pid"], todos)

    def test_reiniciar_con_otra_configuracion(self):
        sim = SimulacionEnVivo(cargar_escenario(ESCENARIOS[0]))
        correr_todo(sim)
        sim.reiniciar(sim.config.con(algoritmo="SJF"))
        self.assertIsNone(sim.tick_actual)
        self.assertIsNone(sim.razon)
        self.assertEqual(sim.config.algoritmo, "SJF")
        self.assertEqual(sim.sistema.scheduler.nombre, "SJF")
        self.assertEqual(sim.eventos_nuevos(), [])

    def test_limite_de_ticks(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 50}],
                                   configuracion={"max_ticks": 5}))
        self.assertEqual(correr_todo(sim), 5)
        self.assertEqual(sim.razon, "LIMITE")

    def test_mapa_y_pcb(self):
        sim = SimulacionEnVivo(cargar_escenario(ESCENARIOS[0]))
        sim.paso()
        self.assertEqual(len(sim.mapa_frames()), sim.config.frames)
        self.assertEqual([p["pid"] for p in sim.filas_pcb()],
                         sorted(p.pid for p in sim.escenario.procesos))


class TestConfiguracionDesdeFormulario(unittest.TestCase):
    def test_convierte_texto(self):
        c = configuracion_desde_formulario(Configuracion(), {
            "algoritmo": "rr", "quantum": " 3 ", "frames": "8", "tamano_frame": "4",
            "frames_so": "2", "costo_carga": "1", "reemplazo": "lru"})
        self.assertEqual((c.algoritmo, c.quantum, c.frames, c.reemplazo, c.costo_carga),
                         ("RR", 3, 8, "LRU", 1))

    def test_quantum_se_ignora_fuera_de_rr(self):
        c = configuracion_desde_formulario(Configuracion(), {"algoritmo": "FCFS", "quantum": "abc"})
        self.assertIsNone(c.quantum)

    def test_rr_sin_quantum_usa_el_de_por_defecto(self):
        c = configuracion_desde_formulario(Configuracion(), {"algoritmo": "RR", "quantum": ""})
        self.assertEqual(c.quantum, 2)

    def test_errores_claros(self):
        with self.assertRaisesRegex(ConfiguracionInvalida, "N \\(frames\\)"):
            configuracion_desde_formulario(Configuracion(), {"frames": "diez"})
        with self.assertRaises(ConfiguracionInvalida):
            configuracion_desde_formulario(Configuracion(), {"frames": "4", "frames_so": "4"})


class TestVentana(unittest.TestCase):
    """Abre la ventana real y corre cada escenario completo. Se salta sin pantalla."""

    def setUp(self):
        try:
            import tkinter as tk
            self.root = tk.Tk()
        except Exception as e:                      # sin Tkinter o sin pantalla
            self.skipTest(f"sin pantalla para Tkinter: {e}")
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()

    def test_corre_todos_los_escenarios(self):
        from ui.app import App
        app = App(self.root, ESCENARIOS[0])
        for ruta in ESCENARIOS:
            with self.subTest(escenario=ruta.name):
                app._cargar(ruta)
                while not app.sim.finalizada:
                    app.paso()
                self.root.update_idletasks()
                self.assertEqual(app._estado(), app.sim.razon)
                self.assertEqual(app.barra.lbl_tick.cget("text"), f"{app.sim.tick_actual:03d}")

    def test_aplicar_configuracion_invalida_muestra_error(self):
        from ui.app import App
        app = App(self.root, ESCENARIOS[0])
        app.configuracion.v["frames"].set("abc")
        app.aplicar()
        self.assertIn("entero", app.configuracion.lbl_error.cget("text"))


if __name__ == "__main__":
    unittest.main()
