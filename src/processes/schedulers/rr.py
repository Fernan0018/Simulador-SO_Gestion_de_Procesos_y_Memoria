"""Planificador Round Robin (RR) con quantum configurable."""
from collections import deque
from typing import Deque, List, Optional

from processes.pcb import PCB
from processes.schedulers.base import Scheduler


class SchedulerRR(Scheduler):
    """Cola FIFO con quantum configurable y expropiación por interrupción TIMER."""

    nombre = "RR"

    def __init__(self, quantum: int = 2, log=None):
        if not isinstance(quantum, int) or isinstance(quantum, bool) or quantum <= 0:
            raise ValueError("El quantum debe ser un entero positivo mayor que 0")
        super().__init__(log=log, quantum=quantum)
        self.cola: Deque[PCB] = deque()

    def agregar(self, pcb: PCB, tick: Optional[int] = None,
                motivo: Optional[str] = None) -> None:
        self._asignar_prioridad_cola(pcb)
        self.cola.append(pcb)
        detalle = f" ({motivo})" if motivo else ""
        self._registrar(
            tick,
            f"[RR q={self.quantum}] P{pcb.pid} encolado en LISTOS{detalle} | cola: {[p.pid for p in self.cola]}",
            evento="SCHED_ENCOLAR",
            pid=pcb.pid,
            quantum=self.quantum,
            motivo=motivo or "llegada a cola",
            cola=[p.pid for p in self.cola],
        )

    def al_expirar_quantum(self, pcb: PCB, tick: Optional[int] = None) -> None:
        """Registra la expropiación por TIMER y reencola el proceso al final."""
        self._registrar(
            tick,
            f"[RR q={self.quantum}] P{pcb.pid} expropiado por fin de quantum (TIMER)",
            evento="SCHED_EXPROPIACION",
            pid=pcb.pid,
            quantum=self.quantum,
            motivo="TIMER",
        )
        self.agregar(pcb, tick=tick, motivo="fin de quantum")

    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        if not self.cola:
            return None
        pcb = self.cola.popleft()
        self._registrar(
            tick,
            f"[RR q={self.quantum}] Selecciona P{pcb.pid} (turno FIFO) | restantes: {[p.pid for p in self.cola]}",
            evento="SCHED_SELECCION",
            pid=pcb.pid,
            quantum=self.quantum,
            motivo="siguiente turno Round Robin",
            restantes=[p.pid for p in self.cola],
        )
        return pcb

    def quitar(self, pid: int) -> None:
        self.cola = deque(p for p in self.cola if p.pid != pid)

    def listos(self) -> List[PCB]:
        return list(self.cola)
