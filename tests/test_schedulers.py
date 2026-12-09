import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from kernel.simulacion import construir
from kernel.stubs import MemoriaPorDemanda
from kernel.transaction_log import TransactionLog
from processes.pcb import Estado, PCB
from processes.schedulers import Scheduler, SchedulerFCFS, SchedulerRR, SchedulerSJF


def pcb_listo(pid, rafaga=5, llegada=0, log=None):
    log = log or TransactionLog(echo=False)
    pcb = PCB(pid=pid, llegada=llegada, rafaga_cpu=rafaga)
    pcb.cambiar_estado(llegada, Estado.LISTO, log, causa="PROCESS_ARRIVAL")
    return pcb


def eventos(log, nombre=None, componente=None):
    res = log.entries
    if nombre is not None:
        res = [e for e in res if e.evento == nombre]
    if componente is not None:
        res = [e for e in res if e.componente == componente]
    return res


class TestInterfazScheduler(unittest.TestCase):
    def test_clase_base_es_abstracta(self):
        with self.assertRaises(TypeError):
            Scheduler()

    def test_subclase_incompleta_no_se_puede_instanciar(self):
        class Incompleto(Scheduler):
            def agregar(self, pcb, tick=None, motivo=None):
                pass

        with self.assertRaises(TypeError):
            Incompleto()

    def test_implementaciones_heredan_de_scheduler(self):
        for sched in (SchedulerFCFS(), SchedulerSJF(), SchedulerRR(quantum=2)):
            self.assertIsInstance(sched, Scheduler)
            self.assertEqual(sched.listos(), [])
            self.assertIsNone(sched.siguiente())


