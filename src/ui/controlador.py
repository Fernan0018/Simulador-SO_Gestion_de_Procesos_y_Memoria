"""Controlador de la interfaz en vivo: corre la simulación tick a tick.

No depende de Tkinter, así que se puede probar sin pantalla. Arma la simulación
con las mismas piezas que `scenarios.ejecutor.ejecutar_escenario` (reloj,
scheduler, dispatcher, memoria y recolector de métricas), pero en vez de correrla
entera de una vez la avanza con `paso()`. Así la interfaz puede pausar, avanzar
de a un tick y redibujar entre tick y tick.

La interfaz se entera de lo que pasa con `log.subscribe(...)`: cada evento del
log transaccional queda en una cola que la ventana vacía con `eventos_nuevos()`.
"""
from typing import Dict, List, Optional

from kernel.interrupts import IntType
from kernel.simulacion import construir
from kernel.transaction_log import Evento, TransactionLog
from metrics import RecolectorMetricas
from processes.dispatcher import Dispatcher
from processes.pcb import Estado
from scenarios import Configuracion, ConfiguracionInvalida, Escenario
from scenarios.config import crear_memoria, crear_scheduler

# Campos de la configuración que se pueden cambiar desde la interfaz.
CAMPOS_ENTEROS = ("quantum", "frames", "tamano_frame", "frames_so", "costo_carga")
NOMBRES_CAMPOS = {"quantum": "Quantum", "frames": "N (frames)", "tamano_frame": "T (tamaño de frame)",
                  "frames_so": "K (frames del SO)", "costo_carga": "Carga de página"}


def configuracion_desde_formulario(base: Configuracion, valores: Dict[str, str]) -> Configuracion:
    """Convierte lo que escribió el usuario (texto) en una `Configuracion` validada.

    `valores` puede traer `algoritmo`, `reemplazo` y los campos de `CAMPOS_ENTEROS`
    como texto. Lanza `ConfiguracionInvalida` con un mensaje claro si algo no sirve.
    """
    cambios = {}
    for campo, valor in valores.items():
        if campo in CAMPOS_ENTEROS:
            texto = str(valor).strip()
            if campo == "quantum" and str(valores.get("algoritmo", base.algoritmo)).upper() != "RR":
                continue                        # FCFS y SJF no usan quantum
            if campo == "quantum" and not texto:
                cambios["quantum"] = None       # vacío: quantum por defecto de RR
                continue
            try:
                cambios[campo] = int(texto)
            except ValueError:
                raise ConfiguracionInvalida(
                    f"{NOMBRES_CAMPOS[campo]} debe ser un número entero (recibido: {texto!r})") from None
        elif campo in ("algoritmo", "reemplazo"):
            cambios[campo] = str(valor).strip().upper()
    return base.con(**cambios)


