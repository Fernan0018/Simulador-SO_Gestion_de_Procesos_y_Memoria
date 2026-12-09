import sys

try:
    import tkinter
except ImportError:
    print("Esta interfaz necesita Tkinter, que no está disponible en este Python.\n"
          "En Windows y macOS viene con el instalador de python.org; en Linux instala el "
          "paquete de Tk de tu distribución (por ejemplo python3-tk o tk).", file=sys.stderr)
    sys.exit(1)

from ui.app import main

if __name__ == "__main__":
    sys.exit(main())

