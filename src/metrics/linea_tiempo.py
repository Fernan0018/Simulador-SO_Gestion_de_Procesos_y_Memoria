"""Línea de tiempo: estado de cada proceso en cada tick, e interrupciones.

La construye `RecolectorMetricas` (en vivo, desde el log). `construir_linea_tiempo`
la reconstruye de un log ya terminado, por si se quiere revisar un log guardado.
"""
from typing import Iterable

from metrics.recolector import RecolectorMetricas

SIMBOLOS = {"NUEVO": "-", "LISTO": "L", "EJECUCION": "E", "BLOQUEADO": "B",
            "SUSPENDIDO": "S", "TERMINADO": "."}


def construir_linea_tiempo(entries: Iterable, procesos: Iterable) -> dict:
    r = RecolectorMetricas(pids=[p.pid for p in procesos])
    for e in entries:
        r.observar(e)
    return r.linea_tiempo()


def formatear_linea_tiempo(lt: dict, ancho: int = 40) -> str:
    """Texto: una fila por proceso, un símbolo por tick, en bloques de `ancho` ticks."""
    ticks = lt["ticks"]
    if not ticks:
        return "(sin ticks)"
    out = ["Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado"]
    for ini in range(0, len(ticks), ancho):
        fin = min(ini + ancho, len(ticks))
        regla = "".join(str(t % 10) for t in ticks[ini:fin])
        out.append("")
        out.append(f"tick {ticks[ini]:>4} {regla}")
        for pid in lt["pids"]:
            fila = "".join(SIMBOLOS[s] for s in lt["estados"][pid][ini:fin])
            out.append(f"  P{pid:<8} {fila}")
        cpu = "".join(("%d" % (c % 10)) if c is not None else "_"
                      for c in lt["cpu"][ini:fin])
        out.append(f"  {'CPU':<9} {cpu}")
    out.append("")
    out.append("Interrupciones atendidas:")
    if not lt["interrupciones"]:
        out.append("  (ninguna)")
    for t in sorted(lt["interrupciones"]):
        partes = []
        for i in lt["interrupciones"][t]:
            txt = i["tipo"] + (f"({i['senal']})" if "senal" in i else "")
            if i["pid"] is not None:
                txt += f" P{i['pid']}"
            partes.append(txt)
        out.append(f"  t={t:>3}: " + ", ".join(partes))
    return "\n".join(out)