class TestSchedulerFCFS(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.sched = SchedulerFCFS(log=self.log)

    def test_orden_fifo_estricto_y_listos_no_muta(self):
        p1 = pcb_listo(1, rafaga=5, log=self.log)
        p2 = pcb_listo(2, rafaga=1, log=self.log)
        p3 = pcb_listo(3, rafaga=3, log=self.log)
        for p in (p1, p2, p3):
            self.sched.agregar(p, tick=0)

        self.assertIsNone(self.sched.quantum)
        self.assertEqual([p.pid for p in self.sched.listos()], [1, 2, 3])
        self.assertEqual([p.pid for p in self.sched.listos()], [1, 2, 3])
        self.assertIs(self.sched.siguiente(tick=0), p1)
        self.assertIs(p1.estado, Estado.LISTO)
        self.assertIs(self.sched.siguiente(tick=5), p2)
        self.assertIs(self.sched.siguiente(tick=6), p3)
        self.assertIsNone(self.sched.siguiente(tick=9))

    def test_quitar_retira_por_pid(self):
        p1, p2 = pcb_listo(1, log=self.log), pcb_listo(2, log=self.log)
        self.sched.agregar(p1)
        self.sched.agregar(p2)
        self.sched.quitar(1)
        self.assertEqual([p.pid for p in self.sched.listos()], [2])
        self.sched.quitar(99)
        self.assertEqual([p.pid for p in self.sched.listos()], [2])

    def test_fcfs_no_expropiativo_en_simulacion_y_registra_log(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=5)
        p2 = PCB(2, llegada=1, rafaga_cpu=2)
        reloj = construir([p1, p2], scheduler=SchedulerFCFS(), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.primera_ejecucion, p1.fin, p1.espera), (0, 5, 0))
        self.assertEqual((p2.primera_ejecucion, p2.fin, p2.espera), (5, 7, 4))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 1)

        encolados = eventos(reloj.s.log, "SCHED_ENCOLAR", componente="SCHED")
        seleccionados = eventos(reloj.s.log, "SCHED_SELECCION", componente="SCHED")
        self.assertEqual([e.pid for e in encolados], [1, 2])
        self.assertEqual([e.pid for e in seleccionados], [1, 2])
        self.assertTrue(all(e.datos["algoritmo"] == "FCFS" for e in encolados + seleccionados))

    def test_fcfs_cede_cpu_al_bloquearse_por_es_y_fallo_de_pagina(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=3, paginas=1, eventos_es=[(1, 2)])
        p2 = PCB(2, llegada=0, rafaga_cpu=2, paginas=1)
        reloj = construir([p1, p2], scheduler=SchedulerFCFS(),
                          crear_memoria=MemoriaPorDemanda, costo_carga=1, echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")
        self.assertIs(p1.estado, Estado.TERMINADO)
        self.assertIs(p2.estado, Estado.TERMINADO)


class TestSchedulerSJF(unittest.TestCase):
    def setUp(self):
        self.log = TransactionLog(echo=False)
        self.sched = SchedulerSJF(log=self.log)

    def test_selecciona_menor_rafaga_con_desempate_fifo(self):
        p1 = pcb_listo(1, rafaga=6, log=self.log)
        p2 = pcb_listo(2, rafaga=3, log=self.log)
        p3 = pcb_listo(3, rafaga=3, log=self.log)
        p4 = pcb_listo(4, rafaga=2, log=self.log)
        for p in (p1, p2, p3, p4):
            self.sched.agregar(p, tick=0)

        self.assertIsNone(self.sched.quantum)
        self.assertEqual([p.pid for p in self.sched.listos()], [4, 2, 3, 1])
        self.assertEqual([p.pid for p in self.sched.listos()], [4, 2, 3, 1])

        self.assertIs(self.sched.siguiente(tick=0), p4)
        self.assertIs(self.sched.siguiente(tick=2), p2)
        self.assertIs(self.sched.siguiente(tick=5), p3)
        self.assertIs(self.sched.siguiente(tick=8), p1)
        self.assertIsNone(self.sched.siguiente(tick=14))

    def test_sjf_no_expropiativo_en_simulacion(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=6)
        p2 = PCB(2, llegada=1, rafaga_cpu=4)
        p3 = PCB(3, llegada=1, rafaga_cpu=2)
        reloj = construir([p1, p2, p3], scheduler=SchedulerSJF(), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.primera_ejecucion, p1.fin), (0, 6))
        self.assertEqual((p3.primera_ejecucion, p3.fin), (6, 8))
        self.assertEqual((p2.primera_ejecucion, p2.fin), (8, 12))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 2)

        seleccionados = eventos(reloj.s.log, "SCHED_SELECCION", componente="SCHED")
        self.assertEqual([e.pid for e in seleccionados], [1, 3, 2])
        self.assertTrue(all(e.datos["algoritmo"] == "SJF" for e in seleccionados))

    def test_sjf_usa_rafaga_restante_tras_bloqueo_es(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=5, eventos_es=[(3, 2)])
        p2 = PCB(2, llegada=1, rafaga_cpu=4)
        p3 = PCB(3, llegada=4, rafaga_cpu=3)
        reloj = construir([p1, p2, p3], scheduler=SchedulerSJF(), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual(p2.fin, 7)
        self.assertEqual(p1.fin, 9)
        self.assertEqual(p3.fin, 12)

    def test_sjf_expropiativo_false_por_defecto_y_no_expropia(self):
        self.assertFalse(self.sched.expropiativo)
        sched_no_exp = SchedulerSJF(log=self.log, expropiativo=False)
        self.assertFalse(sched_no_exp.expropiativo)

        p1 = PCB(1, llegada=0, rafaga_cpu=7)
        p2 = PCB(2, llegada=2, rafaga_cpu=4)
        p3 = PCB(3, llegada=4, rafaga_cpu=1)
        p4 = PCB(4, llegada=5, rafaga_cpu=4)
        reloj = construir([p1, p2, p3, p4], scheduler=SchedulerSJF(expropiativo=False), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.primera_ejecucion, p1.fin), (0, 7))
        self.assertEqual((p3.primera_ejecucion, p3.fin), (7, 8))
        self.assertEqual((p2.primera_ejecucion, p2.fin), (8, 12))
        self.assertEqual((p4.primera_ejecucion, p4.fin), (12, 16))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 3)
        self.assertEqual(eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED"), [])

    def test_srtf_debe_expropiar_unitario_y_empate(self):
        sched = SchedulerSJF(log=self.log, expropiativo=True)
        en_cpu = pcb_listo(1, rafaga=4, llegada=0, log=self.log)
        self.assertFalse(sched.debe_expropiar(en_cpu))
        p2 = pcb_listo(2, rafaga=4, llegada=1, log=self.log)
        sched.agregar(p2, tick=1)
        self.assertFalse(sched.debe_expropiar(en_cpu))
        p3 = pcb_listo(3, rafaga=3, llegada=2, log=self.log)
        sched.agregar(p3, tick=2)
        self.assertTrue(sched.debe_expropiar(en_cpu))

    def test_srtf_caso_clasico_orden_metricas_y_log(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=7)
        p2 = PCB(2, llegada=2, rafaga_cpu=4)
        p3 = PCB(3, llegada=4, rafaga_cpu=1)
        p4 = PCB(4, llegada=5, rafaga_cpu=4)
        reloj = construir([p1, p2, p3, p4], scheduler=SchedulerSJF(expropiativo=True), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        ticks = eventos(reloj.s.log, "TICK", componente="RELOJ")
        secuencia_cpu = [e.pid for e in ticks if e.pid is not None]
        esperada = [1, 1, 2, 2, 3, 2, 2, 4, 4, 4, 4, 1, 1, 1, 1, 1]
        self.assertEqual(secuencia_cpu, esperada)

        self.assertEqual((p1.primera_ejecucion, p1.fin, p1.espera), (0, 16, 9))
        self.assertEqual((p2.primera_ejecucion, p2.fin, p2.espera), (2, 7, 1))
        self.assertEqual((p3.primera_ejecucion, p3.fin, p3.espera), (4, 5, 0))
        self.assertEqual((p4.primera_ejecucion, p4.fin, p4.espera), (7, 11, 2))

        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 5)
        cambios = eventos(reloj.s.log, "CAMBIO_CONTEXTO", componente="DISPATCH")
        self.assertEqual(
            [(e.tick, e.datos["saliente"], e.datos["entrante"]) for e in cambios],
            [(2, 1, 2), (4, 2, 3), (5, 3, 2), (7, 2, 4), (11, 4, 1)],
        )

        expropiaciones = eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED")
        self.assertEqual([(e.tick, e.pid) for e in expropiaciones], [(2, 1), (4, 2)])
        self.assertTrue(all(e.datos["expropiativo"] is True for e in expropiaciones))

    def test_srtf_empate_no_expropia_en_simulacion(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=6)
        p2 = PCB(2, llegada=2, rafaga_cpu=4)
        reloj = construir([p1, p2], scheduler=SchedulerSJF(expropiativo=True), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.primera_ejecucion, p1.fin), (0, 6))
        self.assertEqual((p2.primera_ejecucion, p2.fin), (6, 10))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 1)
        self.assertEqual(eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED"), [])

    def test_srtf_expropia_al_desbloquearse_tras_es(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=4, eventos_es=[(2, 2)])
        p2 = PCB(2, llegada=2, rafaga_cpu=5)
        reloj = construir([p1, p2], scheduler=SchedulerSJF(expropiativo=True), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        ticks = eventos(reloj.s.log, "TICK", componente="RELOJ")
        self.assertEqual([e.pid for e in ticks if e.pid is not None], [1, 1, 2, 2, 1, 1, 2, 2, 2])
        self.assertEqual((p1.fin, p2.fin), (6, 9))
        expropiaciones = eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED")
        self.assertEqual([(e.tick, e.pid) for e in expropiaciones], [(4, 2)])

    def test_construir_soporta_parametro_expropiativo(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=7)
        p2 = PCB(2, llegada=2, rafaga_cpu=4)
        reloj = construir([p1, p2], scheduler=SchedulerSJF(), expropiativo=True, echo=False)
        self.assertTrue(reloj.s.scheduler.expropiativo)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")
        self.assertEqual((p2.fin, p1.fin), (6, 11))

        p3 = PCB(1, llegada=0, rafaga_cpu=7)
        p4 = PCB(2, llegada=2, rafaga_cpu=4)
        reloj2 = construir([p3, p4], expropiativo=True, echo=False)
        self.assertIsInstance(reloj2.s.scheduler, SchedulerSJF)
        self.assertTrue(reloj2.s.scheduler.expropiativo)
        self.assertEqual(reloj2.ejecutar(), "TERMINADO")
        self.assertEqual((p4.fin, p3.fin), (6, 11))

    def test_prioridad_se_asigna_secuencialmente_al_ingresar_a_listos(self):
        for sched in (SchedulerFCFS(log=self.log), SchedulerSJF(log=self.log), SchedulerRR(quantum=2, log=self.log)):
            with self.subTest(scheduler=sched.nombre):
                p1 = pcb_listo(1, rafaga=5, llegada=0, log=self.log)
                p2 = pcb_listo(2, rafaga=2, llegada=1, log=self.log)
                p3 = pcb_listo(3, rafaga=4, llegada=2, log=self.log)
                sched.agregar(p1, tick=0)
                sched.agregar(p2, tick=1)
                sched.agregar(p3, tick=2)
                self.assertEqual([p1.prioridad, p2.prioridad, p3.prioridad], [0, 1, 2])

    def test_sjf_no_expropiativo_desempata_por_prioridad_de_cola_listos_tras_es(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=5, eventos_es=[(3, 2)])
        p2 = PCB(2, llegada=1, rafaga_cpu=4)
        p3 = PCB(3, llegada=4, rafaga_cpu=2)
        reloj = construir([p1, p2, p3], scheduler=SchedulerSJF(expropiativo=False), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p2.prioridad, p3.prioridad, p1.prioridad), (1, 2, 3))
        self.assertEqual(p2.fin, 7)
        self.assertEqual((p3.primera_ejecucion, p3.fin), (7, 9))
        self.assertEqual(p1.fin, 11)

        seleccionados = eventos(reloj.s.log, "SCHED_SELECCION", componente="SCHED")
        self.assertEqual([e.pid for e in seleccionados], [1, 2, 3, 1])


class TestSchedulerRR(unittest.TestCase):
    def test_quantum_invalido_lanza_error(self):
        for invalido in (0, -2, False, "2", 1.5):
            with self.subTest(quantum=invalido):
                with self.assertRaises(ValueError):
                    SchedulerRR(quantum=invalido)

    def test_round_robin_quantum_2_con_timer_dispatcher_y_log(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=4)
        p2 = PCB(2, llegada=0, rafaga_cpu=3)
        reloj = construir([p1, p2], scheduler=SchedulerRR(quantum=2), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.fin, p2.fin), (6, 7))
        self.assertEqual((p1.espera, p2.espera), (2, 4))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 3)

        expropiaciones = eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED")
        self.assertEqual([(e.tick, e.pid) for e in expropiaciones], [(2, 1), (4, 2)])
        self.assertTrue(all(e.datos["algoritmo"] == "RR" and e.datos["quantum"] == 2
                            for e in expropiaciones))

        selecciones = eventos(reloj.s.log, "SCHED_SELECCION", componente="SCHED")
        self.assertEqual([e.pid for e in selecciones], [1, 2, 1, 2])

    def test_round_robin_quantum_1_alterna_cada_tick(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=3)
        p2 = PCB(2, llegada=0, rafaga_cpu=2)
        reloj = construir([p1, p2], scheduler=SchedulerRR(quantum=1), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.fin, p2.fin), (5, 4))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 4)

    def test_round_robin_quantum_grande_se_comporta_como_fcfs(self):
        p1 = PCB(1, llegada=0, rafaga_cpu=3)
        p2 = PCB(2, llegada=0, rafaga_cpu=2)
        reloj = construir([p1, p2], scheduler=SchedulerRR(quantum=10), echo=False)
        self.assertEqual(reloj.ejecutar(), "TERMINADO")

        self.assertEqual((p1.fin, p2.fin), (3, 5))
        self.assertEqual(reloj.s.dispatcher.cambios_contexto, 1)
        self.assertEqual(eventos(reloj.s.log, "SCHED_EXPROPIACION", componente="SCHED"), [])


if __name__ == "__main__":
    unittest.main()

