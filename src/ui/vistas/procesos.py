"""Diálogos para agregar y quitar procesos desde la interfaz."""
import tkinter as tk
from tkinter import ttk

from ui import tema as t


class _Dialogo(tk.Toplevel):
    """Ventana modal con el estilo de la interfaz."""

    def __init__(self, padre, f: t.Fuentes, titulo: str):
        super().__init__(padre)
        self.f = f
        self.title(titulo)
        self.configure(bg=t.PANEL)
        self.resizable(False, False)
        self.transient(padre)
        self.cuerpo = tk.Frame(self, bg=t.PANEL)
        self.cuerpo.pack(fill="both", expand=True, padx=20, pady=16)
        tk.Label(self.cuerpo, text=f"// {titulo.upper()}", font=f.etiqueta, fg=t.ACENTO_CLARO,
                 bg=t.PANEL).pack(anchor="w", pady=(0, 10))
        self.bind("<Escape>", lambda e: self.destroy())

    def _botones(self, texto_ok, al_ok):
        self.lbl_error = tk.Label(self.cuerpo, text="", font=self.f.cuerpo, fg=t.AMBAR, bg=t.PANEL,
                                  wraplength=340, justify="left", anchor="w")
        self.lbl_error.pack(fill="x", pady=(10, 0))
        fila = tk.Frame(self.cuerpo, bg=t.PANEL)
        fila.pack(fill="x", pady=(12, 0))
        t.boton(fila, self.f, texto_ok, al_ok, primario=True).pack(side="right")
        t.boton(fila, self.f, "Cancelar", self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda e: al_ok())

    def mostrar_modal(self):
        self.update_idletasks()
        p = self.master.winfo_toplevel()
        x = p.winfo_rootx() + (p.winfo_width() - self.winfo_reqwidth()) // 2
        y = p.winfo_rooty() + (p.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        try:
            self.grab_set()
        except tk.TclError:          # la ventana aún no es visible
            pass

    def mostrar_error(self, texto):
        self.lbl_error.configure(text=texto)


class DialogoAgregar(_Dialogo):
    """Formulario para agregar uno o varios procesos iguales.

    `al_agregar(valores)` recibe el formulario como texto y devuelve un mensaje de
    error (str) o None si se agregaron.
    """

    CAMPOS = (  # (clave, etiqueta, ayuda)
        ("pid", "PID", "del primero; los demás siguen en orden"),
        ("cantidad", "Cantidad", "procesos iguales a agregar"),
        ("llegada", "Llegada", "tick en que llega el primero"),
        ("separacion", "Separación", "ticks entre llegadas"),
        ("rafaga", "Ráfaga", "ticks de CPU que necesita"),
        ("paginas", "Páginas", "páginas de memoria que usa"),
        ("es_tick", "E/S: tick CPU", "opcional: tras cuántos ticks de CPU pide E/S"),
        ("es_duracion", "E/S: duración", "opcional: ticks que dura la E/S"),
    )

    def __init__(self, padre, f: t.Fuentes, valores_iniciales: dict, aviso: str, al_agregar):
        super().__init__(padre, f, "Agregar procesos")
        self.al_agregar = al_agregar
        tk.Label(self.cuerpo, text=aviso, font=f.cuerpo, fg=t.TEXTO_SUAVE, bg=t.PANEL,
                 wraplength=340, justify="left", anchor="w").pack(fill="x", pady=(0, 10))
        rejilla = tk.Frame(self.cuerpo, bg=t.PANEL)
        rejilla.pack(fill="x")
        self.v = {}
        for i, (clave, etiqueta, ayuda) in enumerate(self.CAMPOS):
            self.v[clave] = tk.StringVar(value=str(valores_iniciales.get(clave, "")))
            t.etiqueta(rejilla, f, etiqueta).grid(row=i, column=0, sticky="w", pady=4)
            e = tk.Entry(rejilla, textvariable=self.v[clave], font=f.mono, width=8, bg=t.CAMPO,
                         fg=t.TEXTO, insertbackground=t.TEXTO, relief="flat", highlightthickness=1,
                         highlightbackground=t.BORDE_CAMPO, highlightcolor=t.ACENTO)
            e.grid(row=i, column=1, sticky="w", padx=10, pady=4, ipady=4)
            tk.Label(rejilla, text=ayuda, font=f.mono_chica, fg=t.TEXTO_TENUE, bg=t.PANEL,
                     anchor="w").grid(row=i, column=2, sticky="w")
            if i == 0:
                self.primero = e
        self._botones("+ Agregar", self._ok)
        self.mostrar_modal()
        self.primero.focus_set()

    def _ok(self):
        error = self.al_agregar({k: v.get() for k, v in self.v.items()})
        if error:
            self.mostrar_error(error)
        else:
            self.destroy()


class DialogoQuitar(_Dialogo):
    """Elige un proceso del escenario para quitarlo. `al_quitar(pid)` devuelve error o None."""

    def __init__(self, padre, f: t.Fuentes, pids, al_quitar):
        super().__init__(padre, f, "Quitar proceso")
        self.al_quitar = al_quitar
        tk.Label(self.cuerpo, text="Se quita del escenario (con sus señales) y la simulación "
                                   "vuelve al tick 0.", font=f.cuerpo, fg=t.TEXTO_SUAVE, bg=t.PANEL,
                 wraplength=340, justify="left", anchor="w").pack(fill="x", pady=(0, 10))
        fila = tk.Frame(self.cuerpo, bg=t.PANEL)
        fila.pack(fill="x")
        t.etiqueta(fila, f, "Proceso").pack(side="left")
        self.v = tk.StringVar(value=f"P{pids[0]}" if pids else "")
        ttk.Combobox(fila, textvariable=self.v, values=[f"P{p}" for p in pids], state="readonly",
                     font=f.mono, width=8).pack(side="left", padx=10)
        self._botones("− Quitar", self._ok)
        self.mostrar_modal()

    def _ok(self):
        texto = self.v.get().lstrip("P")
        if not texto.isdigit():
            return self.mostrar_error("Elige un proceso.")
        error = self.al_quitar(int(texto))
        if error:
            self.mostrar_error(error)
        else:
            self.destroy()
