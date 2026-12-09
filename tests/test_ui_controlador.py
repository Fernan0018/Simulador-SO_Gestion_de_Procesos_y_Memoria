"""Pruebas del controlador de la interfaz en vivo (no necesitan pantalla) y una
prueba de humo de la ventana (se salta si no hay pantalla disponible)."""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from scenarios import (Configuracion, ConfiguracionInvalida, EscenarioInvalido, cargar_escenario,
                       ejecutar_escenario, escenario_desde_dict, listar_escenarios)
from kernel.simulacion import construir
from kernel.transaction_log import TransactionLog
from metrics import RecolectorMetricas
from processes.dispatcher import Dispatcher
from scenarios.config import crear_memoria, crear_scheduler
from ui.controlador import (SimulacionEnVivo, configuracion_desde_formulario, escenario_a_dict,
                            procesos_desde_formulario)

ESCENARIOS = listar_escenarios(RAIZ / "escenarios")


def sin_marcas(lt: dict) -> dict:
    """La línea de tiempo sin las marcas de expropiación que agrega la interfaz."""
    return {k: v for k, v in lt.items() if k != "expropiaciones"}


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
                self.assertEqual(sin_marcas(sim.linea_tiempo()), r.linea_tiempo)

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


def formulario(**cambios):
    base = {"pid": "10", "cantidad": "1", "llegada": "0", "separacion": "1", "rafaga": "4",
            "paginas": "2", "es_tick": "", "es_duracion": ""}
    return {**base, **{k: str(v) for k, v in cambios.items()}}


class TestAgregarProcesos(unittest.TestCase):
    def test_formulario_crea_varios_procesos(self):
        specs = procesos_desde_formulario(formulario(cantidad=3, llegada=2, separacion=5,
                                                     es_tick=2, es_duracion=3), [1, 2])
        self.assertEqual([(p.pid, p.llegada) for p in specs], [(10, 2), (11, 7), (12, 12)])
        self.assertTrue(all(p.eventos_es == ((2, 3),) and p.rafaga == 4 for p in specs))

    def test_formulario_errores_claros(self):
        casos = [(dict(pid="x"), "PID"), (dict(pid=1), "ya existe P1"),
                 (dict(es_tick=2), "E/S"), (dict(es_tick=4, es_duracion=1), "menor que la ráfaga"),
                 (dict(rafaga=0), "Ráfaga"), (dict(cantidad=10_000), "máximo"),
                 (dict(llegada=3), "tick 5")]
        for cambios, texto in casos:
            with self.subTest(cambios=cambios), self.assertRaisesRegex(EscenarioInvalido, texto):
                procesos_desde_formulario(formulario(**{"llegada": 5, **cambios}), [1], llegada_minima=5)

    def test_agregar_antes_de_empezar_reinicia(self):
        sim = SimulacionEnVivo(cargar_escenario(RAIZ / "escenarios" / "basico.json"))
        en_vivo = sim.agregar_procesos(procesos_desde_formulario(formulario(pid=5), [1, 2, 3, 4]))
        self.assertFalse(en_vivo)
        self.assertEqual(len(sim.procesos), 5)
        self.assertEqual(sim.siguiente_pid(), 6)

    def test_agregar_en_vivo_da_lo_mismo_que_tenerlo_desde_el_inicio(self):
        """Agregar un proceso a mitad de la simulación (que llega después) da el mismo
        resultado que correr el escenario con ese proceso desde el principio."""
        for ruta in ESCENARIOS:
            with self.subTest(escenario=ruta.name):
                e = cargar_escenario(ruta)
                sim = SimulacionEnVivo(e)
                for _ in range(4):
                    sim.paso()
                pids = [p.pid for p in e.procesos]
                specs = procesos_desde_formulario(
                    formulario(pid=max(pids) + 1, cantidad=2, llegada=6, separacion=3, rafaga=5,
                               es_tick=2, es_duracion=2), pids, llegada_minima=sim.reloj.tick)
                self.assertTrue(sim.agregar_procesos(specs))
                correr_todo(sim)
                r = ejecutar_escenario(sim.escenario)
                self.assertEqual(sim.razon, r.razon)
                self.assertEqual(sim.metricas(), r.metricas)
                self.assertEqual(sin_marcas(sim.linea_tiempo()), r.linea_tiempo)

    def test_agregar_despues_de_terminar_sigue_la_simulacion(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 2}]))
        correr_todo(sim)
        self.assertEqual(sim.razon, "TERMINADO")
        sim.agregar_procesos(procesos_desde_formulario(
            formulario(pid=2, llegada=sim.reloj.tick), [1], llegada_minima=sim.reloj.tick))
        self.assertFalse(sim.finalizada)
        correr_todo(sim)
        self.assertEqual(sim.razon, "TERMINADO")
        self.assertEqual(sim.metricas()["globales"]["completados"], 2)

    def test_no_se_puede_agregar_en_el_pasado(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 9}]))
        for _ in range(5):
            sim.paso()
        spec = escenario_desde_dict({"procesos": [{"pid": 2, "llegada": 1, "rafaga": 2}]}).procesos
        with self.assertRaises(EscenarioInvalido):
            sim.agregar_procesos(list(spec))
        self.assertEqual(len(sim.escenario.procesos), 1)

    def test_quitar_proceso_y_sus_senales(self):
        sim = SimulacionEnVivo(cargar_escenario(RAIZ / "escenarios" / "es_y_senales.json"))
        sim.paso()
        sim.quitar_proceso(2)
        self.assertIsNone(sim.tick_actual)
        self.assertEqual([p.pid for p in sim.escenario.procesos], [1, 3])
        self.assertTrue(all(s.pid != 2 for s in sim.escenario.senales))
        with self.assertRaises(EscenarioInvalido):
            sim.quitar_proceso(99)

    def test_no_se_puede_quitar_el_ultimo(self):
        sim = SimulacionEnVivo(esc([{"pid": 1, "llegada": 0, "rafaga": 2}]))
        with self.assertRaises(EscenarioInvalido):
            sim.quitar_proceso(1)

    def test_guardar_y_volver_a_cargar_da_el_mismo_escenario(self):
        for ruta in ESCENARIOS:
            with self.subTest(escenario=ruta.name):
                e = cargar_escenario(ruta)
                self.assertEqual(escenario_desde_dict(escenario_a_dict(e)), e)

    def test_escenario_actual_usa_la_configuracion_aplicada(self):
        sim = SimulacionEnVivo(cargar_escenario(ESCENARIOS[0]))
        sim.reiniciar(sim.config.con(algoritmo="SJF", frames=8))
        guardado = escenario_desde_dict(escenario_a_dict(sim.escenario_actual()))
        self.assertEqual((guardado.configuracion.algoritmo, guardado.configuracion.frames), ("SJF", 8))


