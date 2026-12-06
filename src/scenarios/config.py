"""Configuración de una simulación (sección 10 de docs/arquitectura.md).

Valores por defecto acordados por el grupo: N=16 frames, T=4, K=2, costo de
carga de página = 2 ticks, 1 CPU. Round Robin usa quantum 2 si no se indica.
"""
from dataclasses import dataclass, replace
from typing import Callable, Optional

from memory import Memoria
from processes.schedulers import SchedulerFCFS, SchedulerRR, SchedulerSJF

ALGORITMOS = ("FCFS", "SJF", "RR")
REEMPLAZOS = ("FIFO", "LRU")
QUANTUM_POR_DEFECTO = 2


class ConfiguracionInvalida(ValueError):
    """Un parámetro de configuración tiene un valor que el simulador no admite."""


def _entero(campo: str, valor, minimo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ConfiguracionInvalida(f"{campo} debe ser un entero (recibido: {valor!r})")
    if valor < minimo:
        raise ConfiguracionInvalida(f"{campo} debe ser >= {minimo} (recibido: {valor})")
    return valor


@dataclass(frozen=True)
class Configuracion:
    algoritmo: str = "FCFS"             # FCFS | SJF | RR
    quantum: Optional[int] = None       # solo RR (por defecto 2); en FCFS/SJF se ignora
    frames: int = 16                    # N: frames físicos en total
    tamano_frame: int = 4               # T: tamaño de página/frame
    frames_so: int = 2                  # K: frames reservados para el SO
    reemplazo: str = "FIFO"             # FIFO | LRU
    costo_carga: int = 2                # ticks que tarda cargar una página
    cpus: int = 1                       # por ahora solo 1
    max_ticks: int = 10_000             # tope de seguridad de la simulación

    def __post_init__(self):
        algoritmo = str(self.algoritmo).strip().upper()
        if algoritmo not in ALGORITMOS:
            raise ConfiguracionInvalida(
                f"algoritmo debe ser uno de {ALGORITMOS} (recibido: {self.algoritmo!r})")
        reemplazo = str(self.reemplazo).strip().upper()
        if reemplazo not in REEMPLAZOS:
            raise ConfiguracionInvalida(
                f"reemplazo debe ser uno de {REEMPLAZOS} (recibido: {self.reemplazo!r})")
        if algoritmo == "RR":
            quantum = QUANTUM_POR_DEFECTO if self.quantum is None \
                else _entero("quantum", self.quantum, 1)
        else:
            quantum = None
        _entero("frames", self.frames, 2)
        _entero("tamano_frame", self.tamano_frame, 1)
        _entero("frames_so", self.frames_so, 0)
        _entero("costo_carga", self.costo_carga, 1)
        _entero("max_ticks", self.max_ticks, 1)
        if _entero("cpus", self.cpus, 1) != 1:
            raise ConfiguracionInvalida("cpus: por ahora solo se admite 1 CPU")
        if self.frames_so >= self.frames:
            raise ConfiguracionInvalida(
                f"frames_so ({self.frames_so}) debe ser menor que frames ({self.frames}): "
                "tiene que quedar al menos un frame para los procesos")
        object.__setattr__(self, "algoritmo", algoritmo)
        object.__setattr__(self, "reemplazo", reemplazo)
        object.__setattr__(self, "quantum", quantum)

    def con(self, **cambios) -> "Configuracion":
        """Copia con algunos parámetros cambiados (se vuelve a validar)."""
        return replace(self, **cambios)

    @property
    def frames_usuario(self) -> int:
        return self.frames - self.frames_so

    def etiqueta(self) -> str:
        alg = self.algoritmo if self.quantum is None else f"RR q={self.quantum}"
        return f"{alg} | N={self.frames} | {self.reemplazo}"

    def como_dict(self) -> dict:
        return {"algoritmo": self.algoritmo, "quantum": self.quantum,
                "memoria": {"frames": self.frames, "tamano_frame": self.tamano_frame,
                            "frames_so": self.frames_so, "reemplazo": self.reemplazo,
                            "costo_carga": self.costo_carga},
                "cpus": self.cpus, "max_ticks": self.max_ticks}


def crear_scheduler(config: Configuracion, log=None):
    if config.algoritmo == "FCFS":
        return SchedulerFCFS(log=log)
    if config.algoritmo == "SJF":
        return SchedulerSJF(log=log)
    return SchedulerRR(quantum=config.quantum, log=log)


def crear_memoria(config: Configuracion) -> Callable:
    """Devuelve `crear_memoria(log, ic, procesos)` como pide `kernel.simulacion.construir`."""
    def fabrica(log, ic, procesos):
        return Memoria(log, ic, procesos, num_frames=config.frames,
                       tamano_frame=config.tamano_frame, frames_so=config.frames_so,
                       algoritmo=config.reemplazo)
    return fabrica
