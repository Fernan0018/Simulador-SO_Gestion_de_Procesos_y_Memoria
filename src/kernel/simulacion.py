from typing import Callable, List, Optional

from kernel.clock import Reloj
from kernel.handlers import Manejadores
from kernel.interrupts import InterruptController
from kernel.sistema import Sistema
from kernel.stubs import MemoriaSinFallos
from kernel.transaction_log import TransactionLog
from processes.dispatcher import Dispatcher
from processes.pcb import PCB
from processes.schedulers import SchedulerFCFS, SchedulerSJF


def construir(procesos: List[PCB], scheduler=None, dispatcher=None,
              crear_memoria: Optional[Callable] = None, costo_carga: int = 2,
              log: Optional[TransactionLog] = None, echo: bool = True,
              expropiativo: bool = False) -> Reloj:
    log = log or TransactionLog(echo=echo)
    ic = InterruptController(log)
    if scheduler is None:
        scheduler = SchedulerSJF(log=log, expropiativo=True) if expropiativo else SchedulerFCFS(log=log)
    elif expropiativo and hasattr(scheduler, "expropiativo"):
        scheduler.expropiativo = True
    dispatcher = dispatcher or Dispatcher(log)
    sistema = Sistema(log, ic, scheduler, dispatcher, None, procesos, costo_carga)
    crear_memoria = crear_memoria or MemoriaSinFallos
    sistema.memoria = crear_memoria(log, ic, sistema.procesos)
    Manejadores(sistema).registrar()
    return Reloj(sistema)

