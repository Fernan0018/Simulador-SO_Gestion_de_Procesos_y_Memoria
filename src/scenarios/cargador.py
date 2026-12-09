"""Lectura y validación de escenarios en JSON.

Formato (ver docs/escenarios.md):

{
  "nombre": "...", "descripcion": "...",
  "configuracion": {"algoritmo": "RR", "quantum": 3,
                    "memoria": {"frames": 16, "tamano_frame": 4, "frames_so": 2,
                                "reemplazo": "FIFO", "costo_carga": 2},
                    "cpus": 1, "max_ticks": 10000},
  "procesos": [{"pid": 1, "llegada": 0, "rafaga": 6, "prioridad": 0, "paginas": 2,
                "eventos_es": [{"tick_cpu": 3, "duracion": 2}],
                "referencias": [0, 1, 0, 1, 0, 1],
                "error": {"tick_cpu": 4}}],
  "senales": [{"tick": 8, "pid": 2, "senal": "STOP"}],
  "matriz": {"algoritmos": ["FCFS", "RR"], "quantums": [2, 4], "frames": [16, 8],
             "reemplazos": ["FIFO", "LRU"]}
}

Las claves desconocidas son un error (así un typo no se ignora en silencio).
Las claves que empiezan con "_" se ignoran y sirven de comentario.
"""
import json
from pathlib import Path
from typing import Dict, List, Union

from scenarios.config import (ALGORITMOS, REEMPLAZOS, Configuracion,
                              ConfiguracionInvalida)
from scenarios.modelo import Escenario, ProcesoSpec, SenalSpec

SENALES = ("KILL", "STOP", "CONT")


class EscenarioInvalido(ValueError):
    """El JSON del escenario no cumple el formato o tiene valores imposibles."""


def _estricto(d, permitidas, ruta: str) -> dict:
    if not isinstance(d, dict):
        raise EscenarioInvalido(f"{ruta}: debe ser un objeto JSON")
    extra = sorted(k for k in d if k not in permitidas and not str(k).startswith("_"))
    if extra:
        raise EscenarioInvalido(
            f"{ruta}: claves desconocidas {extra}. Permitidas: {sorted(permitidas)}")
    return d


def _entero(valor, ruta: str, minimo=None, maximo=None) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise EscenarioInvalido(f"{ruta}: debe ser un entero (recibido: {valor!r})")
    if minimo is not None and valor < minimo:
        raise EscenarioInvalido(f"{ruta}: debe ser >= {minimo} (recibido: {valor})")
    if maximo is not None and valor > maximo:
        raise EscenarioInvalido(f"{ruta}: debe ser <= {maximo} (recibido: {valor})")
    return valor


def _lista(valor, ruta: str) -> list:
    if not isinstance(valor, list):
        raise EscenarioInvalido(f"{ruta}: debe ser una lista")
    return valor


def _requerida(d: dict, clave: str, ruta: str):
    if clave not in d:
        raise EscenarioInvalido(f"{ruta}: falta la clave obligatoria '{clave}'")
    return d[clave]


# --- configuración -------------------------------------------------------------

def _configuracion(d, ruta: str) -> Configuracion:
    d = _estricto(d, {"algoritmo", "quantum", "expropiativo", "memoria", "cpus", "max_ticks"}, ruta)
    mem = _estricto(d.get("memoria", {}), {"frames", "tamano_frame", "frames_so",
                                           "reemplazo", "costo_carga"}, f"{ruta}.memoria")
    campos = {k: d[k] for k in ("algoritmo", "quantum", "expropiativo", "cpus", "max_ticks") if k in d}
    campos.update(mem)
    try:
        return Configuracion(**campos)
    except ConfiguracionInvalida as e:
        raise EscenarioInvalido(f"{ruta}: {e}") from None


# --- procesos ------------------------------------------------------------------

def _evento_es(e, ruta: str, rafaga: int):
    if isinstance(e, list):
        if len(e) != 2:
            raise EscenarioInvalido(f"{ruta}: debe ser [tick_cpu, duracion]")
        tick, dur = e
    else:
        e = _estricto(e, {"tick_cpu", "duracion"}, ruta)
        tick, dur = _requerida(e, "tick_cpu", ruta), _requerida(e, "duracion", ruta)
    tick = _entero(tick, f"{ruta}.tick_cpu", 1, rafaga - 1)
    dur = _entero(dur, f"{ruta}.duracion", 1)
    return tick, dur


