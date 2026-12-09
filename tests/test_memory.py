import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from kernel.interrupts import InterruptController, IntType
from kernel.simulacion import construir
from kernel.transaction_log import TransactionLog
from memory import Memoria
from processes.dispatcher import Dispatcher
from processes.pcb import PCB, Estado
from processes.schedulers import SchedulerRR


class TestMemoria(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.eventos = []
        self.log.subscribe(self.eventos.append)
        self.ic = InterruptController(self.log)
        self.p1 = PCB(pid=1, llegada=0, rafaga_cpu=6, paginas=4)
        self.p2 = PCB(pid=2, llegada=0, rafaga_cpu=6, paginas=4)
        self.procesos = {1: self.p1, 2: self.p2}

    def test_mapa_frames_inicial_y_asignacion(self):
        mem = Memoria(self.log, self.ic, self.procesos, num_frames=4, tamano_frame=4, frames_so=1)
        mapa = mem.mapa_frames()

        self.assertEqual(len(mapa), 4)
        self.assertEqual(mapa[0], {"frame": 0, "inicio": 0, "fin": 3, "proceso": "SO", "pagina": None, "estado": None})
        self.assertEqual(mapa[1]["proceso"], "SO (libre)")

        # Primer acceso falla, asigna frame 1 y levanta PAGE_FAULT
        self.p1.cambiar_estado(0, Estado.LISTO, self.log)
        self.p1.cambiar_estado(0, Estado.EJECUCION, self.log)
        hit = mem.acceder(tick=1, pid=1, pagina=2)

        self.assertFalse(hit)
        self.assertEqual(self.p1.tabla_paginas, {2: 1})

        # Verificamos que la interrupción PAGE_FAULT quedó encolada y se despacha
        recibidas = []
        self.ic.register(IntType.PAGE_FAULT, lambda tick, **kw: recibidas.append((tick, kw)))
        self.ic.dispatch_all(1)
        self.assertEqual(recibidas, [(1, {"pid": 1, "pagina": 2})])

        # Segundo acceso a la misma página da hit
        self.assertTrue(mem.acceder(tick=3, pid=1, pagina=2))

        mapa_actual = mem.mapa_frames()
        self.assertEqual(mapa_actual[1], {
            "frame": 1,
            "inicio": 4,
            "fin": 7,
            "proceso": "P1",
            "pagina": 2,
            "estado": "EJECUCION",
        })

    def test_reemplazo_fifo_vs_lru_secuencia_referencias(self):
        # Secuencia clásica de 13 referencias con 3 frames disponibles para usuario (frames 1, 2, 3)
        referencias = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]

        # 1. Prueba con FIFO (10 fallos en 3 frames)
        p_fifo = PCB(pid=1, llegada=0, rafaga_cpu=20, paginas=8)
        mem_fifo = Memoria(self.log, self.ic, {1: p_fifo}, num_frames=4, tamano_frame=4, frames_so=1, algoritmo="FIFO")
        for t, pag in enumerate(referencias):
            mem_fifo.acceder(tick=t, pid=1, pagina=pag)

        self.assertEqual(mem_fifo.fallos_pagina, 10)
        self.assertEqual(set(p_fifo.tabla_paginas.keys()), {0, 2, 3})

        # 2. Prueba con LRU (9 fallos en 3 frames)
        p_lru = PCB(pid=1, llegada=0, rafaga_cpu=20, paginas=8)
        mem_lru = Memoria(self.log, self.ic, {1: p_lru}, num_frames=4, tamano_frame=4, frames_so=1, algoritmo="LRU")
        for t, pag in enumerate(referencias):
            mem_lru.acceder(tick=t, pid=1, pagina=pag)

        self.assertEqual(mem_lru.fallos_pagina, 9)
        self.assertEqual(set(p_lru.tabla_paginas.keys()), {0, 2, 3})

    def test_liberar_es_idempotente(self):
        mem = Memoria(self.log, self.ic, self.procesos, num_frames=5, tamano_frame=4, frames_so=1)
        mem.acceder(tick=0, pid=1, pagina=0)
        mem.acceder(tick=1, pid=1, pagina=1)

        mem.liberar(tick=5, pid=1)
        self.assertEqual(self.p1.tabla_paginas, {})
        self.assertTrue(all(f["proceso"] in ("SO", "SO (libre)") for f in mem.mapa_frames()))

        liberados_antes = sum(1 for e in self.eventos if e.evento == "FRAME_LIBERADO")
        self.assertEqual(liberados_antes, 2)

        # Llamar una segunda vez no debe lanzar errores ni duplicar eventos de liberación
        mem.liberar(tick=6, pid=1)
        liberados_despues = sum(1 for e in self.eventos if e.evento == "FRAME_LIBERADO")
        self.assertEqual(liberados_despues, liberados_antes)

    def test_integracion_punta_a_punta_con_nucleo(self):
        procesos = [
            PCB(pid=1, llegada=0, rafaga_cpu=4, paginas=3),
            PCB(pid=2, llegada=1, rafaga_cpu=3, paginas=2),
        ]
        log = TransactionLog(echo=False)
        eventos_sim = []
        log.subscribe(eventos_sim.append)

        reloj = construir(
            procesos,
            scheduler=SchedulerRR(quantum=2, log=log),
            dispatcher=Dispatcher(log),
            crear_memoria=lambda l, ic, procs: Memoria(
                l, ic, procs, num_frames=5, tamano_frame=4, frames_so=2, algoritmo="LRU"
            ),
            costo_carga=2,
            log=log,
        )

        resultado = reloj.ejecutar()
        self.assertEqual(resultado, "TERMINADO")
        self.assertTrue(all(p.estado == Estado.TERMINADO for p in procesos))

        tipos_eventos = {e.evento for e in eventos_sim}
        self.assertIn("FRAME_ASIGNADO", tipos_eventos)
        self.assertIn("REEMPLAZO_PAGINA", tipos_eventos)
        self.assertIn("FRAME_LIBERADO", tipos_eventos)


