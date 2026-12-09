"""Matriz de combinaciones (sección 11 de docs/arquitectura.md).

Para cada escenario corre todas las combinaciones de
algoritmo x quantum x memoria (N frames) x reemplazo y escribe una tabla con
lo que cambia en tiempos, fallos de página y cambios de contexto.

La rejilla por defecto es: FCFS, SJF, SRTF (SJF expropiativo) y RR con quantum
2 y 4; la N del propio escenario; FIFO y LRU. Un escenario puede traer su propia rejilla en la clave
"matriz" de su JSON.
"""
from typing import Dict, List, Tuple

from metrics import formatear_linea_tiempo
from scenarios.config import Configuracion
from scenarios.ejecutor import Resultado, ejecutar_escenario
from scenarios.modelo import Escenario

ALGORITMOS_POR_DEFECTO = ["FCFS", "SJF", "SRTF", "RR"]
QUANTUMS_POR_DEFECTO = [2, 4]
REEMPLAZOS_POR_DEFECTO = ["FIFO", "LRU"]


def combinaciones(escenario: Escenario) -> List[Configuracion]:
    m = escenario.matriz or {}
    base = escenario.configuracion
    algoritmos = m.get("algoritmos", ALGORITMOS_POR_DEFECTO)
    quantums = m.get("quantums", QUANTUMS_POR_DEFECTO)
    frames = m.get("frames", [base.frames])
    reemplazos = m.get("reemplazos", REEMPLAZOS_POR_DEFECTO)
    variantes: List[Tuple[str, object, bool]] = []
    for alg in algoritmos:
        if alg == "RR":
            variantes += [("RR", q, False) for q in quantums]
        elif alg == "SRTF":                     # SJF expropiativo
            variantes.append(("SJF", None, True))
        else:
            variantes.append((alg, None, False))
    return [base.con(algoritmo=alg, quantum=q, expropiativo=ex, frames=n, reemplazo=rep)
            for n in frames for alg, q, ex in variantes for rep in reemplazos]


def ejecutar_matriz(escenario: Escenario) -> List[Resultado]:
    return [ejecutar_escenario(escenario, configuracion=c) for c in combinaciones(escenario)]


# --- texto fijo: qué cambia con cada parámetro ------------------------------------

EXPLICACION = """\
## 2. Qué cambia con cada parámetro

| Parámetro | Qué cambia | Qué no cambia |
|-----------|------------|---------------|
| **Algoritmo** (FCFS, SJF, SRTF, RR) | El orden en que los procesos toman la CPU: cambian espera, retorno, respuesta, el orden de los estados en la línea de tiempo y los cambios de contexto. SJF elige la menor ráfaga restante (en teoría minimiza la espera promedio); SRTF es SJF expropiativo: si llega uno más corto, desaloja al que está en CPU (más cambios de contexto, mejor respuesta); RR reparte la CPU por turnos y mejora la respuesta. | La cantidad de CPU útil: la suma de las ráfagas es la misma. |
| **Quantum** (solo RR) | Cada cuántos ticks se expulsa al proceso (`TIMER`). Quantum chico: más cambios de contexto y mejor respuesta. Quantum grande: se parece a FCFS. | FCFS, SJF y SRTF no usan quantum, por eso en sus filas la columna aparece como `-`. |
| **Memoria N** (frames) | Con pocos frames de usuario (N - K) hay que reemplazar páginas: aumentan los fallos de página. Cada fallo bloquea al proceso `costo_carga` ticks y pierde un tick de CPU, así que sube el tiempo total y baja el uso de CPU. | Si todas las páginas caben, aumentar N no cambia nada. |
| **Reemplazo** (FIFO, LRU) | Qué página sale cuando no hay frames libres. LRU aprovecha la localidad de las referencias, pero no siempre gana: con referencias cíclicas más largas que los frames disponibles puede fallar más que FIFO. FIFO puede incluso empeorar al agregar frames (anomalía de Belady). | Sin reemplazos (memoria suficiente) FIFO y LRU dan exactamente lo mismo. |
| **Escenario** | Llegadas, ráfagas, E/S (la CPU pasa a otro proceso mientras uno espera), señales (`STOP`, `CONT`, `KILL`), error `DIV_ZERO` y referencias de página. | - |

Cada fallo de página cuesta lo mismo para todos los algoritmos (`costo_carga` = 2 ticks, un tick de CPU perdido), pero el algoritmo decide quién usa la CPU mientras el proceso espera su página.
"""


# --- helpers de formato -----------------------------------------------------------

def _fmt(x, nd=2):
    return "-" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def _alg(c: Configuracion) -> str:
    return "SRTF" if c.expropiativo else c.algoritmo


def _quantum(c: Configuracion) -> str:
    return "-" if c.quantum is None else str(c.quantum)


