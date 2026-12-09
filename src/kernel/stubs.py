from collections import deque
from typing import Optional

from kernel.interrupts import IntType
from processes.pcb import PCB


class SchedulerBasico:
    def __init__(self, quantum: Optional[int] = None):
        self.quantum = quantum
        self.cola = deque()

    def agregar(self, pcb: PCB) -> None:
        self.cola.append(pcb)

    def siguiente(self) -> Optional[PCB]:
        return self.cola.popleft() if self.cola else None

    def quitar(self, pid: int) -> None:
        self.cola = deque(p for p in self.cola if p.pid != pid)

    def listos(self) -> list:
        return list(self.cola)


class MemoriaSinFallos:
    def __init__(self, log, ic, procesos=None):
        self.log, self.ic, self.procesos = log, ic, procesos or {}

    def acceder(self, tick, pid, pagina) -> bool:
        return True

    def liberar(self, tick, pid) -> None:
        pass

    def mapa_frames(self):
        return []


class MemoriaPorDemanda:
    def __init__(self, log, ic, procesos=None):
        self.log, self.ic, self.procesos = log, ic, procesos or {}
        self.cargadas = set()

    def acceder(self, tick, pid, pagina) -> bool:
        if (pid, pagina) in self.cargadas:
            return True
        self.cargadas.add((pid, pagina))
        self.ic.raise_int(tick, IntType.PAGE_FAULT, pid=pid, pagina=pagina)
        return False

    def liberar(self, tick, pid) -> None:
        self.cargadas = {c for c in self.cargadas if c[0] != pid}

    def mapa_frames(self):
        return []

