from abc import ABC, abstractmethod
from typing import List, Optional

from processes.pcb import PCB


class Scheduler(ABC):
    nombre: str = "SCHEDULER"

    def __init__(self, log=None, quantum: Optional[int] = None):
        self.log = log
        self.quantum: Optional[int] = quantum
        self._tick_actual: int = 0
        self._siguiente_prioridad: int = 0

    def _asignar_prioridad_cola(self, pcb: PCB) -> int:
        pcb.prioridad = self._siguiente_prioridad
        self._siguiente_prioridad += 1
        return pcb.prioridad

    def vincular_log(self, log) -> None:
        self.log = log

    def fijar_tick(self, tick: int) -> None:
        self._tick_actual = tick

    def _tick(self, tick: Optional[int]) -> int:
        return self._tick_actual if tick is None else tick

    def _registrar(self, tick: Optional[int], mensaje: str, evento: str,
                   pid: Optional[int] = None, **datos) -> None:
        if self.log is None:
            return
        self.log.log(
            self._tick(tick),
            "SCHED",
            mensaje,
            evento=evento,
            pid=pid,
            algoritmo=self.nombre,
            **datos,
        )

    @abstractmethod
    def agregar(self, pcb: PCB, tick: Optional[int] = None,
                motivo: Optional[str] = None) -> None:
        pass

    @abstractmethod
    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        pass

    @abstractmethod
    def quitar(self, pid: int) -> None:
        pass

    @abstractmethod
    def listos(self) -> List[PCB]:
        pass

    def debe_expropiar(self, en_cpu: PCB) -> bool:
        return False