if __name__ == "__main__":
    unittest.main()

class TestPaginasEnTransito(unittest.TestCase):
    """Una página recién cargada no se le quita a su dueño antes de que la use
    (antes, con pocos frames y varios procesos, la simulación no terminaba nunca)."""

    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.ic = InterruptController(self.log)
        self.p = {pid: PCB(pid=pid, llegada=0, rafaga_cpu=6, paginas=2) for pid in (1, 2, 3)}

    def mem(self, frames_usuario=1):
        return Memoria(self.log, self.ic, self.p, num_frames=frames_usuario + 1, tamano_frame=4,
                       frames_so=1, algoritmo="FIFO", costo_carga=2)

    def test_otro_proceso_no_roba_la_pagina_en_carga(self):
        mem = self.mem()
        self.assertFalse(mem.acceder(1, 1, 0))          # P1 falla: frame 1 para P1
        self.assertFalse(mem.acceder(2, 2, 0))          # P2 falla, pero no hay frame que quitar
        self.assertEqual(self.p[1].tabla_paginas, {0: 1})
        self.assertEqual(self.p[2].tabla_paginas, {})
        self.assertTrue(any(e.evento == "SIN_FRAME" for e in self.log.entries))
        self.assertTrue(mem.acceder(3, 1, 0))           # P1 vuelve y la encuentra
        self.assertFalse(mem.acceder(4, 2, 0))          # ahora sí se puede reemplazar
        self.assertEqual(self.p[2].tabla_paginas, {0: 1})

    def test_el_propio_proceso_si_puede_reemplazarla(self):
        mem = self.mem()
        mem.acceder(1, 1, 0)
        self.assertFalse(mem.acceder(2, 1, 1))
        self.assertEqual(self.p[1].tabla_paginas, {1: 1})

    def test_dueno_suspendido_no_retiene_el_frame(self):
        mem = self.mem()
        mem.acceder(1, 1, 0)
        self.p[1].estado = Estado.SUSPENDIDO
        mem.acceder(2, 2, 0)
        self.assertEqual(self.p[2].tabla_paginas, {0: 1})

    def test_la_proteccion_vence(self):
        mem = self.mem()
        mem.acceder(1, 1, 0)
        mem.acceder(1 + mem.plazo_bloqueo() + 1, 2, 0)
        self.assertEqual(self.p[2].tabla_paginas, {0: 1})

    def test_ya_no_hay_thrashing_sin_salida(self):
        """Escenario encontrado con pruebas aleatorias: antes llegaba a LIMITE."""
        from scenarios import ejecutar_escenario, escenario_desde_dict
        e = escenario_desde_dict({
            "configuracion": {"algoritmo": "RR", "quantum": 2, "max_ticks": 2000,
                              "memoria": {"frames": 3, "frames_so": 1, "reemplazo": "FIFO",
                                          "costo_carga": 1}},
            "procesos": [
                {"pid": 1, "llegada": 4, "rafaga": 3, "paginas": 1},
                {"pid": 2, "llegada": 7, "rafaga": 6, "paginas": 4},
                {"pid": 3, "llegada": 5, "rafaga": 6, "paginas": 4, "eventos_es": [[5, 4]],
                 "referencias": [0, 1]},
                {"pid": 4, "llegada": 1, "rafaga": 2, "paginas": 2, "eventos_es": [[1, 3]]},
                {"pid": 5, "llegada": 3, "rafaga": 5, "paginas": 2, "error": {"tick_cpu": 3}},
                {"pid": 6, "llegada": 6, "rafaga": 3, "paginas": 1}]})
        for algoritmo in ("FCFS", "SJF", "RR"):
            for reemplazo in ("FIFO", "LRU"):
                with self.subTest(algoritmo=algoritmo, reemplazo=reemplazo):
                    r = ejecutar_escenario(e, algoritmo=algoritmo, reemplazo=reemplazo)
                    self.assertEqual(r.razon, "TERMINADO")
