"""Barra superior: escenario, estado, tick y controles de ejecución."""
import tkinter as tk
from tkinter import ttk

from ui import tema as t

ESTADOS = {  # estado -> (texto, color)
    "LISTA": ("LISTA PARA INICIAR", t.TEXTO_SUAVE),
    "CORRIENDO": ("EN EJECUCIÓN", t.VERDE),
    "PAUSADA": ("PAUSADA", t.AMBAR),
    "TERMINADO": ("TERMINADA", t.ACENTO_CLARO),
    "ESTANCADO": ("ESTANCADA: nada puede cambiar", t.AMBAR),
    "LIMITE": ("LÍMITE DE TICKS ALCANZADO", t.AMBAR),
}


class BarraSuperior(tk.Frame):
    def __init__(self, padre, f: t.Fuentes, al_iniciar_pausar, al_paso, al_reiniciar,
                 al_cambiar_velocidad, velocidad_inicial=4):
        super().__init__(padre, bg=t.BARRA, highlightthickness=1, highlightbackground=t.BORDE)
        self.f = f
        izq = tk.Frame(self, bg=t.BARRA)
        izq.pack(side="left", padx=(20, 12), pady=12)

        logo = tk.Canvas(izq, width=28, height=28, bg=t.BARRA, highlightthickness=0)
        logo.create_rectangle(2, 2, 26, 26, outline=t.ACENTO, width=2)
        for y, x2 in ((9, 20), (14, 16), (19, 20)):
            logo.create_line(8, y, x2, y, fill=t.TEXTO, width=2)
        logo.pack(side="left", padx=(0, 10))
        textos = tk.Frame(izq, bg=t.BARRA)
        textos.pack(side="left")
        tk.Label(textos, text="SIMULADOR SO", font=f.titulo, fg=t.TEXTO, bg=t.BARRA).pack(anchor="w")
        tk.Label(textos, text="GESTIÓN DE PROCESOS Y MEMORIA · UNI", font=f.mini,
                 fg=t.TEXTO_SUAVE, bg=t.BARRA).pack(anchor="w")

        esc = tk.Frame(self, bg=t.BARRA, highlightthickness=1, highlightbackground=t.BORDE)
        esc.pack(side="left", padx=12)
        t.etiqueta(esc, f, "Escenario", bg=t.BARRA).pack(side="left", padx=(10, 6), pady=6)
        self.lbl_escenario = tk.Label(esc, text="", font=f.mono, fg=t.TEXTO, bg=t.BARRA)
        self.lbl_escenario.pack(side="left", padx=(0, 10))

        estado = tk.Frame(self, bg=t.BARRA)
        estado.pack(side="left", padx=12)
        self.punto = tk.Canvas(estado, width=10, height=10, bg=t.BARRA, highlightthickness=0)
        self.ovalo = self.punto.create_oval(1, 1, 9, 9, fill=t.TEXTO_SUAVE, outline="")
        self.punto.pack(side="left", padx=(0, 6))
        self.lbl_estado = tk.Label(estado, text="", font=f.mono, bg=t.BARRA)
        self.lbl_estado.pack(side="left")

        # Controles (de derecha a izquierda)
        der = tk.Frame(self, bg=t.BARRA)
        der.pack(side="right", padx=(8, 20))
        self.lbl_vel = tk.Label(der, text="", font=f.mono, fg=t.TEXTO, bg=t.BARRA, width=7)
        self.lbl_vel.pack(side="right")
        self._al_vel = al_cambiar_velocidad
        self.vel = ttk.Scale(der, from_=1, to=30, orient="horizontal", length=120,
                             style="Velocidad.Horizontal.TScale", command=self._vel_cambiada)
        self.vel.set(velocidad_inicial)
        self.vel.pack(side="right", padx=6)
        t.etiqueta(der, f, "Velocidad", bg=t.BARRA).pack(side="right", padx=(12, 0))
        self._vel_cambiada(velocidad_inicial)

        self.btn_reiniciar = t.boton(der, f, "↺ Reiniciar", al_reiniciar)
        self.btn_reiniciar.pack(side="right", padx=4)
        self.btn_paso = t.boton(der, f, "▶| Paso", al_paso)
        self.btn_paso.pack(side="right", padx=4)
        self.btn_iniciar = t.boton(der, f, "▶ Iniciar", al_iniciar_pausar, primario=True, ancho=10)
        self.btn_iniciar.pack(side="right", padx=4)

        tick = tk.Frame(self, bg=t.BARRA)
        tick.pack(side="right", padx=16)
        t.etiqueta(tick, f, "Tick", bg=t.BARRA).pack(side="left", padx=(0, 8), pady=(10, 0))
        self.lbl_tick = tk.Label(tick, text="---", font=f.tick, fg=t.BLANCO, bg=t.BARRA)
        self.lbl_tick.pack(side="left")

    def _vel_cambiada(self, valor):
        v = int(round(float(valor)))
        self.lbl_vel.configure(text=f"{v} t/s")
        self._al_vel(v)

    def mostrar(self, escenario: str, estado: str, tick, corriendo: bool, finalizada: bool):
        self.lbl_escenario.configure(text=escenario)
        texto, color = ESTADOS.get(estado, (estado, t.TEXTO_SUAVE))
        self.lbl_estado.configure(text=texto, fg=color)
        self.punto.itemconfigure(self.ovalo, fill=color)
        self.lbl_tick.configure(text="---" if tick is None else f"{tick:03d}")
        self.btn_iniciar.configure(text="❚❚ Pausar" if corriendo else "▶ Iniciar",
                                   state="disabled" if finalizada else "normal")
        self.btn_paso.configure(state="disabled" if finalizada else "normal")
