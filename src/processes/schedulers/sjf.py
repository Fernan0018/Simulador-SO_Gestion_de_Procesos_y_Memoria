"""Planificador SJF (Shortest Job First), configurable entre no expropiativo y expropiativo (SRTF).

Según docs/arquitectura.md (§5.3 y §14) y docs/contratos.md (§2):
- Esquema: no expropiativo por defecto (`expropiativo=False`), o expropiativo / SRTF
  (`expropiativo=True`) cuando un proceso listo tiene una `rafaga_restante`
  estrictamente menor que el proceso actualmente en CPU.
- Criterio: menor `rafaga_restante` del PCB.
- Desempate: orden de llegada (`llegada`) y orden FIFO en la cola de listos.
"""
from collections import deque
from typing import Deque, List, Optional

from processes.pcb import PCB
from processes.schedulers.base import Scheduler


class SchedulerSJF(Scheduler):
    """Planificador Shortest Job First (SJF) con soporte opcional de expropiación (SRTF)."""

    nombre = "SJF"

    def __init__(self, log=None, expropiativo: bool = False):
        super().__init__(log=log, quantum=None)
        self.expropiativo: bool = bool(expropiativo)
        self.cola: Deque[PCB] = deque()

    @property
    def _etiqueta(self) -> str:
        return "SRTF" if self.expropiativo else "SJF"

    def _clave(self, pcb: PCB) -> tuple:
        return (pcb.rafaga_restante, pcb.llegada)

    def debe_expropiar(self, en_cpu: PCB) -> bool:
        """Devuelve True si en modo expropiativo hay un proceso listo estrictamente más corto."""
        if not self.expropiativo or en_cpu is None or not self.cola:
            return False
        mejor = min(self.cola, key=self._clave)
        return mejor.rafaga_restante < en_cpu.rafaga_restante

    def al_expropiar(self, pcb: PCB, tick: Optional[int] = None) -> None:
        """Registra la expropiación SRTF y reencola el proceso desalojado."""
        self._registrar(
            tick,
            f"[{self._etiqueta}] P{pcb.pid} expropiado (ráfaga restante={pcb.rafaga_restante}) por proceso más corto",
            evento="SCHED_EXPROPIACION",
            pid=pcb.pid,
            rafaga_restante=pcb.rafaga_restante,
            expropiativo=self.expropiativo,
            motivo="proceso mas corto en cola",
        )
        self.agregar(pcb, tick=tick, motivo="expropiado por SRTF")

    def agregar(self, pcb: PCB, tick: Optional[int] = None,
                motivo: Optional[str] = None) -> None:
        self.cola.append(pcb)
        detalle = f" ({motivo})" if motivo else ""
        orden = [p.pid for p in self.listos()]
        self._registrar(
            tick,
            f"[{self._etiqueta}] P{pcb.pid} encolado en LISTOS (ráfaga restante={pcb.rafaga_restante}){detalle} | orden: {orden}",
            evento="SCHED_ENCOLAR",
            pid=pcb.pid,
            rafaga_restante=pcb.rafaga_restante,
            expropiativo=self.expropiativo,
            motivo=motivo or "llegada a cola",
            cola=orden,
        )

    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        if not self.cola:
            return None
        # `min` conserva el primero encontrado en caso de empate en (rafaga_restante, llegada).
        elegido = min(self.cola, key=self._clave)
        self.cola.remove(elegido)
        restantes = [p.pid for p in self.listos()]
        self._registrar(
            tick,
            f"[{self._etiqueta}] Selecciona P{elegido.pid} (menor ráfaga restante={elegido.rafaga_restante}) | restantes: {restantes}",
            evento="SCHED_SELECCION",
            pid=elegido.pid,
            rafaga_restante=elegido.rafaga_restante,
            expropiativo=self.expropiativo,
            motivo="menor rafaga_restante (desempate por llegada/FIFO)",
            restantes=restantes,
        )
        return elegido

    def quitar(self, pid: int) -> None:
        self.cola = deque(p for p in self.cola if p.pid != pid)

    def listos(self) -> List[PCB]:
        # `sorted` es estable: mantiene orden por llegada y FIFO ante empate de `rafaga_restante`.
        return sorted(self.cola, key=self._clave)