def _fines(r: Resultado) -> str:
    partes = []
    for p in r.metricas["procesos"]:
        sufijo = {"KILL": " KILL", "DIV_ZERO": " ERR"}.get(p["causa_fin"], "")
        partes.append(f"P{p['pid']}={'?' if p['fin'] is None else p['fin']}{sufijo}")
    return " ".join(partes)


def _etiqueta_variante(c: Configuracion) -> str:
    return c.nombre_algoritmo


def _observaciones(resultados: List[Resultado]) -> List[str]:
    """Frases calculadas a partir de los resultados (siempre coinciden con la tabla)."""
    obs: List[str] = []
    g = lambda r: r.metricas["globales"]
    malos = [r for r in resultados if r.razon != "TERMINADO"]
    for r in malos:
        obs.append(f"**Atención:** `{r.configuracion.etiqueta()}` terminó con `{r.razon}`.")

    frames_ref = max(r.configuracion.frames for r in resultados)
    rep_ref = resultados[0].configuracion.reemplazo
    grupo = [r for r in resultados if r.configuracion.frames == frames_ref
             and r.configuracion.reemplazo == rep_ref]

    # Planificación
    if len(grupo) > 1:
        mejor = min(grupo, key=lambda r: g(r)["espera_promedio"])
        peor = max(grupo, key=lambda r: g(r)["espera_promedio"])
        if g(mejor)["espera_promedio"] != g(peor)["espera_promedio"]:
            obs.append(
                f"**Planificación** (N={frames_ref}, {rep_ref}): la menor espera promedio es de "
                f"{_etiqueta_variante(mejor.configuracion)} ({g(mejor)['espera_promedio']}) y la "
                f"mayor de {_etiqueta_variante(peor.configuracion)} ({g(peor)['espera_promedio']}).")
        else:
            obs.append(f"**Planificación** (N={frames_ref}, {rep_ref}): todos los algoritmos "
                       f"dan la misma espera promedio ({g(mejor)['espera_promedio']}); "
                       "con este escenario el orden de ejecución no cambia los tiempos.")
        cc = {_etiqueta_variante(r.configuracion): g(r)["cambios_contexto"] for r in grupo}
        obs.append("**Cambios de contexto** (N={}, {}): ".format(frames_ref, rep_ref)
                   + ", ".join(f"{k} = {v}" for k, v in cc.items()) + ".")
        tt = {_etiqueta_variante(r.configuracion): g(r)["tiempo_total"] for r in grupo}
        if len(set(tt.values())) > 1:
            obs.append("**Tiempo total**: " + ", ".join(f"{k} = {v}" for k, v in tt.items()) + ".")

    # Memoria
    tamanos = sorted({r.configuracion.frames for r in resultados}, reverse=True)
    if len(tamanos) > 1:
        v0 = resultados[0].configuracion
        base = [r for r in resultados if _etiqueta_variante(r.configuracion) == _etiqueta_variante(v0)
                and r.configuracion.reemplazo == v0.reemplazo]
        base.sort(key=lambda r: -r.configuracion.frames)
        obs.append(f"**Memoria** ({_etiqueta_variante(v0)}, {v0.reemplazo}): "
                   + "; ".join(f"N={r.configuracion.frames} -> {g(r)['fallos_pagina']} fallos, "
                               f"{g(r)['reemplazos']} reemplazos, tiempo total {g(r)['tiempo_total']}"
                               for r in base) + ".")

    # Quantum sin efecto: RR que nunca expulsó a nadie
    sin_timer = {}
    for r in resultados:
        c = r.configuracion
        if c.algoritmo == "RR" and g(r)["interrupciones"].get("TIMER", 0) == 0:
            fcfs = next((x for x in resultados if x.configuracion.algoritmo == "FCFS"
                         and x.configuracion.frames == c.frames
                         and x.configuracion.reemplazo == c.reemplazo), None)
            igual = fcfs is not None and all(
                g(fcfs)[k] == g(r)[k] for k in ("tiempo_total", "espera_promedio",
                                                "cambios_contexto", "fallos_pagina"))
            sin_timer.setdefault((_etiqueta_variante(c), igual), set()).add(c.frames)
    for (var, igual), ns in sin_timer.items():
        lista = ", ".join(f"N={n}" for n in sorted(ns, reverse=True))
        obs.append(f"**Quantum sin efecto**: con {lista}, {var} no atendió ningún `TIMER`: los "
                   "procesos se bloquearon o terminaron antes de agotar el quantum"
                   + (", por eso coincide con FCFS." if igual else "."))

    # Reemplazo
    difs = []
    por_clave: Dict[tuple, Dict[str, Resultado]] = {}
    for r in resultados:
        c = r.configuracion
        por_clave.setdefault((c.frames, _etiqueta_variante(c)), {})[c.reemplazo] = r
    for (n, var), d in por_clave.items():
        if "FIFO" in d and "LRU" in d:
            a, b = g(d["FIFO"]), g(d["LRU"])
            if (a["fallos_pagina"], a["tiempo_total"]) != (b["fallos_pagina"], b["tiempo_total"]):
                difs.append(f"N={n}, {var}: FIFO {a['fallos_pagina']} fallos / t={a['tiempo_total']} "
                            f"vs LRU {b['fallos_pagina']} fallos / t={b['tiempo_total']}")
    if difs:
        obs.append("**Reemplazo** (FIFO vs LRU): " + "; ".join(difs) + ".")
    elif any("FIFO" in d and "LRU" in d for d in por_clave.values()):
        obs.append("**Reemplazo**: FIFO y LRU dan los mismos fallos y tiempos en todas las "
                   "combinaciones (no hay presión de memoria suficiente para que la política importe).")
    return obs


