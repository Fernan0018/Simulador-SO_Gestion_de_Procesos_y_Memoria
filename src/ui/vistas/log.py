"""Log paso a paso: cada evento del log transaccional, con filtro por componente."""
import tkinter as tk
from tkinter import ttk

from ui import tema as t

FILTROS = ("TODO", "INT", "SCHED", "DISPATCH", "MEMORIA", "RELOJ", "KERNEL")
MAX_GUARDADOS = 20000       # eventos que se guardan para poder refiltrar
MAX_LINEAS = 4000           # líneas que muestra el cuadro de texto


class PanelLog:
    def __init__(self, padre, f: t.Fuentes):
        self.f = f
        self.marco, c, det = t.panel(padre, f, "Log paso a paso")
        botones = tk.Frame(det.master, bg=t.PANEL)
        botones.pack(side="right")
        det.destroy()
        self.filtro = tk.StringVar(value="TODO")
        for nombre in FILTROS:
            tk.Radiobutton(botones, text=nombre, value=nombre, variable=self.filtro, indicatoron=0,
                           font=f.mono_chica, bg=t.PANEL, fg=t.TEXTO_SUAVE, selectcolor=t.BORDE,
                           activebackground=t.BORDE, activeforeground=t.TEXTO, relief="flat",
                           bd=0, offrelief="flat", highlightthickness=1,
                           highlightbackground=t.BORDE_FUERTE, padx=8, pady=3, cursor="hand2",
                           command=self._refiltrar).pack(side="left", padx=(4, 0))

        self.texto = tk.Text(c, bg=t.FONDO, fg=t.TEXTO, font=f.mono_chica, wrap="none",
                             relief="flat", highlightthickness=1, highlightbackground=t.LINEA,
                             padx=10, pady=8, height=8, cursor="arrow", spacing1=2, spacing3=2)
        barra = ttk.Scrollbar(c, orient="vertical", command=self._desplazar)
        self.texto.configure(yscrollcommand=barra.set)
        self.texto.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        c.rowconfigure(0, weight=1)
        c.columnconfigure(0, weight=1)
        self.texto.tag_configure("tenue", foreground=t.TEXTO_TENUE)
        self.texto.tag_configure("ultimo", background="#1E1316")
        for comp, color in t.COLOR_COMPONENTE.items():
            self.texto.tag_configure(comp, foreground=color)
        self.texto.configure(state="disabled")
        self.eventos = []
        # Sigue al último evento salvo que el usuario haya subido a mano para leer.
        self.seguir = True
        for sec in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.texto.bind(sec, lambda e: self.texto.after_idle(self._revisar_seguir), add="+")

    def _desplazar(self, *args):
        self.texto.yview(*args)
        self._revisar_seguir()

    def _revisar_seguir(self):
        self.seguir = self.texto.yview()[1] >= 0.999

    def limpiar(self):
        self.eventos = []
        self.seguir = True
        self._escribir([], borrar=True)

    def agregar(self, eventos):
        if not eventos:
            return
        self.eventos.extend(eventos)
        if len(self.eventos) > MAX_GUARDADOS:
            del self.eventos[:len(self.eventos) - MAX_GUARDADOS]
        self._escribir(self._filtrar(eventos))

    def _filtrar(self, eventos):
        filtro = self.filtro.get()
        if filtro == "TODO":
            return eventos
        return [e for e in eventos if e.componente == filtro]

    def _refiltrar(self):
        self._escribir(self._filtrar(self.eventos)[-MAX_LINEAS:], borrar=True)

    def _escribir(self, eventos, borrar=False):
        tx = self.texto
        tx.configure(state="normal")
        if borrar:
            tx.delete("1.0", "end")
        tx.tag_remove("ultimo", "1.0", "end")
        for e in eventos:
            tx.insert("end", f"#{e.n:04d}  ", "tenue")
            tx.insert("end", f"t={e.tick:03d}  ", "tenue")
            tx.insert("end", f"{e.componente:<9} ", e.componente)
            tx.insert("end", e.mensaje + "\n")
        lineas = int(tx.index("end-1c").split(".")[0])
        if lineas > MAX_LINEAS:
            tx.delete("1.0", f"{lineas - MAX_LINEAS}.0")
        if eventos:
            tx.tag_add("ultimo", "end-2l linestart", "end-1c")
        tx.configure(state="disabled")
        if self.seguir or borrar:
            tx.see("end")
