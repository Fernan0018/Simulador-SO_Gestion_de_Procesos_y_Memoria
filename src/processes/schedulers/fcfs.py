"""Planificador FCFS (First Come First Served), no expropiativo."""
from collections import deque
from typing import Deque, List, Optional

from processes.pcb import PCB
from processes.schedulers.base import Scheduler


class SchedulerFCFS(Scheduler):
    """Cola FIFO estricta según el orden de llegada a la cola de listos."""

    nombre = "FCFS"

    def __init__(self, log=None):
        super().__init__(log=log, quantum=None)
        self.cola: Deque[PCB] = deque()

    def agregar(self, pcb: PCB, tick: Optional[int] = None,
                motivo: Optional[str] = None) -> None:
        self._asignar_prioridad_cola(pcb)
        self.cola.append(pcb)
        detalle = f" ({motivo})" if motivo else ""
        self._registrar(
            tick,
            f"[FCFS] P{pcb.pid} encolado en LISTOS{detalle} | cola: {[p.pid for p in self.cola]}",
            evento="SCHED_ENCOLAR",
            pid=pcb.pid,
            motivo=motivo or "llegada a cola",
            cola=[p.pid for p in self.cola],
        )

    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        if not self.cola:
            return None
        pcb = self.cola.popleft()
        self._registrar(
            tick,
            f"[FCFS] Selecciona P{pcb.pid} (orden FIFO) | restantes: {[p.pid for p in self.cola]}",
            evento="SCHED_SELECCION",
            pid=pcb.pid,
            motivo="primero en llegar (FIFO)",
            restantes=[p.pid for p in self.cola],
        )
        return pcb

    def quitar(self, pid: int) -> None:
        self.cola = deque(p for p in self.cola if p.pid != pid)

    def listos(self) -> List[PCB]:
        return list(self.cola)
