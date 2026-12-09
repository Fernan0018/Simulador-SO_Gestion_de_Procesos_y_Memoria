from collections import defaultdict
from typing import Dict, List, Tuple

from kernel.interrupts import IntType
from kernel.sistema import Sistema
from processes.pcb import Estado


class Reloj:
    def __init__(self, sistema: Sistema):
        self.s = sistema
        self.tick = 0
        self.externos: Dict[int, List[Tuple[IntType, dict]]] = defaultdict(list)
        self._anunciados = set()


    def programar(self, tick: int, tipo: IntType, **payload) -> None:
        self.externos[tick].append((tipo, payload))


    @property
    def terminado(self) -> bool:
        return all(p.estado is Estado.TERMINADO for p in self.s.procesos.values())

    @property
    def estancado(self) -> bool:
        s = self.s
        hay_futuro = any(p.estado is Estado.NUEVO for p in s.procesos.values()) or \
            any(t >= self.tick and evs for t, evs in self.externos.items())
        hay_actividad = bool(s.esperas) or bool(s.ic.queue) or any(
            p.estado in (Estado.LISTO, Estado.EJECUCION) for p in s.procesos.values())
        return not (hay_futuro or hay_actividad)

    def ejecutar(self, max_ticks: int = 10_000) -> str:
        while self.tick < max_ticks:
            if self.terminado:
                return "TERMINADO"
            if self.estancado:
                return "ESTANCADO"
            self.avanzar()
        return "LIMITE"


    def avanzar(self) -> None:
        t = self.tick
        s = self.s
        if hasattr(s.scheduler, "fijar_tick"):
            s.scheduler.fijar_tick(t)
        self._levantar_llegadas(t)
        self._levantar_externos(t)
        self._avanzar_esperas(t)
        s.ic.dispatch_all(t)
        s.asignar_cpu(t)
        self._foto_del_tick(t)
        self._acumular_espera()
        self._trabajar_cpu(t)
        self.tick = t + 1

    def _levantar_llegadas(self, t):
        for pcb in self.s.procesos.values():
            if pcb.estado is Estado.NUEVO and pcb.llegada <= t \
                    and pcb.pid not in self._anunciados:
                self._anunciados.add(pcb.pid)
                self.s.ic.raise_int(t, IntType.PROCESS_ARRIVAL, pid=pcb.pid)

    def _levantar_externos(self, t):
        for tipo, payload in self.externos.get(t, []):
            self.s.ic.raise_int(t, tipo, **payload)

    def _avanzar_esperas(self, t):
        for pid in list(self.s.esperas):
            self.s.esperas[pid] -= 1
            if self.s.esperas[pid] <= 0:
                del self.s.esperas[pid]
                self.s.ic.raise_int(t, IntType.IO_COMPLETE, pid=pid)

    def _foto_del_tick(self, t):
        s = self.s
        listos = [p.pid for p in s.scheduler.listos()]
        bloqueados = [p.pid for p in s.procesos_en(Estado.BLOQUEADO)]
        suspendidos = [p.pid for p in s.procesos_en(Estado.SUSPENDIDO)]
        cpu = s.cpu.pid if s.cpu else None
        s.log.log(t, "RELOJ",
                  f"CPU: {'P' + str(cpu) if cpu else 'libre'} | listos: {listos} | "
                  f"bloqueados: {bloqueados} | suspendidos: {suspendidos}",
                  evento="TICK", pid=cpu, listos=listos, bloqueados=bloqueados,
                  suspendidos=suspendidos)

    def _acumular_espera(self):
        for pcb in self.s.procesos_en(Estado.LISTO):
            pcb.espera += 1

    def _trabajar_cpu(self, t):
        s = self.s
        pcb = s.cpu
        if pcb is None:
            return
        ahora = t + 1
        if not s.memoria.acceder(ahora, pcb.pid, s.pagina_de(pcb)):
            return
        pcb.rafaga_restante -= 1
        ctx = getattr(s.dispatcher, "contexto_activo", None)
        if ctx is not None and ctx.pid == pcb.pid:
            ctx.pc += 1
        else:
            pcb.pc += 1
        if s.quantum_restante is not None:
            s.quantum_restante -= 1
        if pcb.error_en is not None and s.consumido(pcb) == pcb.error_en:
            s.ic.raise_int(ahora, IntType.DIV_ZERO, pid=pcb.pid)
            return
        if pcb.rafaga_restante == 0:
            s.ic.raise_int(ahora, IntType.PROCESS_END, pid=pcb.pid)
            return
        pedido = next((dur for en, dur in pcb.eventos_es if en == s.consumido(pcb)), None)
        if pedido is not None:
            s.ic.raise_int(ahora, IntType.IO_REQUEST, pid=pcb.pid, duracion=pedido)
        elif s.quantum_restante == 0:
            s.ic.raise_int(ahora, IntType.TIMER, pid=pcb.pid)

