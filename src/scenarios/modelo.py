from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from processes.pcb import PCB
from scenarios.config import Configuracion


@dataclass(frozen=True)
class ProcesoSpec:
    pid: int
    llegada: int
    rafaga: int
    prioridad: int = 0
    paginas: int = 1
    eventos_es: Tuple[Tuple[int, int], ...] = ()
    referencias: Tuple[int, ...] = ()
    error_en: Optional[int] = None

    def crear_pcb(self) -> PCB:
        return PCB(pid=self.pid, llegada=self.llegada, rafaga_cpu=self.rafaga,
                   prioridad=self.prioridad, paginas=self.paginas,
                   eventos_es=list(self.eventos_es), referencias=list(self.referencias),
                   error_en=self.error_en)


@dataclass(frozen=True)
class SenalSpec:
    tick: int
    pid: int
    senal: str


@dataclass(frozen=True)
class Escenario:
    nombre: str
    procesos: Tuple[ProcesoSpec, ...]
    senales: Tuple[SenalSpec, ...] = ()
    configuracion: Configuracion = Configuracion()
    descripcion: str = ""
    matriz: Optional[Dict[str, list]] = None

    def crear_pcbs(self) -> List[PCB]:
        return [p.crear_pcb() for p in self.procesos]

