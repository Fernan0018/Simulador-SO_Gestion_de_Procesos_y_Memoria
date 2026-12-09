from dataclasses import dataclass
from typing import Callable, Optional

from kernel.interrupts import IntType
from kernel.simulacion import construir
from kernel.transaction_log import TransactionLog
from metrics import RecolectorMetricas
from processes.dispatcher import Dispatcher
from scenarios.config import Configuracion, crear_memoria, crear_scheduler
from scenarios.modelo import Escenario


@dataclass
class Resultado:
    escenario: Escenario
    configuracion: Configuracion
    razon: str
    reloj: object
    log: TransactionLog
    recolector: RecolectorMetricas
    metricas: dict
    linea_tiempo: dict


def ejecutar_escenario(escenario: Escenario, configuracion: Optional[Configuracion] = None,
                       echo: bool = False, en_vivo: Optional[Callable] = None,
                       **cambios) -> Resultado:
    config = configuracion or escenario.configuracion
    if cambios:
        config = config.con(**cambios)

    log = TransactionLog(echo=echo)
    procesos = escenario.crear_pcbs()
    recolector = RecolectorMetricas(log, pids=[p.pid for p in procesos])
    if en_vivo is not None:
        log.subscribe(lambda e: en_vivo(e, recolector))
    reloj = construir(procesos,
                      scheduler=crear_scheduler(config, log),
                      dispatcher=Dispatcher(log),
                      crear_memoria=crear_memoria(config),
                      costo_carga=config.costo_carga,
                      log=log)
    for s in escenario.senales:
        reloj.programar(s.tick, IntType.SIGNAL, pid=s.pid, senal=s.senal)

    razon = reloj.ejecutar(max_ticks=config.max_ticks)
    metricas = recolector.resumen(procesos, reloj.s.dispatcher.cambios_contexto,
                                  reloj.tick, razon)
    return Resultado(escenario, config, razon, reloj, log, recolector, metricas,
                     recolector.linea_tiempo())

