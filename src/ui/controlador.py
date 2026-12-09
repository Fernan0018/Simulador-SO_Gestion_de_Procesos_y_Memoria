"""Controlador de la interfaz en vivo: corre la simulación tick a tick.

No depende de Tkinter, así que se puede probar sin pantalla. Arma la simulación
con las mismas piezas que `scenarios.ejecutor.ejecutar_escenario` (reloj,
scheduler, dispatcher, memoria y recolector de métricas), pero en vez de correrla
entera de una vez la avanza con `paso()`. Así la interfaz puede pausar, avanzar
de a un tick y redibujar entre tick y tick.

La interfaz se entera de lo que pasa con `log.subscribe(...)`: cada evento del
log transaccional queda en una cola que la ventana vacía con `eventos_nuevos()`.

Desde la interfaz también se pueden agregar procesos (en vivo, sin reiniciar, si
llegan en el tick actual o después), quitarlos y guardar el escenario en JSON.
"""
from dataclasses import replace
from typing import Dict, Iterable, List, Optional

from kernel.interrupts import IntType
from kernel.simulacion import construir
from kernel.transaction_log import Evento, TransactionLog
from metrics import RecolectorMetricas
from processes.dispatcher import Dispatcher
from processes.pcb import Estado
from scenarios import (Configuracion, ConfiguracionInvalida, Escenario, EscenarioInvalido,
                       ProcesoSpec, escenario_desde_dict)
from scenarios.config import crear_memoria, crear_scheduler

# Campos de la configuración que se pueden cambiar desde la interfaz.
CAMPOS_ENTEROS = ("quantum", "frames", "tamano_frame", "frames_so", "costo_carga")
NOMBRES_CAMPOS = {"quantum": "Quantum", "frames": "N (frames)", "tamano_frame": "T (tamaño de frame)",
                  "frames_so": "K (frames del SO)", "costo_carga": "Carga de página"}


def expropiativo_desde_formulario(valores: Dict[str, str]) -> bool:
    """SJF expropiativo (SRTF): solo cuenta si el algoritmo elegido es SJF."""
    return (str(valores.get("algoritmo", "")).strip().upper() == "SJF"
            and bool(valores.get("expropiativo", False)))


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


MAX_AGREGAR = 500     # procesos que se pueden agregar de una vez
CAMPOS_PROCESO = {"pid": "PID", "cantidad": "Cantidad", "llegada": "Llegada",
                  "separacion": "Separación entre llegadas", "rafaga": "Ráfaga",
                  "paginas": "Páginas", "es_tick": "E/S: tick de CPU", "es_duracion": "E/S: duración"}


def procesos_desde_formulario(valores: Dict[str, str], pids_usados: Iterable[int],
                              llegada_minima: int = 0) -> List[ProcesoSpec]:
    """Convierte el formulario "Agregar procesos" (texto) en procesos validados.

    Crea `cantidad` procesos iguales con PID consecutivos desde `pid`; el i-ésimo
    llega en `llegada + i * separacion`. La E/S es opcional (tick de CPU y duración).
    Lanza `EscenarioInvalido` con un mensaje claro si algo no sirve.
    """
    def entero(campo, minimo, opcional=False):
        texto = str(valores.get(campo, "")).strip()
        if not texto and opcional:
            return None
        try:
            v = int(texto)
        except ValueError:
            raise EscenarioInvalido(
                f"{CAMPOS_PROCESO[campo]} debe ser un número entero (recibido: {texto!r})") from None
        if v < minimo:
            raise EscenarioInvalido(f"{CAMPOS_PROCESO[campo]} debe ser >= {minimo} (recibido: {v})")
        return v

    pid0, cantidad = entero("pid", 1), entero("cantidad", 1)
    llegada, separacion = entero("llegada", 0), entero("separacion", 0, opcional=True) or 0
    rafaga, paginas = entero("rafaga", 1), entero("paginas", 1)
    es_tick, es_dur = entero("es_tick", 1, opcional=True), entero("es_duracion", 1, opcional=True)
    if cantidad > MAX_AGREGAR:
        raise EscenarioInvalido(f"Cantidad: como máximo {MAX_AGREGAR} procesos de una vez")
    if llegada < llegada_minima:
        raise EscenarioInvalido(
            f"Llegada: la simulación ya va por el tick {llegada_minima}, así que el proceso debe "
            f"llegar en el tick {llegada_minima} o después (para agregarlo antes, reinicia)")
    if (es_tick is None) != (es_dur is None):
        raise EscenarioInvalido("E/S: indica el tick de CPU y la duración, o deja ambos vacíos")
    if es_tick is not None and es_tick >= rafaga:
        raise EscenarioInvalido(f"E/S: el tick de CPU debe ser menor que la ráfaga ({rafaga})")
    pids = list(range(pid0, pid0 + cantidad))
    repetidos = sorted(set(pids) & set(pids_usados))
    if repetidos:
        raise EscenarioInvalido(f"PID: ya existe P{repetidos[0]} en el escenario")
    datos = []
    for i, pid in enumerate(pids):
        d = {"pid": pid, "llegada": llegada + i * separacion, "rafaga": rafaga, "paginas": paginas}
        if es_tick is not None:
            d["eventos_es"] = [[es_tick, es_dur]]
        datos.append(d)
    return list(escenario_desde_dict({"procesos": datos}, origen="nuevo proceso").procesos)


