from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple


class Estado(Enum):
    NUEVO = "NUEVO"
    LISTO = "LISTO"
    EJECUCION = "EJECUCION"
    BLOQUEADO = "BLOQUEADO"
    SUSPENDIDO = "SUSPENDIDO"
    TERMINADO = "TERMINADO"


TRANSICIONES = {
    Estado.NUEVO: {Estado.LISTO},
    Estado.LISTO: {Estado.EJECUCION,
                   Estado.SUSPENDIDO,
                   Estado.TERMINADO},
    Estado.EJECUCION: {Estado.LISTO,
                       Estado.BLOQUEADO,
                       Estado.SUSPENDIDO,
                       Estado.TERMINADO},
    Estado.BLOQUEADO: {Estado.LISTO,
                       Estado.SUSPENDIDO,
                       Estado.TERMINADO},
    Estado.SUSPENDIDO: {Estado.LISTO,
                        Estado.BLOQUEADO,
                        Estado.TERMINADO},
    Estado.TERMINADO: set(),
}


class TransicionInvalida(Exception):
    pass


@dataclass
class PCB:
    pid: int
    llegada: int
    rafaga_cpu: int
    prioridad: int = 0
    paginas: int = 1
    eventos_es: List[Tuple[int, int]] = field(default_factory=list)
    estado: Estado = Estado.NUEVO
    rafaga_restante: Optional[int] = None
    tabla_paginas: Dict[int, Optional[int]] = field(default_factory=dict)
    primera_ejecucion: Optional[int] = None
    fin: Optional[int] = None
    espera: int = 0
    espera_es: bool = False
    pc: int = 0
    registros: Dict[str, int] = field(default_factory=dict)
    referencias: List[int] = field(default_factory=list)
    error_en: Optional[int] = None

    def __post_init__(self):
        if self.rafaga_restante is None:
            self.rafaga_restante = self.rafaga_cpu

    def puede_pasar_a(self, nuevo: Estado) -> bool:
        return nuevo in TRANSICIONES[self.estado]

    def cambiar_estado(self, tick: int, nuevo: Estado, log, causa: str = ""):
        if not self.puede_pasar_a(nuevo):
            raise TransicionInvalida(
                f"P{self.pid}: {self.estado.value} -> {nuevo.value} no está permitida")

        antes = self.estado
        self.estado = nuevo

        if nuevo is Estado.EJECUCION and self.primera_ejecucion is None:
            self.primera_ejecucion = tick
        if nuevo is Estado.TERMINADO:
            self.fin = tick
            self.espera_es = False
        if nuevo is Estado.BLOQUEADO and antes is Estado.EJECUCION:
            self.espera_es = True
        if nuevo is Estado.LISTO and antes is Estado.BLOQUEADO:
            self.espera_es = False

        mensaje = f"P{self.pid} pasa de {antes.value} a {nuevo.value}"
        if causa:
            mensaje += f" ({causa})"
        return log.log(tick, "SCHED", mensaje, evento="CAMBIO_ESTADO",
                       pid=self.pid, antes=antes.value, despues=nuevo.value,
                       causa=causa)


    def es_completada(self, tick: int, log):
        if self.estado is Estado.BLOQUEADO:
            return self.cambiar_estado(tick, Estado.LISTO, log, causa="IO_COMPLETE")
        if self.estado is Estado.SUSPENDIDO and self.espera_es:
            self.espera_es = False
            return log.log(tick, "SCHED",
                           f"P{self.pid} termina su E/S estando SUSPENDIDO (sigue suspendido)",
                           evento="ES_COMPLETADA_SUSPENDIDO", pid=self.pid,
                           antes=self.estado.value, despues=self.estado.value)
        return None

    def reanudar(self, tick: int, log):
        destino = Estado.BLOQUEADO if self.espera_es else Estado.LISTO
        return self.cambiar_estado(tick, destino, log, causa="CONT")
