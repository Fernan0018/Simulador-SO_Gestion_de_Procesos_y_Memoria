"""Interfaz en vivo del simulador (Tkinter).

Uso:
  python src/interfaz.py
  python src/interfaz.py escenarios/memoria_justa.json

Muestra en tiempo real el mapa de frames, la línea de tiempo, la tabla de PCB,
las métricas y el log paso a paso. Atajos: Espacio = iniciar / pausar,
Flecha derecha = un paso, Ctrl+R = reiniciar.
"""
import sys

try:
    import tkinter  # noqa: F401
except ImportError:
    print("Esta interfaz necesita Tkinter, que no está disponible en este Python.\n"
          "En Windows y macOS viene con el instalador de python.org; en Linux instala el "
          "paquete de Tk de tu distribución (por ejemplo python3-tk o tk).", file=sys.stderr)
    sys.exit(1)

from ui.app import main

if __name__ == "__main__":
    sys.exit(main())