def _proceso(d, ruta: str) -> ProcesoSpec:
    d = _estricto(d, {"pid", "llegada", "rafaga", "prioridad", "paginas",
                      "eventos_es", "referencias", "error"}, ruta)
    pid = _entero(_requerida(d, "pid", ruta), f"{ruta}.pid", 1)
    llegada = _entero(_requerida(d, "llegada", ruta), f"{ruta}.llegada", 0)
    rafaga = _entero(_requerida(d, "rafaga", ruta), f"{ruta}.rafaga", 1)
    prioridad = _entero(d.get("prioridad", 0), f"{ruta}.prioridad")
    paginas = _entero(d.get("paginas", 1), f"{ruta}.paginas", 1)

    eventos, vistos = [], set()
    for i, e in enumerate(_lista(d.get("eventos_es", []), f"{ruta}.eventos_es")):
        tick, dur = _evento_es(e, f"{ruta}.eventos_es[{i}]", rafaga)
        if tick in vistos:
            raise EscenarioInvalido(
                f"{ruta}.eventos_es[{i}]: ya hay una E/S en el tick de CPU {tick}")
        vistos.add(tick)
        eventos.append((tick, dur))

    refs = [_entero(r, f"{ruta}.referencias[{i}]", 0, paginas - 1)
            for i, r in enumerate(_lista(d.get("referencias", []), f"{ruta}.referencias"))]

    error_en = None
    if "error" in d:
        err = _estricto(d["error"], {"tick_cpu", "tipo"}, f"{ruta}.error")
        if str(err.get("tipo", "DIV_ZERO")).upper() != "DIV_ZERO":
            raise EscenarioInvalido(f"{ruta}.error.tipo: solo se admite DIV_ZERO")
        error_en = _entero(_requerida(err, "tick_cpu", f"{ruta}.error"),
                           f"{ruta}.error.tick_cpu", 1, rafaga)
    return ProcesoSpec(pid, llegada, rafaga, prioridad, paginas,
                       tuple(eventos), tuple(refs), error_en)


def _senal(d, ruta: str, pids) -> SenalSpec:
    d = _estricto(d, {"tick", "pid", "senal"}, ruta)
    tick = _entero(_requerida(d, "tick", ruta), f"{ruta}.tick", 0)
    pid = _entero(_requerida(d, "pid", ruta), f"{ruta}.pid", 1)
    if pid not in pids:
        raise EscenarioInvalido(f"{ruta}.pid: el proceso P{pid} no existe en el escenario")
    senal = str(_requerida(d, "senal", ruta)).strip().upper()
    if senal not in SENALES:
        raise EscenarioInvalido(f"{ruta}.senal: debe ser una de {SENALES} (recibido: {senal!r})")
    return SenalSpec(tick, pid, senal)


def _matriz(d, ruta: str) -> Dict[str, list]:
    d = _estricto(d, {"algoritmos", "quantums", "frames", "reemplazos"}, ruta)
    out: Dict[str, list] = {}
    for clave in d:
        if str(clave).startswith("_"):
            continue
        valores = _lista(d[clave], f"{ruta}.{clave}")
        if not valores:
            raise EscenarioInvalido(f"{ruta}.{clave}: no puede estar vacía")
        if clave == "algoritmos":
            valores = [str(v).upper() for v in valores]
            malos = [v for v in valores if v not in ALGORITMOS + ("SRTF",)]
        elif clave == "reemplazos":
            valores = [str(v).upper() for v in valores]
            malos = [v for v in valores if v not in REEMPLAZOS]
        else:
            malos = [v for v in valores if isinstance(v, bool) or not isinstance(v, int) or v < 1]
        if malos:
            raise EscenarioInvalido(f"{ruta}.{clave}: valores inválidos {malos}")
        out[clave] = valores
    return out


# --- API pública ---------------------------------------------------------------

def escenario_desde_dict(datos: dict, origen: str = "escenario") -> Escenario:
    d = _estricto(datos, {"nombre", "descripcion", "configuracion", "procesos",
                          "senales", "matriz"}, origen)
    procesos_raw = _lista(_requerida(d, "procesos", origen), f"{origen}.procesos")
    if not procesos_raw:
        raise EscenarioInvalido(f"{origen}.procesos: debe haber al menos un proceso")
    procesos: List[ProcesoSpec] = []
    for i, p in enumerate(procesos_raw):
        spec = _proceso(p, f"{origen}.procesos[{i}]")
        if spec.pid in {q.pid for q in procesos}:
            raise EscenarioInvalido(f"{origen}.procesos[{i}].pid: P{spec.pid} está repetido")
        procesos.append(spec)
    pids = {p.pid for p in procesos}
    senales = tuple(_senal(s, f"{origen}.senales[{i}]", pids)
                    for i, s in enumerate(_lista(d.get("senales", []), f"{origen}.senales")))
    config = _configuracion(d.get("configuracion", {}), f"{origen}.configuracion")
    matriz = _matriz(d["matriz"], f"{origen}.matriz") if "matriz" in d else None
    return Escenario(nombre=str(d.get("nombre", "sin nombre")), procesos=tuple(procesos),
                     senales=senales, configuracion=config,
                     descripcion=str(d.get("descripcion", "")), matriz=matriz)


def cargar_escenario(ruta: Union[str, Path]) -> Escenario:
    ruta = Path(ruta)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise EscenarioInvalido(f"{ruta}: no existe el archivo") from None
    except json.JSONDecodeError as e:
        raise EscenarioInvalido(f"{ruta}: JSON mal formado (línea {e.lineno}, "
                                f"columna {e.colno}): {e.msg}") from None
    escenario = escenario_desde_dict(datos, origen=ruta.name)
    if escenario.nombre == "sin nombre":
        escenario = Escenario(**{**escenario.__dict__, "nombre": ruta.stem})
    return escenario


def listar_escenarios(carpeta: Union[str, Path]) -> List[Path]:
    return sorted(Path(carpeta).glob("*.json"))