def escenario_a_dict(e: Escenario) -> dict:
    """El escenario en el formato JSON de `docs/escenarios.md` (para guardarlo)."""
    d = {"nombre": e.nombre}
    if e.descripcion:
        d["descripcion"] = e.descripcion
    d["configuracion"] = e.configuracion.como_dict()
    procesos = []
    for p in e.procesos:
        x = {"pid": p.pid, "llegada": p.llegada, "rafaga": p.rafaga, "prioridad": p.prioridad,
             "paginas": p.paginas}
        if p.eventos_es:
            x["eventos_es"] = [{"tick_cpu": t, "duracion": dur} for t, dur in p.eventos_es]
        if p.referencias:
            x["referencias"] = list(p.referencias)
        if p.error_en is not None:
            x["error"] = {"tick_cpu": p.error_en}
        procesos.append(x)
    d["procesos"] = procesos
    if e.senales:
        d["senales"] = [{"tick": s.tick, "pid": s.pid, "senal": s.senal} for s in e.senales]
    if e.matriz:
        d["matriz"] = e.matriz
    return d


class SimulacionEnVivo:
    """Una simulación que la interfaz avanza de a un tick."""

    def __init__(self, escenario: Escenario, configuracion: Optional[Configuracion] = None,
                 expropiativo: bool = False):
        self.escenario = escenario
        self.expropiativo = False
        self.reiniciar(configuracion or escenario.configuracion, expropiativo=expropiativo)

    # --- ciclo de vida ------------------------------------------------------

    def reiniciar(self, configuracion: Optional[Configuracion] = None,
                  escenario: Optional[Escenario] = None,
                  expropiativo: Optional[bool] = None) -> None:
        """Vuelve al tick 0 (con otra configuración o escenario, si se pasan).

        `expropiativo` activa SJF expropiativo (SRTF); solo tiene efecto con SJF. Si no
        se pasa, se mantiene el modo actual (al cambiar de escenario vuelve a False,
        porque el formato JSON de los escenarios todavía no lo guarda).
        """
        if escenario is not None:
            self.escenario = escenario
            configuracion = configuracion or escenario.configuracion
            if expropiativo is None:
                expropiativo = False
        self.config: Configuracion = configuracion or self.config
        if expropiativo is not None:
            self.expropiativo = bool(expropiativo)
        self.expropiativo = self.expropiativo and self.config.algoritmo == "SJF"
        self.expropiaciones = 0
        self.ultima_expropiacion: Optional[Evento] = None
        self._expropiados_por_tick: Dict[int, List[int]] = {}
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
                               log=self.log,
                               expropiativo=self.expropiativo)
        for s in self.escenario.senales:
            self.reloj.programar(s.tick, IntType.SIGNAL, pid=s.pid, senal=s.senal)
        self.razon: Optional[str] = None        # TERMINADO | ESTANCADO | LIMITE

    # --- procesos del escenario -------------------------------------------------

    @property
    def empezada(self) -> bool:
        return self.reloj.tick > 0

    def siguiente_pid(self) -> int:
        return max((p.pid for p in self.escenario.procesos), default=0) + 1

    def agregar_procesos(self, specs: List[ProcesoSpec]) -> bool:
        """Agrega procesos al escenario.

        Si la simulación no empezó, simplemente se reinicia con ellos. Si ya empezó,
        entran en vivo (sin reiniciar): deben llegar en el tick actual o después, y el
        reloj levanta su PROCESS_ARRIVAL cuando corresponda. Devuelve True si entraron
        en vivo. El escenario queda con los procesos nuevos, así que Reiniciar los conserva.
        """
        usados = {p.pid for p in self.escenario.procesos}
        for s in specs:
            if s.pid in usados:
                raise EscenarioInvalido(f"PID: ya existe P{s.pid} en el escenario")
            if self.empezada and s.llegada < self.reloj.tick:
                raise EscenarioInvalido(f"Llegada: P{s.pid} debe llegar en el tick {self.reloj.tick} o después")
            usados.add(s.pid)
        self.escenario = replace(self.escenario, procesos=self.escenario.procesos + tuple(specs))
        if not self.empezada:
            self.reiniciar()
            return False
        for s in specs:
            pcb = s.crear_pcb()
            self.procesos.append(pcb)
            self.sistema.procesos[pcb.pid] = pcb    # el mismo diccionario que usa la memoria
        self.razon = None                           # puede volver a haber trabajo
        return True

    def quitar_proceso(self, pid: int) -> None:
        """Quita un proceso (y sus señales) del escenario y reinicia la simulación."""
        restantes = tuple(p for p in self.escenario.procesos if p.pid != pid)
        if len(restantes) == len(self.escenario.procesos):
            raise EscenarioInvalido(f"No existe P{pid} en el escenario")
        if not restantes:
            raise EscenarioInvalido("El escenario debe tener al menos un proceso")
        self.escenario = replace(self.escenario, procesos=restantes,
                                 senales=tuple(s for s in self.escenario.senales if s.pid != pid))
        self.reiniciar()

    def escenario_actual(self) -> Escenario:
        """El escenario con sus procesos actuales y la configuración que está corriendo."""
        return replace(self.escenario, configuracion=self.config)

    def _al_registrar(self, e: Evento) -> None:
        self._pendientes.append(e)
        if e.evento == "CAMBIO_CONTEXTO":
            self.ultimo_cambio_contexto = e
        elif e.evento == "SCHED_EXPROPIACION" and self.expropiativo:   # RR también lo usa (timer)
            self.expropiaciones += 1
            self.ultima_expropiacion = e
            self._expropiados_por_tick.setdefault(e.tick, []).append(e.pid)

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
                "algoritmo": self.nombre_algoritmo()}
        if pcb is None:
            return info
        ctx = getattr(s.dispatcher, "contexto_activo", None)
        info.update(pid=pcb.pid,
                    quantum_restante=s.quantum_restante,
                    pc=ctx.pc if ctx is not None and ctx.pid == pcb.pid else pcb.pc,
                    rafaga_restante=pcb.rafaga_restante,
                    pagina=s.pagina_de(pcb))
        return info

    def nombre_algoritmo(self) -> str:
        return "SJF · SRTF" if self.expropiativo else self.config.algoritmo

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
                          "prioridad": None if p.estado == Estado.NUEVO else p.prioridad,
                          "primera_ejecucion": p.primera_ejecucion, "fin": p.fin,
                          "causa_fin": self.recolector.causa_fin.get(p.pid)})
        return filas

    def mapa_frames(self) -> List[dict]:
        return self.sistema.memoria.mapa_frames()

    def linea_tiempo(self) -> dict:
        """La del recolector; con SRTF agrega `expropiaciones`: tick -> PID desalojados."""
        lt = self.recolector.linea_tiempo()
        if self._expropiados_por_tick:
            lt["expropiaciones"] = {k: list(v) for k, v in self._expropiados_por_tick.items()}
        return lt

    def metricas(self) -> dict:
        return self.recolector.resumen(self.procesos, self.sistema.dispatcher.cambios_contexto,
                                       self.reloj.tick, self.razon or "EN CURSO")
