"""Panel de configuración: escenario, algoritmo, quantum, memoria y reemplazo."""
import tkinter as tk
from tkinter import ttk

from scenarios import Configuracion, Escenario
from ui import tema as t


class PanelConfiguracion(tk.Frame):
    def __init__(self, padre, f: t.Fuentes, nombres_escenarios, al_elegir_escenario,
                 al_abrir_archivo, al_aplicar, al_agregar, al_quitar, al_guardar):
        super().__init__(padre, bg=t.PANEL, highlightthickness=1, highlightbackground=t.BORDE)
        self.f = f
        c = tk.Frame(self, bg=t.PANEL)
        c.pack(fill="both", expand=True, padx=16, pady=14)

        self.v_escenario = tk.StringVar()
        self.v_algoritmo = tk.StringVar(value="FCFS")
        self.v_reemplazo = tk.StringVar(value="FIFO")
        self.v_expropiativo = tk.BooleanVar(value=False)
        self.v = {k: tk.StringVar() for k in ("quantum", "costo_carga", "frames",
                                               "tamano_frame", "frames_so")}

        self._titulo(c, "Configuración")
        self._campo(c, "Escenario")
        fila = tk.Frame(c, bg=t.PANEL)
        fila.pack(fill="x", pady=(0, 12))
        self.combo = ttk.Combobox(fila, textvariable=self.v_escenario, values=nombres_escenarios,
                                  state="readonly", font=f.mono, width=18)
        self.combo.pack(side="left", fill="x", expand=True)
        self.combo.bind("<<ComboboxSelected>>", lambda e: al_elegir_escenario(self.v_escenario.get()))
        t.boton(fila, f, "Abrir…", al_abrir_archivo).pack(side="left", padx=(6, 0))

        self._campo(c, "Algoritmo")
        t.segmentado(c, f, self.v_algoritmo, ("FCFS", "SJF", "RR"),
                     comando=self._algoritmo_cambiado).pack(fill="x", pady=(0, 8))
        # Solo con SJF: expropiativo (SRTF). Se deshabilita y desmarca con FCFS y RR.
        self.chk_expropiativo = tk.Checkbutton(
            c, text="Modo expropiativo (SRTF)", variable=self.v_expropiativo, font=f.cuerpo,
            bg=t.PANEL, fg=t.TEXTO, selectcolor=t.CAMPO, activebackground=t.PANEL,
            activeforeground=t.ACENTO_CLARO, disabledforeground=t.TEXTO_TENUE,
            highlightthickness=0, bd=0, anchor="w", cursor="hand2")
        self.chk_expropiativo.pack(fill="x", pady=(0, 12))

        dos = tk.Frame(c, bg=t.PANEL)
        dos.pack(fill="x", pady=(0, 12))
        self.spin_quantum = self._numero(dos, "Quantum", self.v["quantum"], 0)
        self._numero(dos, "Carga pág.", self.v["costo_carga"], 1)

        tk.Frame(c, bg=t.BORDE, height=1).pack(fill="x", pady=(4, 14))
        self._titulo(c, "Memoria")
        tres = tk.Frame(c, bg=t.PANEL)
        tres.pack(fill="x", pady=(0, 12))
        self._numero(tres, "N", self.v["frames"], 0)
        self._numero(tres, "T", self.v["tamano_frame"], 1)
        self._numero(tres, "K (SO)", self.v["frames_so"], 2)

        self._campo(c, "Reemplazo")
        t.segmentado(c, f, self.v_reemplazo, ("FIFO", "LRU")).pack(fill="x", pady=(0, 14))

        tk.Button(c, text="APLICAR Y REINICIAR", command=al_aplicar, font=f.cuerpo_negrita,
                  bg=t.PANEL, fg=t.ACENTO_CLARO, activebackground=t.ACENTO,
                  activeforeground=t.BLANCO, relief="flat", bd=0, highlightthickness=1,
                  highlightbackground=t.ACENTO, pady=9, cursor="hand2").pack(fill="x")

        self.lbl_error = tk.Label(c, text="", font=f.cuerpo, fg=t.AMBAR, bg=t.PANEL,
                                  wraplength=240, justify="left")
        self.lbl_error.pack(fill="x", pady=(6, 0))

        tk.Frame(c, bg=t.BORDE, height=1).pack(fill="x", pady=(8, 14))
        cab = tk.Frame(c, bg=t.PANEL)
        cab.pack(fill="x", pady=(0, 10))
        tk.Label(cab, text="// PROCESOS", font=f.etiqueta, fg=t.ACENTO_CLARO, bg=t.PANEL).pack(side="left")
        self.lbl_cantidad = tk.Label(cab, text="", font=f.mono_chica, fg=t.TEXTO_SUAVE, bg=t.PANEL)
        self.lbl_cantidad.pack(side="right")
        botones = tk.Frame(c, bg=t.PANEL)
        botones.pack(fill="x")
        for i, (texto, cmd) in enumerate((("+ Agregar", al_agregar), ("− Quitar", al_quitar),
                                          ("Guardar…", al_guardar))):
            b = t.boton(botones, f, texto, cmd, primario=(i == 0))
            b.configure(padx=4)
            b.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            botones.columnconfigure(i, weight=1, uniform="proc")
        self.lbl_info = tk.Label(c, text="", font=f.cuerpo, fg=t.TEXTO_SUAVE, bg=t.PANEL,
                                 wraplength=240, justify="left", anchor="w")
        self.lbl_info.pack(fill="x", pady=(12, 0))

    # --- construcción ------------------------------------------------------------

    def _titulo(self, padre, texto):
        tk.Label(padre, text=f"// {texto.upper()}", font=self.f.etiqueta, fg=t.ACENTO_CLARO,
                 bg=t.PANEL).pack(anchor="w", pady=(0, 10))

    def _campo(self, padre, texto):
        t.etiqueta(padre, self.f, texto).pack(anchor="w", pady=(0, 4))

    def _numero(self, padre, texto, variable, col):
        caja = tk.Frame(padre, bg=t.PANEL)
        caja.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 8, 0))
        padre.columnconfigure(col, weight=1, uniform="num")
        t.etiqueta(caja, self.f, texto).pack(anchor="w", pady=(0, 4))
        sp = t.entrada_numero(caja, self.f, variable)
        sp.pack(fill="x", ipady=5)
        return sp

    def _algoritmo_cambiado(self):
        rr = self.v_algoritmo.get() == "RR"
        sjf = self.v_algoritmo.get() == "SJF"
        self.spin_quantum.configure(state="normal" if rr else "disabled")
        self.chk_expropiativo.configure(state="normal" if sjf else "disabled")
        if not sjf:
            self.v_expropiativo.set(False)
        if rr and not self.v["quantum"].get().strip():
            self.v["quantum"].set("2")

    # --- datos ---------------------------------------------------------------------

    def cargar(self, nombre_escenario: str, escenario: Escenario, config: Configuracion,
               expropiativo: bool = False):
        """Muestra en el formulario la configuración que está corriendo."""
        self.v_escenario.set(nombre_escenario)
        self.v_algoritmo.set(config.algoritmo)
        self.v_expropiativo.set(bool(expropiativo))
        self.v_reemplazo.set(config.reemplazo)
        valores = {"quantum": config.quantum if config.quantum is not None else "",
                   "costo_carga": config.costo_carga, "frames": config.frames,
                   "tamano_frame": config.tamano_frame, "frames_so": config.frames_so}
        for k, v in valores.items():
            self.v[k].set(str(v))
        self._algoritmo_cambiado()
        self.mostrar_error("")
        self.actualizar_info(escenario)

    def actualizar_info(self, escenario: Escenario):
        """Descripción, cantidad de procesos y señales del escenario."""
        n = len(escenario.procesos)
        self.lbl_cantidad.configure(text=f"{n} en el escenario")
        info = []
        if escenario.descripcion:
            info.append(escenario.descripcion)
        if escenario.senales:
            info.append("Señales programadas: " + ", ".join(
                f"{s.senal} P{s.pid} (t={s.tick})" for s in sorted(escenario.senales, key=lambda s: s.tick)) + ".")
        self.lbl_info.configure(text="\n\n".join(info))

    def leer(self) -> dict:
        """Valores del formulario como texto (los valida el controlador)."""
        d = {k: v.get() for k, v in self.v.items()}
        d["algoritmo"] = self.v_algoritmo.get()
        d["reemplazo"] = self.v_reemplazo.get()
        d["expropiativo"] = self.v_expropiativo.get()
        return d

    def mostrar_error(self, texto: str):
        self.lbl_error.configure(text=texto)
