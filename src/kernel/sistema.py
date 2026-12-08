"""Estado compartido que usan el reloj y los manejadores."""
from typing import Dict, List, Optional

from processes.pcb import PCB, Estado


class Sistema:
    def __init__(self, log, ic, scheduler, dispatcher, memoria, procesos,
                 costo_carga: int = 2):
        self.log = log
        self.ic = ic
        self.scheduler = scheduler
        if getattr(self.scheduler, "log", None) is None and hasattr(self.scheduler, "vincular_log"):
            self.scheduler.vincular_log(log)
        self.dispatcher = dispatcher
        self.memoria = memoria
        self.costo_carga = costo_carga          # ticks que tarda cargar una página
        self.procesos: Dict[int, PCB] = {p.pid: p for p in procesos}

        self.cpu: Optional[PCB] = None          # proceso en EJECUCION
        self.ultimo: Optional[PCB] = None       # último que tuvo la CPU
        self.quantum_restante: Optional[int] = None
        self.esperas: Dict[int, int] = {}       # pid -> ticks que faltan para IO_COMPLETE

    # --- consultas ---------------------------------------------------------

    def procesos_en(self, estado: Estado) -> List[PCB]:
        return [p for p in self.procesos.values() if p.estado is estado]

    @staticmethod
    def consumido(pcb: PCB) -> int:
        """Ticks de CPU que el proceso ya usó."""
        return pcb.rafaga_cpu - pcb.rafaga_restante

    def pagina_de(self, pcb: PCB) -> int:
        """Página que el proceso usa en su próximo tick de CPU.

        Si el escenario define `referencias`, usa esa secuencia (en ciclo si el
        proceso consume más ticks que referencias). Si no, regla por defecto:
        recorre sus páginas en ciclo (0, 1, ..., 0, 1, ...).
        """
        if pcb.referencias:
            return pcb.referencias[self.consumido(pcb) % len(pcb.referencias)]
        return self.consumido(pcb) % max(1, pcb.paginas)

    # --- CPU ---------------------------------------------------------------

    def liberar_cpu(self, pcb: PCB) -> None:
        if self.cpu is pcb:
            if hasattr(self.dispatcher, "guardar_contexto"):
                self.dispatcher.guardar_contexto(pcb)
            self.cpu = None
            self.quantum_restante = None

    def asignar_cpu(self, tick: int) -> None:
        """Si la CPU está libre (o el scheduler decide expropiar), elige y despacha."""
        if hasattr(self.scheduler, "fijar_tick"):
            self.scheduler.fijar_tick(tick)
        if self.cpu is not None:
            debe_expropiar = getattr(self.scheduler, "debe_expropiar", None)
            if debe_expropiar is None or not debe_expropiar(self.cpu):
                return
            saliente = self.cpu
            self.liberar_cpu(saliente)
            saliente.cambiar_estado(tick, Estado.LISTO, self.log, causa="EXPROPIACION")
            if hasattr(self.scheduler, "al_expropiar"):
                self.scheduler.al_expropiar(saliente, tick=tick)
            else:
                self.scheduler.agregar(saliente)
        pcb = self.scheduler.siguiente()
        if pcb is None:
            return
        self.dispatcher.despachar(tick, self.ultimo, pcb)
        self.cpu = pcb
        self.ultimo = pcb
        self.quantum_restante = getattr(self.scheduler, "quantum", None)
