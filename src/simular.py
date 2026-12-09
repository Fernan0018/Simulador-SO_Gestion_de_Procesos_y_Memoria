"""Corre un escenario JSON y muestra línea de tiempo, métricas y (opcional) el log.

Uso:
  python src/simular.py escenarios/basico.json
  python src/simular.py escenarios/es_y_senales.json --algoritmo RR --quantum 2 --log
  python src/simular.py escenarios/memoria_justa.json --frames 8 --reemplazo LRU
  python src/simular.py escenarios/basico.json --exportar resultado.json

Los parámetros de la línea de comandos pisan los del archivo.
"""
import argparse
import json
import sys

from metrics import formatear_globales, formatear_linea_tiempo, formatear_tabla_procesos
from scenarios import (ConfiguracionInvalida, EscenarioInvalido, cargar_escenario,
                       ejecutar_escenario)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Simulador de SO: corre un escenario JSON.")
    p.add_argument("escenario", help="ruta del archivo .json (carpeta escenarios/)")
    p.add_argument("--algoritmo", choices=["FCFS", "SJF", "SRTF", "RR", "fcfs", "sjf", "srtf", "rr"],
                   help="SRTF = SJF expropiativo")
    p.add_argument("--quantum", type=int, help="solo Round Robin")
    p.add_argument("--expropiativo", action=argparse.BooleanOptionalAction, default=None,
                   help="solo SJF: modo expropiativo (SRTF) o, con --no-expropiativo, SJF normal")
    p.add_argument("--frames", type=int, help="N: frames físicos totales")
    p.add_argument("--tamano-frame", type=int, dest="tamano_frame", help="T")
    p.add_argument("--frames-so", type=int, dest="frames_so", help="K: frames del SO")
    p.add_argument("--reemplazo", choices=["FIFO", "LRU", "fifo", "lru"])
    p.add_argument("--costo-carga", type=int, dest="costo_carga")
    p.add_argument("--max-ticks", type=int, dest="max_ticks")
    p.add_argument("--log", action="store_true", help="mostrar el log paso a paso")
    p.add_argument("--sin-linea-tiempo", action="store_true")
    p.add_argument("--exportar", metavar="ARCHIVO", help="guardar las métricas en JSON")
    return p


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    cambios = {k: getattr(args, k) for k in ("algoritmo", "quantum", "expropiativo", "frames", "tamano_frame",
                                             "frames_so", "reemplazo", "costo_carga",
                                             "max_ticks") if getattr(args, k) is not None}
    if str(cambios.get("algoritmo", "")).upper() == "SRTF":
        cambios["algoritmo"] = "SJF"
        cambios.setdefault("expropiativo", True)
    try:
        escenario = cargar_escenario(args.escenario)
        if args.log:
            print(f"=== LOG: {escenario.nombre} ===")
        r = ejecutar_escenario(escenario, echo=args.log, **cambios)
    except (EscenarioInvalido, ConfiguracionInvalida) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    c = r.configuracion
    print()
    print(f"=== {escenario.nombre} ===")
    if escenario.descripcion:
        print(escenario.descripcion)
    print(f"Configuración: {c.etiqueta()} | T={c.tamano_frame} K={c.frames_so} "
          f"carga={c.costo_carga} ticks")
    if not args.sin_linea_tiempo:
        print("\n--- Línea de tiempo ---")
        print(formatear_linea_tiempo(r.linea_tiempo))
    print("\n--- Procesos ---")
    print(formatear_tabla_procesos(r.metricas))
    print("\n--- Métricas globales ---")
    print(formatear_globales(r.metricas))
    ints = r.metricas["globales"]["interrupciones"]
    print("Interrupciones atendidas   : " + ", ".join(f"{k}={v}" for k, v in ints.items()))

    if args.exportar:
        with open(args.exportar, "w", encoding="utf-8") as f:
            json.dump({"escenario": escenario.nombre, "configuracion": c.como_dict(),
                       **r.metricas}, f, ensure_ascii=False, indent=2)
        print(f"\nMétricas guardadas en {args.exportar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
