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

CAMPOS_ENTEROS = ("quantum", "frames", "tamano_frame", "frames_so", "costo_carga")
NOMBRES_CAMPOS = {"quantum": "Quantum", "frames": "N (frames)", "tamano_frame": "T (tamaño de frame)",
                  "frames_so": "K (frames del SO)", "costo_carga": "Carga de página"}


def configuracion_desde_formulario(base: Configuracion, valores: Dict[str, str]) -> Configuracion:
    cambios = {}
    for campo, valor in valores.items():
        if campo in CAMPOS_ENTEROS:
            texto = str(valor).strip()
            if campo == "quantum" and str(valores.get("algoritmo", base.algoritmo)).upper() != "RR":
                continue
            if campo == "quantum" and not texto:
                cambios["quantum"] = None
                continue
            try:
                cambios[campo] = int(texto)
            except ValueError:
                raise ConfiguracionInvalida(
                    f"{NOMBRES_CAMPOS[campo]} debe ser un número entero (recibido: {texto!r})") from None
        elif campo in ("algoritmo", "reemplazo"):
            cambios[campo] = str(valor).strip().upper()
        elif campo == "expropiativo":
            cambios[campo] = bool(valor)
    return base.con(**cambios)


MAX_AGREGAR = 500
CAMPOS_PROCESO = {"pid": "PID", "cantidad": "Cantidad", "llegada": "Llegada",
                  "separacion": "Separación entre llegadas", "rafaga": "Ráfaga",
                  "paginas": "Páginas", "es_tick": "E/S: tick de CPU", "es_duracion": "E/S: duración"}


def procesos_desde_formulario(valores: Dict[str, str], pids_usados: Iterable[int],
                              llegada_minima: int = 0) -> List[ProcesoSpec]:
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
    def __init__(self, escenario: Escenario, configuracion: Optional[Configuracion] = None):
        self.escenario = escenario
        self.reiniciar(configuracion or escenario.configuracion)


    def reiniciar(self, configuracion: Optional[Configuracion] = None,
                  escenario: Optional[Escenario] = None) -> None:
        if escenario is not None:
            self.escenario = escenario
            configuracion = configuracion or escenario.configuracion
        self.config: Configuracion = configuracion or self.config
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
                               log=self.log)
        for s in self.escenario.senales:
            self.reloj.programar(s.tick, IntType.SIGNAL, pid=s.pid, senal=s.senal)
        self.razon: Optional[str] = None


    @property
    def empezada(self) -> bool:
        return self.reloj.tick > 0

    def siguiente_pid(self) -> int:
        return max((p.pid for p in self.escenario.procesos), default=0) + 1

    def agregar_procesos(self, specs: List[ProcesoSpec]) -> bool:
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
            self.sistema.procesos[pcb.pid] = pcb
        self.razon = None
        return True

    def quitar_proceso(self, pid: int) -> None:
        restantes = tuple(p for p in self.escenario.procesos if p.pid != pid)
        if len(restantes) == len(self.escenario.procesos):
            raise EscenarioInvalido(f"No existe P{pid} en el escenario")
        if not restantes:
            raise EscenarioInvalido("El escenario debe tener al menos un proceso")
        self.escenario = replace(self.escenario, procesos=restantes,
                                 senales=tuple(s for s in self.escenario.senales if s.pid != pid))
        self.reiniciar()

    def escenario_actual(self) -> Escenario:
        return replace(self.escenario, configuracion=self.config)

    def _al_registrar(self, e: Evento) -> None:
        self._pendientes.append(e)
        if e.evento == "CAMBIO_CONTEXTO":
            self.ultimo_cambio_contexto = e
        elif e.evento == "SCHED_EXPROPIACION" and self.expropiativo:
            self.expropiaciones += 1
            self.ultima_expropiacion = e
            self._expropiados_por_tick.setdefault(e.tick, []).append(e.pid)

    def _razon_fin(self) -> Optional[str]:
        if self.reloj.terminado:
            return "TERMINADO"
        if self.reloj.estancado:
            return "ESTANCADO"
        if self.reloj.tick >= self.config.max_ticks:
            return "LIMITE"
        return None

    def paso(self) -> bool:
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


    @property
    def sistema(self):
        return self.reloj.s

    @property
    def tick_actual(self) -> Optional[int]:
        return self.reloj.tick - 1 if self.reloj.tick > 0 else None

    def eventos_nuevos(self) -> List[Evento]:
        nuevos, self._pendientes = self._pendientes, []
        return nuevos

    def cpu(self) -> dict:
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

    @property
    def expropiativo(self) -> bool:
        return self.config.expropiativo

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
        lt = self.recolector.linea_tiempo()
        if self._expropiados_por_tick:
            lt["expropiaciones"] = {k: list(v) for k, v in self._expropiados_por_tick.items()}
        return lt

    def metricas(self) -> dict:
        return self.recolector.resumen(self.procesos, self.sistema.dispatcher.cambios_contexto,
                                       self.reloj.tick, self.razon or "EN CURSO")

