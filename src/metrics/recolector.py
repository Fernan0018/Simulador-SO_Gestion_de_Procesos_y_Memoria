"""Métricas y línea de tiempo en vivo (secciones 8 y 9 de docs/arquitectura.md).

El recolector se suscribe al log transaccional (`log.subscribe`) y va armando,
evento por evento, las métricas y la línea de tiempo. Así la interfaz puede
leer el estado de la simulación mientras corre, y no solo al terminar.

Definiciones (t = tick del reloj):

  retorno    = fin - llegada
  espera     = ticks acumulados en LISTO (`pcb.espera`); coincide con los ticks LISTO de la línea de tiempo
  respuesta  = primera_ejecucion - llegada
  tiempo_total = último `fin` (o el tick final si algo no terminó)
  uso_cpu    = ticks de CPU útiles / tiempo_total. Un tick con fallo de página
               ocupa la CPU pero no avanza al proceso: es un tick perdido.
  rendimiento = procesos completados (PROCESS_END) / tiempo_total
"""
from collections import Counter
from typing import Dict, Iterable, List, Optional


def _promedio(valores: List[float]) -> Optional[float]:
    return round(sum(valores) / len(valores), 2) if valores else None


class RecolectorMetricas:
    def __init__(self, log=None, pids: Optional[Iterable[int]] = None):
        self.fallos_por_pid: Counter = Counter()
        self.reemplazos = 0
        self.interrupciones: Counter = Counter()    # atendidas, por tipo
        self.ticks_con_cpu = 0                      # ticks con algún proceso en CPU
        self.ticks_vistos = 0
        self.causa_fin: Dict[int, str] = {}         # pid -> PROCESS_END / KILL / DIV_ZERO
        # Línea de tiempo (se va llenando con cada foto TICK)
        self._ticks: List[int] = []
        self._cpu: List[Optional[int]] = []
        self._estados: Dict[int, List[str]] = {}    # pid -> nombre de estado por tick
        self._terminados: set = set()
        self._int_por_tick: Dict[int, List[dict]] = {}
        for pid in pids or []:
            self._estados[pid] = []
        if log is not None:
            log.subscribe(self.observar)

    @classmethod
    def desde_log(cls, log, pids: Optional[Iterable[int]] = None) -> "RecolectorMetricas":
        """Reconstruye métricas y línea de tiempo a partir de un log ya terminado."""
        r = cls(pids=pids)
        for e in log.entries:
            r.observar(e)
        return r

    def observar(self, e) -> None:
        ev = e.evento
        if ev == "INT_ENCOLADA" and e.datos.get("tipo") == "PAGE_FAULT":
            self.fallos_por_pid[e.pid] += 1
        elif ev == "INT_ATENDIDA":
            tipo = e.datos.get("tipo")
            self.interrupciones[tipo] += 1
            item = {"tipo": tipo, "pid": e.pid}
            if "senal" in e.datos:
                item["senal"] = e.datos["senal"]
            self._int_por_tick.setdefault(e.tick, []).append(item)
        elif ev == "REEMPLAZO_PAGINA":
            self.reemplazos += 1
        elif ev == "CAMBIO_ESTADO":
            self._estados.setdefault(e.pid, [])
            if e.despues == "TERMINADO":
                self._terminados.add(e.pid)
                self.causa_fin[e.pid] = e.datos.get("causa", "")
        elif ev == "TICK":
            self.ticks_vistos += 1
            if e.pid is not None:
                self.ticks_con_cpu += 1
            self._foto(e)

    def _foto(self, e) -> None:
        """Agrega el estado de cada proceso en este tick (la foto que deja el reloj)."""
        listos = set(e.datos.get("listos", []))
        bloq = set(e.datos.get("bloqueados", []))
        susp = set(e.datos.get("suspendidos", []))
        cpu = e.pid
        for pid in listos | bloq | susp | ({cpu} if cpu is not None else set()):
            self._estados.setdefault(pid, [])
        indice = len(self._ticks)
        self._ticks.append(e.tick)
        self._cpu.append(cpu)
        for pid, lista in self._estados.items():
            while len(lista) < indice:              # procesos que aún no aparecían
                lista.append("NUEVO")
            if pid == cpu:
                est = "EJECUCION"
            elif pid in listos:
                est = "LISTO"
            elif pid in bloq:
                est = "BLOQUEADO"
            elif pid in susp:
                est = "SUSPENDIDO"
            elif pid in self._terminados:
                est = "TERMINADO"
            else:
                est = "NUEVO"
            lista.append(est)

    def linea_tiempo(self) -> dict:
        """Estado de cada proceso en cada tick hasta el momento (se puede llamar en vivo)."""
        n = len(self._ticks)
        estados = {pid: lista + ["NUEVO"] * (n - len(lista))
                   for pid, lista in sorted(self._estados.items())}
        return {
            "ticks": list(self._ticks),
            "pids": sorted(self._estados),
            "cpu": list(self._cpu),
            "estados": estados,
            "interrupciones": {t: list(v) for t, v in sorted(self._int_por_tick.items())},
        }

    # ------------------------------------------------------------------

    def resumen(self, procesos: Iterable, cambios_contexto: int = 0,
                tick_final: int = 0, razon: str = "") -> dict:
        """Devuelve {'globales': {...}, 'procesos': [{...}, ...]}."""
        estados = self.linea_tiempo()["estados"]
        filas = []
        for p in sorted(procesos, key=lambda x: x.pid):
            cuenta = Counter(estados.get(p.pid, []))
            retorno = p.fin - p.llegada if p.fin is not None else None
            respuesta = (p.primera_ejecucion - p.llegada
                         if p.primera_ejecucion is not None else None)
            filas.append({
                "pid": p.pid,
                "llegada": p.llegada,
                "rafaga": p.rafaga_cpu,
                "cpu_usada": p.rafaga_cpu - p.rafaga_restante,
                "primera_ejecucion": p.primera_ejecucion,
                "fin": p.fin,
                "espera": p.espera,
                "retorno": retorno,
                "respuesta": respuesta,
                "fallos_pagina": self.fallos_por_pid.get(p.pid, 0),
                "ticks_listo": cuenta["LISTO"],
                "ticks_bloqueado": cuenta["BLOQUEADO"],
                "ticks_suspendido": cuenta["SUSPENDIDO"],
                "estado": p.estado.value,
                "causa_fin": self.causa_fin.get(p.pid),
            })

        fines = [f["fin"] for f in filas if f["fin"] is not None]
        tiempo_total = max(fines) if fines and len(fines) == len(filas) else tick_final
        cpu_util = sum(f["cpu_usada"] for f in filas)
        completados = sum(1 for f in filas if f["causa_fin"] == "PROCESS_END")

        globales = {
            "razon": razon,
            "procesos": len(filas),
            "completados": completados,
            "terminados_por_kill": sum(1 for f in filas if f["causa_fin"] == "KILL"),
            "terminados_por_error": sum(1 for f in filas if f["causa_fin"] == "DIV_ZERO"),
            "sin_terminar": sum(1 for f in filas if f["fin"] is None),
            "tiempo_total": tiempo_total,
            "espera_promedio": _promedio([f["espera"] for f in filas]),
            "retorno_promedio": _promedio([f["retorno"] for f in filas
                                           if f["retorno"] is not None]),
            "respuesta_promedio": _promedio([f["respuesta"] for f in filas
                                             if f["respuesta"] is not None]),
            "cpu_util": cpu_util,
            "uso_cpu": round(cpu_util / tiempo_total, 4) if tiempo_total else 0.0,
            "ticks_cpu_ocupada": self.ticks_con_cpu,
            "ticks_perdidos": max(0, self.ticks_con_cpu - cpu_util),
            "ticks_ociosos": max(0, tiempo_total - self.ticks_con_cpu),
            "ticks_listo_total": sum(f["ticks_listo"] for f in filas),
            "ticks_bloqueado_total": sum(f["ticks_bloqueado"] for f in filas),
            "ticks_suspendido_total": sum(f["ticks_suspendido"] for f in filas),
            "rendimiento": round(completados / tiempo_total, 4) if tiempo_total else 0.0,
            "cambios_contexto": cambios_contexto,
            "fallos_pagina": sum(self.fallos_por_pid.values()),
            "reemplazos": self.reemplazos,
            "interrupciones": dict(sorted(self.interrupciones.items())),
        }
        return {"globales": globales, "procesos": filas}
