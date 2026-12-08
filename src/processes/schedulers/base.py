"""Interfaz base para los planificadores de corto plazo (Scheduler).

Sigue la sección 5.3 de docs/arquitectura.md y docs/contratos.md.
El Scheduler únicamente administra la cola de procesos LISTOS y decide cuál
es el siguiente proceso en tomar la CPU; no cambia estados ni ejecuta el
cambio de contexto (responsabilidad del Dispatcher).
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from processes.pcb import PCB


class Scheduler(ABC):
    """Interfaz común para los algoritmos de planificación de corto plazo."""

    nombre: str = "SCHEDULER"

    def __init__(self, log=None, quantum: Optional[int] = None):
        self.log = log
        self.quantum: Optional[int] = quantum
        self._tick_actual: int = 0
        self._siguiente_prioridad: int = 0

    def _asignar_prioridad_cola(self, pcb: PCB) -> int:
        """Asigna `pcb.prioridad` según el orden de ingreso a LISTOS (0, 1, 2...; 0 > 1)."""
        pcb.prioridad = self._siguiente_prioridad
        self._siguiente_prioridad += 1
        return pcb.prioridad

    def vincular_log(self, log) -> None:
        """Asocia el TransactionLog del sistema al planificador."""
        self.log = log

    def fijar_tick(self, tick: int) -> None:
        """Actualiza el tick actual para los registros del planificador."""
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
        """Agrega un proceso en estado LISTO a la cola de listos."""

    @abstractmethod
    def siguiente(self, tick: Optional[int] = None) -> Optional[PCB]:
        """Selecciona, retira y devuelve el próximo proceso listo, o None."""

    @abstractmethod
    def quitar(self, pid: int) -> None:
        """Retira un proceso de la cola por PID (usado por KILL y STOP)."""

    @abstractmethod
    def listos(self) -> List[PCB]:
        """Devuelve los procesos listos en el orden en que `siguiente()` los elegiría."""

    def debe_expropiar(self, en_cpu: PCB) -> bool:
        """Indica si algún proceso en la cola de listos debe expropiar a `en_cpu`."""
        return False
