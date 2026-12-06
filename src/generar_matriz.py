"""Genera docs/combinaciones.md corriendo todas las combinaciones de cada escenario.

Uso:
  python src/generar_matriz.py
  python src/generar_matriz.py --escenarios escenarios --salida docs/combinaciones.md
"""
import argparse
import sys
from pathlib import Path

from scenarios import (ConfiguracionInvalida, EscenarioInvalido, cargar_escenario,
                       listar_escenarios)
from scenarios.matriz import combinaciones, generar_markdown

RAIZ = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Genera la matriz de combinaciones en Markdown.")
    p.add_argument("--escenarios", default=str(RAIZ / "escenarios"), help="carpeta con los .json")
    p.add_argument("--salida", default=str(RAIZ / "docs" / "combinaciones.md"))
    args = p.parse_args(argv)
    try:
        escenarios = [cargar_escenario(r) for r in listar_escenarios(args.escenarios)]
        if not escenarios:
            print(f"No hay escenarios .json en {args.escenarios}", file=sys.stderr)
            return 1
        texto = generar_markdown(escenarios)
    except (EscenarioInvalido, ConfiguracionInvalida) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(texto + "\n", encoding="utf-8")
    total = sum(len(combinaciones(e)) for e in escenarios)
    print(f"{len(escenarios)} escenarios, {total} simulaciones -> {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
