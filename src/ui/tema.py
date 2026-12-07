"""Colores, fuentes y piezas visuales comunes de la interfaz.

Estilo: minimalista y técnico, fondo casi negro y el guinda de la UNI como color
principal. Los estados de los procesos se distinguen por color, por claridad y
por letra (E/L/B/S), no solo por el tono.
"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# --- colores -------------------------------------------------------------------

FONDO = "#0B0809"
BARRA = "#0F0B0C"
PANEL = "#130E10"
CAMPO = "#0B0809"           # fondo de entradas
BORDE = "#2B1D21"
BORDE_CAMPO = "#3A262B"
BORDE_FUERTE = "#4A2B32"
LINEA = "#22181B"

TEXTO = "#EDE4E6"
TEXTO_SUAVE = "#A8989B"
TEXTO_TENUE = "#7E6E72"
TEXTO_APAGADO = "#5E5053"

ACENTO = "#8E1B2E"          # guinda UNI
ACENTO_ACTIVO = "#A3122A"
ACENTO_CLARO = "#F07A86"
AMBAR = "#E6B866"
VERDE = "#3DDC97"
BLANCO = "#FFFFFF"

# estado -> (fondo, texto)
COLOR_ESTADO = {
    "EJECUCION": ("#D7263D", BLANCO),
    "LISTO": ("#5E1A26", "#F3C9CF"),
    "BLOQUEADO": ("#2A2224", "#B9AAAD"),
    "SUSPENDIDO": ("#C9973A", "#1A1012"),
    "NUEVO": (PANEL, TEXTO_APAGADO),
    "TERMINADO": (PANEL, TEXTO_APAGADO),
}
BORDE_BLOQUEADO = "#5A4A4E"
LETRA_ESTADO = {"EJECUCION": "E", "LISTO": "L", "BLOQUEADO": "B", "SUSPENDIDO": "S",
                "NUEVO": "", "TERMINADO": "·"}
# color del texto del estado en tablas (sobre fondo oscuro)
TEXTO_ESTADO = {"EJECUCION": "#FF6B7A", "LISTO": "#F3C9CF", "BLOQUEADO": "#B9AAAD",
                "SUSPENDIDO": AMBAR, "NUEVO": TEXTO_TENUE, "TERMINADO": TEXTO_APAGADO}

COLOR_COMPONENTE = {"INT": AMBAR, "SCHED": ACENTO_CLARO, "DISPATCH": "#C59CFF",
                    "RELOJ": TEXTO_TENUE, "MEMORIA": "#7FC8F8", "KERNEL": "#FF9F6B"}

# Abreviaturas de interrupciones para la línea de tiempo.
ABREVIATURA_INT = {"PROCESS_ARRIVAL": "LL", "PAGE_FAULT": "PF", "IO_COMPLETE": "IOC",
                   "IO_REQUEST": "IOR", "TIMER": "TMR", "SIGNAL": "SIG",
                   "DIV_ZERO": "DV0", "PROCESS_END": "FIN"}
LEYENDA_INT = ("LL = llegada · PF = fallo de página · IOC = fin de E/S · IOR = solicitud de E/S · "
               "TMR = timer · SIG = señal · DV0 = división entre cero · FIN = fin de proceso")

# --- fuentes -------------------------------------------------------------------

MONO = ("JetBrains Mono", "JetBrainsMono Nerd Font Mono", "JetBrainsMono NFM", "Cascadia Mono",
        "Consolas", "DejaVu Sans Mono", "Menlo", "Liberation Mono", "Courier New")
SANS = ("Inter", "Segoe UI", "Helvetica Neue", "Cantarell", "Noto Sans", "DejaVu Sans", "Arial")
TITULOS = ("Space Grotesk",) + SANS


def _elegir(disponibles, preferidas, defecto):
    for f in preferidas:
        if f in disponibles:
            return f
    return defecto


class Fuentes:
    """Fuentes con alternativas: se usa la primera que esté instalada en la PC."""

    def __init__(self, root: tk.Misc):
        disp = set(tkfont.families(root))
        mono = _elegir(disp, MONO, "TkFixedFont")
        sans = _elegir(disp, SANS, "TkDefaultFont")
        titulos = _elegir(disp, TITULOS, sans)
        self.familia_mono = mono
        self.titulo = tkfont.Font(root, family=titulos, size=14, weight="bold")
        self.cuerpo = tkfont.Font(root, family=sans, size=10)
        self.cuerpo_negrita = tkfont.Font(root, family=sans, size=10, weight="bold")
        self.etiqueta = tkfont.Font(root, family=mono, size=8)
        self.mono = tkfont.Font(root, family=mono, size=10)
        self.mono_negrita = tkfont.Font(root, family=mono, size=10, weight="bold")
        self.mono_chica = tkfont.Font(root, family=mono, size=8)
        self.mini = tkfont.Font(root, family=mono, size=7)
        self.kpi = tkfont.Font(root, family=mono, size=16, weight="bold")
        self.tick = tkfont.Font(root, family=mono, size=24, weight="bold")
        self.cpu = tkfont.Font(root, family=titulos, size=20, weight="bold")



def configurar_estilos(root: tk.Tk, f: Fuentes) -> None:
    """Estilo oscuro para los widgets ttk (tablas, barras de desplazamiento, listas)."""
    root.configure(bg=FONDO)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXTO,
                bordercolor=PANEL, lightcolor=PANEL, darkcolor=PANEL, rowheight=24,
                font=f.mono)
    s.map("Treeview", background=[("selected", "#3A1820")], foreground=[("selected", TEXTO)])
    s.configure("Treeview.Heading", background=PANEL, foreground=TEXTO_SUAVE, relief="flat",
                font=f.mono_chica, bordercolor=BORDE, lightcolor=PANEL, darkcolor=PANEL,
                padding=(6, 4))
    s.map("Treeview.Heading", background=[("active", PANEL)])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    for orient in ("Vertical", "Horizontal"):
        s.configure(f"{orient}.TScrollbar", background=BORDE_CAMPO, troughcolor=PANEL,
                    bordercolor=PANEL, lightcolor=BORDE_CAMPO, darkcolor=BORDE_CAMPO,
                    arrowcolor=TEXTO_SUAVE, gripcount=0)
        s.map(f"{orient}.TScrollbar", background=[("active", BORDE_FUERTE)])
    s.configure("Velocidad.Horizontal.TScale", background=ACENTO_CLARO, troughcolor=BORDE,
                bordercolor=BARRA, lightcolor=ACENTO_CLARO, darkcolor=ACENTO_CLARO, sliderthickness=14,
                troughrelief="flat", gripcount=0)
    s.map("Velocidad.Horizontal.TScale", background=[("active", BLANCO)])
    s.configure("TCombobox", fieldbackground=CAMPO, background=PANEL, foreground=TEXTO,
                arrowcolor=TEXTO, bordercolor=BORDE_CAMPO, lightcolor=CAMPO, darkcolor=CAMPO,
                selectbackground=CAMPO, selectforeground=TEXTO, padding=6)
    s.map("TCombobox", fieldbackground=[("readonly", CAMPO)], foreground=[("readonly", TEXTO)],
          selectbackground=[("readonly", CAMPO)], selectforeground=[("readonly", TEXTO)])
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", TEXTO)
    root.option_add("*TCombobox*Listbox.selectBackground", ACENTO)
    root.option_add("*TCombobox*Listbox.selectForeground", BLANCO)
    root.option_add("*TCombobox*Listbox.font", f.mono)


# --- piezas comunes --------------------------------------------------------------

def panel(padre, f: Fuentes, titulo: str, detalle: str = ""):
    """Panel con borde fino y título estilo comentario (`// CPU`).

    Devuelve (marco, cuerpo, etiqueta_detalle).
    """
    marco = tk.Frame(padre, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
    cab = tk.Frame(marco, bg=PANEL)
    cab.pack(fill="x", padx=14, pady=(12, 6))
    tk.Label(cab, text=f"// {titulo.upper()}", font=f.etiqueta, fg=ACENTO_CLARO,
             bg=PANEL).pack(side="left")
    det = tk.Label(cab, text=detalle, font=f.mono_chica, fg=TEXTO_SUAVE, bg=PANEL)
    det.pack(side="right")
    cuerpo = tk.Frame(marco, bg=PANEL)
    cuerpo.pack(fill="both", expand=True, padx=14, pady=(0, 12))
    return marco, cuerpo, det


def etiqueta(padre, f: Fuentes, texto: str, bg=PANEL, fg=TEXTO_SUAVE):
    return tk.Label(padre, text=texto.upper(), font=f.etiqueta, fg=fg, bg=bg)


def boton(padre, f: Fuentes, texto: str, comando, primario=False, ancho=None):
    b = tk.Button(padre, text=texto, command=comando, font=f.cuerpo_negrita if primario else f.cuerpo,
                  bg=ACENTO if primario else PANEL, fg=BLANCO if primario else TEXTO,
                  activebackground=ACENTO_ACTIVO if primario else BORDE,
                  activeforeground=BLANCO, disabledforeground=TEXTO_APAGADO,
                  relief="flat", bd=0, highlightthickness=1,
                  highlightbackground=ACENTO if primario else BORDE_FUERTE,
                  padx=14, pady=8, cursor="hand2")
    if ancho:
        b.configure(width=ancho)
    return b


def entrada_numero(padre, f: Fuentes, variable, desde=1, hasta=99999):
    return tk.Spinbox(padre, from_=desde, to=hasta, textvariable=variable, font=f.mono,
                      width=6, bg=CAMPO, fg=TEXTO, insertbackground=TEXTO,
                      buttonbackground=PANEL, relief="flat", highlightthickness=1,
                      highlightbackground=BORDE_CAMPO, highlightcolor=ACENTO,
                      disabledbackground=PANEL, disabledforeground=TEXTO_APAGADO,
                      readonlybackground=CAMPO)


def segmentado(padre, f: Fuentes, variable, opciones, comando=None):
    """Grupo de botones excluyentes (como FCFS | SJF | RR)."""
    marco = tk.Frame(padre, bg=BORDE_CAMPO, padx=1, pady=1)
    for i, op in enumerate(opciones):
        rb = tk.Radiobutton(marco, text=op, value=op, variable=variable, indicatoron=0,
                            font=f.cuerpo_negrita, bg=CAMPO, fg=TEXTO, selectcolor=ACENTO,
                            activebackground=BORDE, activeforeground=BLANCO, relief="flat",
                            bd=0, offrelief="flat", highlightthickness=0, padx=6, pady=8,
                            cursor="hand2", command=comando)
        rb.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 1, 0))
        marco.columnconfigure(i, weight=1, uniform="seg")
    return marco
