import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from kernel.simulacion import construir
from kernel.stubs import SchedulerBasico
from kernel.transaction_log import TransactionLog
from processes.dispatcher import Dispatcher
from processes.pcb import Estado, PCB, TransicionInvalida


def pcb_listo(pid, rafaga=5, log=None, **kw):
    log = log or TransactionLog(echo=False)
    pcb = PCB(pid=pid, llegada=0, rafaga_cpu=rafaga, **kw)
    pcb.cambiar_estado(0, Estado.LISTO, log, causa="PROCESS_ARRIVAL")
    return pcb


class TestSeparacionSchedulerDispatcher(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.scheduler = SchedulerBasico()
        self.dispatcher = Dispatcher(self.log)

    def test_scheduler_solo_selecciona_sin_cambiar_estado_ni_contexto(self):
        p1 = pcb_listo(1, log=self.log)
        p2 = pcb_listo(2, log=self.log)
        self.scheduler.agregar(p1)
        self.scheduler.agregar(p2)
        eventos_antes = len(self.log.entries)

        elegido = self.scheduler.siguiente()

        self.assertIs(elegido, p1)
        self.assertIs(p1.estado, Estado.LISTO)
        self.assertEqual([p.pid for p in self.scheduler.listos()], [2])
        self.assertEqual(self.dispatcher.cambios_contexto, 0)
        self.assertIsNone(self.dispatcher.contexto_activo)
        self.assertEqual(len(self.log.entries), eventos_antes)

    def test_dispatcher_ejecuta_despacho_elegido_por_scheduler(self):
        p1 = pcb_listo(1, log=self.log)
        self.scheduler.agregar(p1)

        elegido = self.scheduler.siguiente()
        self.dispatcher.despachar(tick=1, saliente=None, entrante=elegido)

        self.assertIs(elegido.estado, Estado.EJECUCION)
        self.assertIs(self.dispatcher.proceso_actual, elegido)
        self.assertIsNotNone(self.dispatcher.contexto_activo)
        self.assertEqual(self.dispatcher.contexto_activo.pid, 1)


class TestCambioDeContexto(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.dispatcher = Dispatcher(self.log)

    def test_primer_despacho_carga_contexto_sin_contar_cambio(self):
        p1 = pcb_listo(1, log=self.log, pc=2, registros={"AX": 10}, tabla_paginas={0: 3})

        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)

        self.assertEqual(self.dispatcher.cambios_contexto, 0)
        self.assertIs(p1.estado, Estado.EJECUCION)
        ctx = self.dispatcher.contexto_activo
        self.assertEqual(ctx.pid, 1)
        self.assertEqual(ctx.pc, 2)
        self.assertEqual(ctx.registros, {"AX": 10})
        self.assertEqual(ctx.tabla_paginas, {0: 3})
        self.assertEqual([e for e in self.log.entries if e.evento == "CAMBIO_CONTEXTO"], [])

    def test_guarda_contexto_saliente_y_carga_contexto_entrante(self):
        p1 = pcb_listo(1, log=self.log, pc=0, registros={"AX": 1, "BX": 2})
        p2 = pcb_listo(2, log=self.log, pc=4, registros={"AX": 99})

        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)
        # Simula ejecución de P1 modificando el estado activo en la CPU
        self.dispatcher.contexto_activo.pc = 3
        self.dispatcher.contexto_activo.registros["AX"] = 42
        self.dispatcher.contexto_activo.registros["CX"] = 7

        # P1 pasa a LISTO por fin de quantum antes de despachar P2
        p1.cambiar_estado(3, Estado.LISTO, self.log, causa="TIMER")
        self.dispatcher.despachar(tick=3, saliente=p1, entrante=p2)

        # Contexto de P1 guardado en su PCB
        self.assertEqual(p1.pc, 3)
        self.assertEqual(p1.registros, {"AX": 42, "BX": 2, "CX": 7})

        # Contexto de P2 cargado en la CPU
        ctx = self.dispatcher.contexto_activo
        self.assertEqual(ctx.pid, 2)
        self.assertEqual(ctx.pc, 4)
        self.assertEqual(ctx.registros, {"AX": 99})
        self.assertIs(p2.estado, Estado.EJECUCION)

        # Mutar la CPU mientras corre P2 no altera los registros guardados de P1
        self.dispatcher.contexto_activo.registros["AX"] = 500
        self.assertEqual(p1.registros["AX"], 42)

        # Al volver a despachar P1, se restaura exactamente su contexto guardado
        p2.cambiar_estado(5, Estado.LISTO, self.log, causa="TIMER")
        self.dispatcher.despachar(tick=5, saliente=p2, entrante=p1)
        self.assertEqual(p2.registros["AX"], 500)
        self.assertEqual(self.dispatcher.contexto_activo.pid, 1)
        self.assertEqual(self.dispatcher.contexto_activo.pc, 3)
        self.assertEqual(self.dispatcher.contexto_activo.registros, {"AX": 42, "BX": 2, "CX": 7})

    def test_expropiacion_directa_pasa_saliente_a_listo(self):
        p1 = pcb_listo(1, log=self.log)
        p2 = pcb_listo(2, log=self.log)
        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)
        self.assertIs(p1.estado, Estado.EJECUCION)

        self.dispatcher.despachar(tick=2, saliente=p1, entrante=p2)

        self.assertIs(p1.estado, Estado.LISTO)
        self.assertIs(p2.estado, Estado.EJECUCION)
        self.assertEqual(self.dispatcher.cambios_contexto, 1)

    def test_mismo_proceso_no_incrementa_contador_ni_loguea_cambio(self):
        p1 = pcb_listo(1, log=self.log)
        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)
        self.dispatcher.contexto_activo.pc = 2
        p1.cambiar_estado(2, Estado.LISTO, self.log, causa="TIMER")

        self.dispatcher.despachar(tick=2, saliente=p1, entrante=p1)

        self.assertEqual(self.dispatcher.cambios_contexto, 0)
        self.assertEqual(p1.pc, 2)
        self.assertEqual(self.dispatcher.contexto_activo.pc, 2)
        self.assertIs(p1.estado, Estado.EJECUCION)
        self.assertEqual([e for e in self.log.entries if e.evento == "CAMBIO_CONTEXTO"], [])

    def test_despacho_invalido_no_incrementa_contador_ni_loguea(self):
        p1 = pcb_listo(1, log=self.log)
        p2 = PCB(pid=2, llegada=0, rafaga_cpu=5)  # NUEVO -> no puede pasar a EJECUCION
        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)

        with self.assertRaises(TransicionInvalida):
            self.dispatcher.despachar(tick=1, saliente=p1, entrante=p2)

        self.assertEqual(self.dispatcher.cambios_contexto, 0)
        self.assertEqual([e for e in self.log.entries if e.evento == "CAMBIO_CONTEXTO"], [])

    def test_entrante_none_lanza_error(self):
        with self.assertRaises(ValueError):
            self.dispatcher.despachar(tick=0, saliente=None, entrante=None)