class SimulacionEnVivo:
    """Una simulación que la interfaz avanza de a un tick."""

    def __init__(self, escenario: Escenario, configuracion: Optional[Configuracion] = None):
        self.escenario = escenario
        self.reiniciar(configuracion or escenario.configuracion)

    # --- ciclo de vida ------------------------------------------------------

    def reiniciar(self, configuracion: Optional[Configuracion] = None,
                  escenario: Optional[Escenario] = None) -> None:
        """Vuelve al tick 0 (con otra configuración o escenario, si se pasan)."""
        if escenario is not None:
            self.escenario = escenario
            configuracion = configuracion or escenario.configuracion
        self.config: Configuracion = configuracion or self.config
        self.log = TransactionLog(echo=False)
        self.procesos = self.escenario.crear_pcbs()
        self.recolector = RecolectorMetricas(self.log, pids=[p.pid for p in self.procesos])
        self._pendientes: List[Evento] = []
        self.ultimo_cambio_contexto: Optional[Evento] = None
        self.log.subscribe(self._al_registrar)
        self.reloj = construir(self.procesos,
                               scheduler=crear_scheduler(self.config, self.log),
                               dispatcher=Dispatcher(self.log),
                               crear_memoria=crear_memoria(self.config),
                               costo_carga=self.config.costo_carga,
                               log=self.log)
        for s in self.escenario.senales:
            self.reloj.programar(s.tick, IntType.SIGNAL, pid=s.pid, senal=s.senal)
        self.razon: Optional[str] = None        # TERMINADO | ESTANCADO | LIMITE

    def _al_registrar(self, e: Evento) -> None:
        self._pendientes.append(e)
        if e.evento == "CAMBIO_CONTEXTO":
            self.ultimo_cambio_contexto = e

    def _razon_fin(self) -> Optional[str]:
        # Mismo orden que `Reloj.ejecutar`, para dar exactamente los mismos resultados.
        if self.reloj.terminado:
            return "TERMINADO"
        if self.reloj.estancado:
            return "ESTANCADO"
        if self.reloj.tick >= self.config.max_ticks:
            return "LIMITE"
        return None

    def paso(self) -> bool:
        """Avanza un tick. Devuelve False (sin hacer nada) si la simulación ya terminó."""
        if self.razon is None:
            self.razon = self._razon_fin()
        if self.razon is not None:
            return False
        self.reloj.avanzar()
        self.razon = self._razon_fin()
        return True

    @property
    def finalizada(self) -> bool:
        if self.razon is None:
            self.razon = self._razon_fin()
        return self.razon is not None

    # --- consultas para las vistas -------------------------------------------

    @property
    def sistema(self):
        return self.reloj.s

    @property
    def tick_actual(self) -> Optional[int]:
        """Último tick procesado (None si todavía no empezó)."""
        return self.reloj.tick - 1 if self.reloj.tick > 0 else None

    def eventos_nuevos(self) -> List[Evento]:
        """Eventos del log que llegaron desde la última llamada."""
        nuevos, self._pendientes = self._pendientes, []
        return nuevos

    def cpu(self) -> dict:
        """Proceso en la CPU durante el último tick, su quantum y su contexto."""
        s = self.sistema
        pcb = s.cpu
        info = {"pid": None, "quantum": s.scheduler.quantum, "quantum_restante": None,
                "pc": None, "rafaga_restante": None, "pagina": None,
                "algoritmo": self.config.algoritmo}
        if pcb is None:
            return info
        ctx = getattr(s.dispatcher, "contexto_activo", None)
        info.update(pid=pcb.pid,
                    quantum_restante=s.quantum_restante,
                    pc=ctx.pc if ctx is not None and ctx.pid == pcb.pid else pcb.pc,
                    rafaga_restante=pcb.rafaga_restante,
                    pagina=s.pagina_de(pcb))
        return info

    def colas(self) -> Dict[str, List[int]]:
        s = self.sistema
        return {"listos": [p.pid for p in s.scheduler.listos()],
                "bloqueados": [p.pid for p in s.procesos_en(Estado.BLOQUEADO)],
                "suspendidos": [p.pid for p in s.procesos_en(Estado.SUSPENDIDO)]}

    def filas_pcb(self) -> List[dict]:
        filas = []
        for p in sorted(self.procesos, key=lambda x: x.pid):
            tabla = "  ".join(f"{pag}→{fr}" for pag, fr in sorted(p.tabla_paginas.items())
                              if fr is not None)
            filas.append({"pid": p.pid, "estado": p.estado.value, "llegada": p.llegada,
                          "rafaga": p.rafaga_cpu, "restante": p.rafaga_restante, "pc": p.pc,
                          "paginas": p.paginas, "tabla": tabla or "—", "espera": p.espera,
                          "primera_ejecucion": p.primera_ejecucion, "fin": p.fin,
                          "causa_fin": self.recolector.causa_fin.get(p.pid)})
        return filas

    def mapa_frames(self) -> List[dict]:
        return self.sistema.memoria.mapa_frames()

    def linea_tiempo(self) -> dict:
        return self.recolector.linea_tiempo()

    def metricas(self) -> dict:
        return self.recolector.resumen(self.procesos, self.sistema.dispatcher.cambios_contexto,
                                       self.reloj.tick, self.razon or "EN CURSO")
