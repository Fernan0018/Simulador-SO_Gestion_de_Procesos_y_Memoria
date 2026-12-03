"""Planificador SJF (Shortest Job First), no expropiativo.

Según docs/arquitectura.md (§5.3 y §14) y docs/contratos.md (§2):
- Esquema: no expropiativo (el proceso en CPU no se interrumpe al llegar otro más corto).
- Criterio: menor `rafaga_restante` del PCB.
- Desempate: orden de entrada a la cola de listos (FIFO).
"""
from collections import deque
from typing import Deque, List, Optional

from processes.pcb import PCB
from processes.schedulers.base import Scheduler


class SchedulerSJF(Scheduler):
    """Planificador Shortest Job First no expropiativo por `rafaga_restante`."""

    nombre = "SJF"

    def __init__(self, log=None):
        super().__init__(log=log, quantum=None)
        self.cola: Deque[PCB] = deque()

    def agregar(self, pcb: PCB, tick: Optional[int] = None,
                motivo: Optional[str] = None) -> None:
        self.cola.append(pcb)
        detalle = f" ({motivo})" if motivo else ""
        orden = [p.pid for p in self.listos()]
        self._registrar(
            tick,
            f"[SJF] P{pcb.pid} encolado en LISTOS (ráfaga restante={pcb.rafaga_restante}){detalle} | orden: {orden}",
            evento="SCHED_ENCOLAR",
            pid=pcb.pid,
            rafaga_restante=pcb.rafaga_restante,
            motivo=motivo or "llegada a cola",
            cola=orden,
        )

    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        if not self.cola:
            return None
        # `min` conserva el primero encontrado en caso de empate (desempate FIFO).
        elegido = min(self.cola, key=lambda p: p.rafaga_restante)
        self.cola.remove(elegido)
        restantes = [p.pid for p in self.listos()]
        self._registrar(
            tick,
            f"[SJF] Selecciona P{elegido.pid} (menor ráfaga restante={elegido.rafaga_restante}) | restantes: {restantes}",
            evento="SCHED_SELECCION",
            pid=elegido.pid,
            rafaga_restante=elegido.rafaga_restante,
            motivo="menor rafaga_restante (desempate FIFO)",
            restantes=restantes,
        )
        return elegido

    def quitar(self, pid: int) -> None:
        self.cola = deque(p for p in self.cola if p.pid != pid)

    def listos(self) -> List[PCB]:
        # `sorted` es estable: mantiene orden FIFO ante empate de `rafaga_restante`.
        return sorted(self.cola, key=lambda p: p.rafaga_restante)