class TestContadorYLogTransaccional(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.dispatcher = Dispatcher(self.log)

    def test_contador_acumulativo_y_evento_cambio_contexto(self):
        p1 = pcb_listo(1, log=self.log)
        p2 = pcb_listo(2, log=self.log)
        p3 = pcb_listo(3, log=self.log)

        self.dispatcher.despachar(tick=0, saliente=None, entrante=p1)
        self.dispatcher.contexto_activo.pc = 2
        p1.cambiar_estado(2, Estado.LISTO, self.log, causa="TIMER")
        self.dispatcher.despachar(tick=2, saliente=p1, entrante=p2)

        self.dispatcher.contexto_activo.pc = 1
        p2.cambiar_estado(3, Estado.TERMINADO, self.log, causa="PROCESS_END")
        self.dispatcher.despachar(tick=3, saliente=p2, entrante=p3)

        self.assertEqual(self.dispatcher.cambios_contexto, 2)
        self.assertEqual(
            self.dispatcher.metricas(),
            {"cambios_contexto": 2, "proceso_actual": 3},
        )

        cambios = [e for e in self.log.entries if e.evento == "CAMBIO_CONTEXTO"]
        self.assertEqual(len(cambios), 2)

        self.assertEqual(cambios[0].componente, "DISPATCH")
        self.assertEqual(cambios[0].tick, 2)
        self.assertEqual(cambios[0].pid, 2)
        self.assertEqual(cambios[0].datos["saliente"], 1)
        self.assertEqual(cambios[0].datos["entrante"], 2)
        self.assertEqual(cambios[0].datos["pc_saliente"], 2)
        self.assertEqual(cambios[0].datos["pc_entrante"], 0)
        self.assertEqual(cambios[0].datos["total"], 1)

        self.assertEqual(cambios[1].tick, 3)
        self.assertEqual(cambios[1].pid, 3)
        self.assertEqual(cambios[1].datos["saliente"], 2)
        self.assertEqual(cambios[1].datos["entrante"], 3)
        self.assertEqual(cambios[1].datos["pc_saliente"], 1)
        self.assertEqual(cambios[1].datos["pc_entrante"], 0)
        self.assertEqual(cambios[1].datos["total"], 2)

        self.dispatcher.reiniciar_contador()
        self.assertEqual(self.dispatcher.cambios_contexto, 0)


class TestIntegracionSimulacion(unittest.TestCase):
    def test_round_robin_actualiza_pc_contador_y_log(self):
        p1 = PCB(pid=1, llegada=0, rafaga_cpu=4)
        p2 = PCB(pid=2, llegada=0, rafaga_cpu=3)

        reloj = construir([p1, p2], scheduler=SchedulerBasico(quantum=2), echo=False)
        razon = reloj.ejecutar()

        self.assertEqual(razon, "TERMINADO")
        self.assertIsInstance(reloj.s.dispatcher, Dispatcher)
        self.assertEqual(p1.pc, 4)
        self.assertEqual(p2.pc, 3)
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 3)
        cambios = [e for e in reloj.s.log.entries if e.evento == "CAMBIO_CONTEXTO"]
        self.assertEqual(len(cambios), 3)
        self.assertEqual([(c.datos["saliente"], c.datos["entrante"]) for c in cambios],
                         [(1, 2), (2, 1), (1, 2)])


if __name__ == "__main__":
    unittest.main()