CLASICO = [{"pid": 1, "llegada": 0, "rafaga": 7}, {"pid": 2, "llegada": 2, "rafaga": 4},
           {"pid": 3, "llegada": 4, "rafaga": 1}, {"pid": 4, "llegada": 5, "rafaga": 4}]


class TestSJFExpropiativo(unittest.TestCase):
    """Caso clásico de docs/guia_ui_sjf_expropiativo.md."""

    def sim(self, expropiativo=True):
        sim = SimulacionEnVivo(esc(CLASICO))
        sim.reiniciar(sim.config.con(algoritmo="SJF", expropiativo=expropiativo))
        return sim

    def test_formulario_solo_con_sjf(self):
        base = Configuracion()
        leer = lambda alg, ex: configuracion_desde_formulario(
            base, {"algoritmo": alg, "expropiativo": ex}).expropiativo
        self.assertTrue(leer("SJF", True))
        self.assertFalse(leer("SJF", False))
        self.assertFalse(leer("RR", True))

    def test_caso_clasico_srtf(self):
        """Avanzar tick a tick con SRTF da lo mismo que el núcleo corriendo solo
        (`construir(..., expropiativo=True)`), con la misma memoria paginada."""
        sim = self.sim()
        correr_todo(sim)
        self.assertEqual(sim.razon, "TERMINADO")

        cfg = sim.config
        log = TransactionLog(echo=False)
        procesos = sim.escenario.crear_pcbs()
        rec = RecolectorMetricas(log, pids=[p.pid for p in procesos])
        reloj = construir(procesos, scheduler=crear_scheduler(cfg, log), dispatcher=Dispatcher(log),
                          crear_memoria=crear_memoria(cfg), costo_carga=cfg.costo_carga, log=log,
                          expropiativo=True)
        razon = reloj.ejecutar(max_ticks=cfg.max_ticks)
        self.assertEqual(sim.razon, razon)
        self.assertEqual(sim.metricas(), rec.resumen(procesos, reloj.s.dispatcher.cambios_contexto,
                                                     reloj.tick, razon))
        exp = [e for e in log.entries if e.evento == "SCHED_EXPROPIACION"]
        self.assertGreater(len(exp), 0)
        self.assertEqual(sim.expropiaciones, len(exp))
        lt = sim.linea_tiempo()
        self.assertEqual({k: v for k, v in lt.items() if k != "expropiaciones"}, rec.linea_tiempo())
        self.assertEqual(sum(len(v) for v in lt["expropiaciones"].values()), len(exp))
        self.assertEqual(sim.cpu()["algoritmo"], "SJF · SRTF")

    def test_desmarcado_es_igual_a_sjf_de_siempre(self):
        sim = self.sim(expropiativo=False)
        correr_todo(sim)
        r = ejecutar_escenario(sim.escenario, algoritmo="SJF")
        self.assertEqual(sim.metricas(), r.metricas)
        self.assertEqual(sim.expropiaciones, 0)
        self.assertNotIn("expropiaciones", sim.linea_tiempo())

    def test_se_apaga_con_otro_algoritmo_o_escenario(self):
        sim = self.sim()
        sim.reiniciar(sim.config.con(algoritmo="RR"))
        self.assertFalse(sim.expropiativo)
        sim.reiniciar(sim.config.con(algoritmo="SJF", expropiativo=True))
        self.assertTrue(sim.expropiativo)
        sim.reiniciar()                                  # Reiniciar conserva el modo
        self.assertTrue(sim.expropiativo)
        sim.reiniciar(escenario=cargar_escenario(ESCENARIOS[0]))
        self.assertFalse(sim.expropiativo)

    def test_guardar_conserva_srtf(self):
        sim = self.sim()
        guardado = escenario_desde_dict(escenario_a_dict(sim.escenario_actual()))
        self.assertTrue(guardado.configuracion.expropiativo)
        self.assertTrue(SimulacionEnVivo(guardado).expropiativo)

    def test_prioridad_por_ingreso_en_la_tabla(self):
        sim = self.sim(expropiativo=False)
        sim.paso()
        filas = {f["pid"]: f for f in sim.filas_pcb()}
        self.assertEqual(filas[1]["prioridad"], 0)
        self.assertIsNone(filas[2]["prioridad"])         # aún NUEVO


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
        self.root.update()          # deja correr lo pendiente antes de cerrar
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

    def test_agregar_quitar_y_guardar_desde_la_ventana(self):
        import tempfile
        from ui.app import App
        from ui.vistas.procesos import DialogoAgregar, DialogoQuitar
        app = App(self.root, RAIZ / "escenarios" / "basico.json")
        for _ in range(3):
            app.paso()
        app.agregar_procesos()
        dialogo = [w for w in self.root.winfo_children() if isinstance(w, DialogoAgregar)][0]
        self.assertEqual(dialogo.v["pid"].get(), "5")
        self.assertEqual(dialogo.v["llegada"].get(), "3")
        dialogo.v["llegada"].set("1")
        dialogo._ok()                                   # en el pasado: error, sigue abierto
        self.assertIn("tick 3", dialogo.lbl_error.cget("text"))
        dialogo.v["llegada"].set("4")
        dialogo.v["cantidad"].set("2")
        dialogo._ok()
        self.assertFalse(dialogo.winfo_exists())
        self.assertEqual(app.sim.tick_actual, 2)        # entró en vivo, sin reiniciar
        self.assertEqual(len(app.sim.procesos), 6)
        self.assertIn("modificado", app.barra.lbl_escenario.cget("text"))
        while not app.sim.finalizada:
            app.paso()
        self.assertEqual(app.sim.razon, "TERMINADO")
        app.quitar_proceso()
        dq = [w for w in self.root.winfo_children() if isinstance(w, DialogoQuitar)][0]
        dq.v.set("P6")
        dq._ok()
        self.assertEqual(len(app.sim.escenario.procesos), 5)
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "mio.json"
            app.guardar_en(ruta)
            self.assertEqual(len(cargar_escenario(ruta).procesos), 5)
        self.assertEqual(app.nombre, "mio.json")
        self.assertNotIn("modificado", app.barra.lbl_escenario.cget("text"))

    def test_checkbox_srtf(self):
        from ui.app import App
        app = App(self.root, RAIZ / "escenarios" / "basico.json")
        cfg = app.configuracion
        self.assertEqual(str(cfg.chk_expropiativo.cget("state")), "disabled")   # basico usa FCFS
        cfg.v_algoritmo.set("SJF"); cfg._algoritmo_cambiado()
        self.assertEqual(str(cfg.chk_expropiativo.cget("state")), "normal")
        self.assertFalse(cfg.v_expropiativo.get())
        cfg.v_expropiativo.set(True)
        app.aplicar()
        self.assertTrue(app.sim.expropiativo)
        self.assertTrue(cfg.v_expropiativo.get())
        cfg.v_algoritmo.set("RR"); cfg._algoritmo_cambiado()
        self.assertFalse(cfg.v_expropiativo.get())
        app.aplicar()
        self.assertFalse(app.sim.expropiativo)

    def test_aplicar_configuracion_invalida_muestra_error(self):
        from ui.app import App
        app = App(self.root, ESCENARIOS[0])
        app.configuracion.v["frames"].set("abc")
        app.aplicar()
        self.assertIn("entero", app.configuracion.lbl_error.cget("text"))


if __name__ == "__main__":
    unittest.main()
