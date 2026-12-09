from dataclasses import dataclass, field
from typing import Dict, Optional

from processes.pcb import Estado, PCB


@dataclass
class ContextoCPU:
    pid: int
    pc: int = 0
    registros: Dict[str, int] = field(default_factory=dict)
    tabla_paginas: Dict[int, Optional[int]] = field(default_factory=dict)


class Dispatcher:
    def __init__(self, log):
        self.log = log
        self._cambios_contexto: int = 0
        self.contexto_activo: Optional[ContextoCPU] = None
        self._proceso_actual: Optional[PCB] = None

    @property
    def cambios_contexto(self) -> int:
        return self._cambios_contexto

    @property
    def proceso_actual(self) -> Optional[PCB]:
        return self._proceso_actual

    def metricas(self) -> dict:
        return {
            "cambios_contexto": self._cambios_contexto,
            "proceso_actual": self.contexto_activo.pid if self.contexto_activo else None,
        }

    def reiniciar_contador(self) -> None:
        self._cambios_contexto = 0

    def guardar_contexto(self, pcb: PCB) -> None:
        if self.contexto_activo is not None and self.contexto_activo.pid == pcb.pid:
            pcb.pc = self.contexto_activo.pc
            pcb.registros = dict(self.contexto_activo.registros)
            self.contexto_activo = None
            if self._proceso_actual is pcb:
                self._proceso_actual = None
        else:
            consumido = pcb.rafaga_cpu - (pcb.rafaga_restante or 0)
            if consumido > pcb.pc:
                pcb.pc = consumido

    def cargar_contexto(self, pcb: PCB) -> ContextoCPU:
        self.contexto_activo = ContextoCPU(
            pid=pcb.pid,
            pc=pcb.pc,
            registros=dict(pcb.registros),
            tabla_paginas=dict(pcb.tabla_paginas),
        )
        self._proceso_actual = pcb
        return self.contexto_activo

    def despachar(self, tick: int, saliente: Optional[PCB], entrante: PCB) -> None:
        if entrante is None:
            raise ValueError("El proceso entrante no puede ser None")

        if not entrante.puede_pasar_a(Estado.EJECUCION):
            entrante.cambiar_estado(tick, Estado.EJECUCION, self.log, causa="dispatcher")

        if saliente is not None:
            self.guardar_contexto(saliente)
            if saliente is not entrante and saliente.estado is Estado.EJECUCION:
                saliente.cambiar_estado(tick, Estado.LISTO, self.log, causa="dispatcher")

        if saliente is not None and saliente is not entrante:
            self._cambios_contexto += 1
            self.log.log(
                tick,
                "DISPATCH",
                f"Cambio de contexto P{saliente.pid} -> P{entrante.pid} "
                f"(PC {saliente.pc} -> {entrante.pc})",
                evento="CAMBIO_CONTEXTO",
                pid=entrante.pid,
                saliente=saliente.pid,
                entrante=entrante.pid,
                pc_saliente=saliente.pc,
                pc_entrante=entrante.pc,
                total=self._cambios_contexto,
            )

        entrante.cambiar_estado(tick, Estado.EJECUCION, self.log, causa="dispatcher")
        self.cargar_contexto(entrante)

