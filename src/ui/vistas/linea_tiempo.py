"""Línea de tiempo: estado de cada proceso en cada tick, la CPU y las interrupciones.

Se dibuja en un Canvas "virtual": solo se dibujan las columnas (ticks) y filas
(procesos) que entran en pantalla. Así el costo de redibujar no crece con la
cantidad de ticks ni de procesos. Por defecto sigue al último tick; si el
usuario se desplaza hacia atrás, se queda donde lo dejó hasta que vuelva al final.
"""
import tkinter as tk
from tkinter import ttk

from ui import tema as t

CELDA = 30          # ancho de una columna (tick)
ALTO = 22           # alto de una fila (proceso)
SEP = 3
IZQ = 56            # columna de nombres
ALTO_CAB = 16
ALTO_INT = 36
MAX_INT_VISIBLES = 3


class LineaTiempo:
    def __init__(self, padre, f: t.Fuentes):
        self.f = f
        self.marco, c, det = t.panel(padre, f, "Línea de tiempo")
        leyenda = tk.Frame(det.master, bg=t.PANEL)     # en la cabecera del panel
        det.destroy()
        leyenda.pack(side="right")
        for est, nombre in (("EJECUCION", "Ejecución"), ("LISTO", "Listo"),
                            ("BLOQUEADO", "Bloqueado"), ("SUSPENDIDO", "Suspendido")):
            cuadro = tk.Canvas(leyenda, width=12, height=12, bg=t.PANEL, highlightthickness=0)
            cuadro.create_rectangle(0, 0, 11, 11, fill=t.COLOR_ESTADO[est][0],
                                    outline=t.BORDE_BLOQUEADO if est == "BLOQUEADO" else "")
            cuadro.pack(side="left", padx=(12, 4))
            tk.Label(leyenda, text=f"{t.LETRA_ESTADO[est]} {nombre}", font=f.mono_chica,
                     fg=t.TEXTO_SUAVE, bg=t.PANEL).pack(side="left")

        self.canvas = tk.Canvas(c, bg=t.PANEL, highlightthickness=0, height=150)
        self.vbar = ttk.Scrollbar(c, orient="vertical", command=self._vscroll)
        self.hbar = ttk.Scrollbar(c, orient="horizontal", command=self._hscroll)
        self.lbl_info = tk.Label(c, text="", font=f.mini, fg=t.AMBAR, bg=t.PANEL, anchor="w",
                                 justify="left")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.lbl_info.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        c.rowconfigure(0, weight=1)
        c.columnconfigure(0, weight=1)
        self.lbl_info.bind("<Configure>",
                           lambda e: self.lbl_info.configure(wraplength=max(200, e.width)))

        self.lt = {"ticks": [], "pids": [], "cpu": [], "estados": {}, "interrupciones": {}}
        self.col0 = 0
        self.fila0 = 0
        self.seguir = True
        self.canvas.bind("<Configure>", lambda e: self.mostrar(self.lt))
        self.canvas.bind("<Motion>", self._al_mover)
        self.canvas.bind("<Leave>", lambda e: self._info_por_defecto())
        for boton, dy in (("Button-4", -1), ("Button-5", 1)):          # rueda en Linux
            self.canvas.bind(f"<{boton}>", lambda e, d=dy: self._rueda(d, e))
            self.canvas.bind(f"<Shift-{boton}>", lambda e, d=dy: self._rueda(d, e, horizontal=True))
        self.canvas.bind("<MouseWheel>", lambda e: self._rueda(-1 if e.delta > 0 else 1, e))
        self.canvas.bind("<Shift-MouseWheel>",
                         lambda e: self._rueda(-1 if e.delta > 0 else 1, e, horizontal=True))
        self._info_por_defecto()

    # --- geometría ------------------------------------------------------------------

    @property
    def _y_cpu(self):
        return ALTO_CAB + 4

    @property
    def _y_int(self):
        return self._y_cpu + ALTO + SEP

    @property
    def _y_procesos(self):
        return self._y_int + ALTO_INT + 6

    def _cols_visibles(self):
        return max(1, (self.canvas.winfo_width() - IZQ) // (CELDA + SEP))

    def _filas_visibles(self):
        return max(1, (self.canvas.winfo_height() - self._y_procesos) // (ALTO + SEP))

    def _limitar(self):
        n, vis = len(self.lt["ticks"]), self._cols_visibles()
        self.col0 = max(0, min(self.col0, n - vis))
        np, visf = len(self.lt["pids"]), self._filas_visibles()
        self.fila0 = max(0, min(self.fila0, np - visf))

    # --- desplazamiento ---------------------------------------------------------------

    def _mover(self, args, total, visibles, actual):
        if args[0] == "moveto":
            return int(float(args[1]) * total)
        paso = int(args[1]) * (visibles if args[2] == "pages" else 1)
        return actual + paso

    def _hscroll(self, *args):
        n, vis = len(self.lt["ticks"]), self._cols_visibles()
        self.col0 = self._mover(args, n, vis, self.col0)
        self._limitar()
        self.seguir = self.col0 >= n - vis
        self._redibujar()

    def _vscroll(self, *args):
        self.fila0 = self._mover(args, len(self.lt["pids"]), self._filas_visibles(), self.fila0)
        self._limitar()
        self._redibujar()

    def _rueda(self, direccion, evento, horizontal=False):
        if horizontal:
            self._hscroll("scroll", direccion * 3, "units")
        else:
            self._vscroll("scroll", direccion, "units")

    # --- datos ------------------------------------------------------------------------

    def mostrar(self, lt: dict):
        self.lt = lt
        if self.seguir:
            self.col0 = len(lt["ticks"]) - self._cols_visibles()
        self._limitar()
        self._redibujar()

    def _info_por_defecto(self):
        self.lbl_info.configure(
            text=t.LEYENDA_INT + " · ◆ = expropiación SRTF  |  mouse: detalle · rueda / Shift+rueda: "
                                 "desplazar", fg=t.TEXTO_TENUE)

    def _al_mover(self, e):
        j = (e.x - IZQ) // (CELDA + SEP)
        idx = self.col0 + j
        if e.x < IZQ or idx >= len(self.lt["ticks"]):
            return self._info_por_defecto()
        tick = self.lt["ticks"][idx]
        cpu = self.lt["cpu"][idx]
        ints = self.lt["interrupciones"].get(tick, [])
        partes = []
        for i in ints:
            tx = i["tipo"] + (f"({i['senal']})" if "senal" in i else "")
            partes.append(tx + (f" P{i['pid']}" if i["pid"] is not None else ""))
        exp = self.lt.get("expropiaciones", {}).get(tick, [])
        extra = "".join(f" · SRTF: P{p} expropiado" for p in exp)
        self.lbl_info.configure(
            text=f"t={tick} · CPU: {'P' + str(cpu) if cpu is not None else 'libre'} · "
                 f"interrupciones: {', '.join(partes) or 'ninguna'}{extra}", fg=t.AMBAR)

    # --- dibujo -----------------------------------------------------------------------

    def _redibujar(self):
        cv = self.canvas
        cv.delete("all")
        lt = self.lt
        n = len(lt["ticks"])
        vis = self._cols_visibles()
        visf = self._filas_visibles()
        paso = CELDA + SEP
        fm = fc = self.f.mono_chica
        fmini = self.f.mini

        # nombres fijos
        cv.create_text(4, self._y_cpu + ALTO / 2, text="CPU", anchor="w", font=self.f.mono_negrita,
                       fill=t.TEXTO)
        cv.create_text(4, self._y_int + 10, text="INT", anchor="w", font=self.f.etiqueta,
                       fill=t.TEXTO_SUAVE)
        cv.create_line(0, self._y_procesos - 3, IZQ + vis * paso, self._y_procesos - 3, fill=t.LINEA)

        for j in range(vis):
            idx = self.col0 + j
            x = IZQ + j * paso
            if idx >= n:
                break
            tick = lt["ticks"][idx]
            ultimo = idx == n - 1
            cv.create_text(x + CELDA / 2, ALTO_CAB / 2, text=str(tick), font=fm,
                           fill=t.BLANCO if ultimo else t.TEXTO_TENUE)
            # CPU
            cpu = lt["cpu"][idx]
            y = self._y_cpu
            cv.create_rectangle(x, y, x + CELDA, y + ALTO, fill="#1C1416", outline="")
            if cpu is not None:
                cv.create_line(x, y + ALTO - 1, x + CELDA, y + ALTO - 1, fill=t.ACENTO, width=2)
            cv.create_text(x + CELDA / 2, y + ALTO / 2, text=f"P{cpu}" if cpu is not None else "—",
                           font=fc, fill=t.TEXTO if cpu is not None else t.TEXTO_APAGADO)
            if tick in lt.get("expropiaciones", {}):     # SRTF: aquí se expropió la CPU
                cv.create_polygon(x, y, x + 8, y, x, y + 8, fill=t.ACENTO_CLARO, outline="")
            # interrupciones
            ints = lt["interrupciones"].get(tick, [])
            y = self._y_int
            cv.create_line(x, y, x + CELDA, y, fill="#C9973A" if ints else t.LINEA)
            lineas = [t.ABREVIATURA_INT.get(i["tipo"], i["tipo"][:3])
                      + (str(i["pid"]) if i["pid"] is not None else "") for i in ints]
            if len(lineas) > MAX_INT_VISIBLES:
                lineas = lineas[:MAX_INT_VISIBLES - 1] + [f"+{len(ints) - MAX_INT_VISIBLES + 1}"]
            for k, tx in enumerate(lineas):
                cv.create_text(x + CELDA / 2, y + 7 + k * 10, text=tx, font=fmini, fill=t.AMBAR)

        # procesos (solo las filas visibles)
        pids = lt["pids"][self.fila0:self.fila0 + visf]
        for r, pid in enumerate(pids):
            y = self._y_procesos + r * (ALTO + SEP)
            cv.create_text(4, y + ALTO / 2, text=f"P{pid}", anchor="w", font=self.f.mono_negrita,
                           fill=t.TEXTO)
            estados = lt["estados"].get(pid, [])
            for j in range(vis):
                idx = self.col0 + j
                if idx >= n:
                    break
                est = estados[idx] if idx < len(estados) else "NUEVO"
                x = IZQ + j * paso
                if est == "NUEVO":
                    continue
                fondo, texto = t.COLOR_ESTADO[est]
                if est != "TERMINADO":
                    cv.create_rectangle(x, y, x + CELDA, y + ALTO, fill=fondo,
                                        outline=t.BORDE_BLOQUEADO if est == "BLOQUEADO" else "")
                cv.create_text(x + CELDA / 2, y + ALTO / 2, text=t.LETRA_ESTADO[est], font=fc,
                               fill=texto)

        # barras de desplazamiento
        self.hbar.set(*(self.col0 / n, min(1.0, (self.col0 + vis) / n)) if n > vis else (0, 1))
        np = len(lt["pids"])
        self.vbar.set(*(self.fila0 / np, min(1.0, (self.fila0 + visf) / np)) if np > visf else (0, 1))