def generar_markdown(escenarios: List[Escenario]) -> str:
    out = [
        "# Matriz de combinaciones",
        "",
        "> **Documento generado automáticamente** con `python src/generar_matriz.py`. "
        "No se edita a mano: cualquier cambio en los escenarios o en los algoritmos se "
        "refleja volviendo a generarlo. Los números salen de correr el simulador real.",
        "",
        "## 1. Qué se combina",
        "",
        "Para cada escenario (carpeta `escenarios/`) se corre **algoritmo x quantum x memoria "
        "(N frames) x reemplazo**. Parámetros fijos: T = 4, K = 2 frames del SO, costo de "
        "carga de página = 2 ticks, 1 CPU. Cada fila es una simulación completa.",
        "",
        "Columnas: *Estados L/B/S* = ticks totales (suma de procesos) en LISTO / BLOQUEADO / "
        "SUSPENDIDO; *Espera* = ticks en LISTO; *Retorno* = fin - llegada; *Respuesta* = primera "
        "ejecución - llegada (promedios); *Uso CPU* = ticks útiles / tiempo total; *Fallos* = "
        "fallos de página; *Reempl.* = páginas desalojadas; *Fin* = tick de fin de cada proceso "
        "(`KILL` = terminado por señal, `ERR` = terminado por `DIV_ZERO`). Debajo de cada tabla "
        "está desplegada la línea de tiempo (estado de cada proceso en cada tick) de cada combinación.",
        "",
        EXPLICACION,
        "## 3. Resultados por escenario",
        "",
    ]
    for esc in escenarios:
        resultados = ejecutar_matriz(esc)
        out += [f"### {esc.nombre}", ""]
        if esc.descripcion:
            out += [esc.descripcion, ""]
        out += ["| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |",
                "|-----|---------|--------|---------|--------------------------|-------|"]
        for p in esc.procesos:
            es = ", ".join(f"({t}, {d})" for t, d in p.eventos_es) or "-"
            otros = []
            if p.referencias:
                otros.append("refs: " + ",".join(map(str, p.referencias)))
            if p.error_en:
                otros.append(f"DIV_ZERO en tick CPU {p.error_en}")
            out.append(f"| P{p.pid} | {p.llegada} | {p.rafaga} | {p.paginas} | {es} | "
                       f"{'; '.join(otros) or '-'} |")
        if esc.senales:
            out += ["", "Señales: " + ", ".join(f"t={s.tick} {s.senal} P{s.pid}"
                                                 for s in esc.senales) + "."]
        out += ["", "| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | "
                "Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in resultados:
            c, m = r.configuracion, r.metricas["globales"]
            out.append(
                f"| {_alg(c)} | {_quantum(c)} | {c.frames} | {c.reemplazo} | {r.razon} | "
                f"{m['tiempo_total']} | {_fmt(m['espera_promedio'])} | {_fmt(m['retorno_promedio'])} | "
                f"{_fmt(m['respuesta_promedio'])} | {m['uso_cpu'] * 100:.1f}% | "
                f"{m['cambios_contexto']} | "
                f"{m['ticks_listo_total']}/{m['ticks_bloqueado_total']}/{m['ticks_suspendido_total']} | "
                f"{m['fallos_pagina']} | {m['reemplazos']} | {_fines(r)} |")
        out += ["", "<details><summary>Línea de tiempo de cada combinación</summary>", ""]
        for r in resultados:
            c = r.configuracion
            out += [f"**{_etiqueta_variante(c)}, N={c.frames}, {c.reemplazo}**", "",
                    "```text", formatear_linea_tiempo(r.linea_tiempo, ancho=60), "```", ""]
        out += ["</details>", ""]
        out += ["**Qué cambió en este escenario**", ""]
        out += [f"- {o}" for o in _observaciones(resultados)]
        out.append("")
    return "\n".join(out)
