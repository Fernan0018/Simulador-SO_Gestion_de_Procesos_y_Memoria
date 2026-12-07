"""Tarjeta de la CPU: proceso en ejecución, quantum y colas."""
import tkinter as tk

from ui import tema as t

MAX_FICHAS = 10      # procesos que se muestran por cola; el resto como "+N"


class PanelCPU:
    """`self.marco` es el widget que se ubica en la ventana."""

    def __init__(self, padre, f: t.Fuentes):
        self.f = f
        self.marco, c, self.lbl_alg = t.panel(padre, f, "CPU")
        arriba = tk.Frame(c, bg=t.PANEL)
        arriba.pack(fill="x")
        self.caja = tk.Label(arriba, text="—", font=f.cpu, fg=t.TEXTO, bg=t.PANEL, width=4, height=1, pady=8,
                             highlightthickness=2, highlightbackground=t.ACENTO)
        self.caja.pack(side="left", padx=(0, 14))
        der = tk.Frame(arriba, bg=t.PANEL)
        der.pack(side="left", fill="x", expand=True)
        fila = tk.Frame(der, bg=t.PANEL)
        fila.pack(fill="x")
        t.etiqueta(fila, f, "Quantum restante").pack(side="left")
        self.lbl_q = tk.Label(fila, text="", font=f.mono, fg=t.TEXTO, bg=t.PANEL)
        self.lbl_q.pack(side="right")
        self.barra = tk.Canvas(der, width=120, height=6, bg=t.BORDE, highlightthickness=0)
        self.barra.pack(fill="x", pady=6)
        self.relleno = self.barra.create_rectangle(0, 0, 0, 6, fill=t.ACENTO, outline="")
        self.lbl_det = tk.Label(der, text="", font=f.mono_chica, fg=t.TEXTO_SUAVE, bg=t.PANEL,
                                anchor="w", justify="left")
        self.lbl_det.pack(fill="x")
        self.lbl_det.bind("<Configure>", lambda e: self.lbl_det.configure(wraplength=max(80, e.width)))

        self.colas = {}
        for clave, texto in (("listos", "Cola de listos"), ("bloqueados", "Bloqueados"),
                             ("suspendidos", "Suspendidos")):
            fila = tk.Frame(c, bg=t.PANEL)
            fila.pack(fill="x", pady=(6, 0))
            t.etiqueta(fila, f, texto).pack(side="left")
            fichas = tk.Frame(fila, bg=t.PANEL)
            fichas.pack(side="left", padx=(10, 0))
            borde, color = {"listos": (t.BORDE_FUERTE, t.TEXTO),
                            "bloqueados": (t.BORDE_BLOQUEADO, t.TEXTO_SUAVE),
                            "suspendidos": (t.COLOR_ESTADO["SUSPENDIDO"][0], t.AMBAR)}[clave]
            # Fichas creadas una sola vez y reutilizadas (crear widgets en cada tick es lento).
            pool = [tk.Label(fichas, text="", font=f.mono_chica, fg=color, bg=t.PANEL, padx=6,
                             pady=1, highlightthickness=1, highlightbackground=borde)
                    for _ in range(MAX_FICHAS + 1)]
            vacia = tk.Label(fichas, text="—", font=f.mono_chica, fg=t.TEXTO_APAGADO, bg=t.PANEL)
            self.colas[clave] = (pool, vacia, [None])
        self._frac = 0.0
        self.barra.bind("<Configure>", lambda e: self._dibujar_barra())

    def _dibujar_barra(self):
        w = self.barra.winfo_width()
        self.barra.coords(self.relleno, 0, 0, int(w * self._frac), 6)

    def _fichas(self, clave, pids):
        pool, vacia, previo = self.colas[clave]
        textos = [f"P{p}" for p in pids[:MAX_FICHAS]]
        if len(pids) > MAX_FICHAS:
            textos.append(f"+{len(pids) - MAX_FICHAS}")
        if previo[0] == textos:
            return
        previo[0] = textos
        vacia.pack_forget()
        for w in pool:
            w.pack_forget()
        for w, tx in zip(pool, textos):
            w.configure(text=tx)
            w.pack(side="left", padx=(0, 4))
        if not textos:
            vacia.pack(side="left")

    def mostrar(self, cpu: dict, colas: dict):
        q = cpu["quantum"]
        self.lbl_alg.configure(text=cpu["algoritmo"] + (f" · q={q}" if q else ""))
        if cpu["pid"] is None:
            self.caja.configure(text="—", fg=t.TEXTO_APAGADO, highlightbackground=t.BORDE_FUERTE)
            self.lbl_det.configure(text="CPU libre")
        else:
            self.caja.configure(text=f"P{cpu['pid']}", fg=t.TEXTO, highlightbackground=t.ACENTO)
            self.lbl_det.configure(text=f"PC {cpu['pc']} · ráfaga restante {cpu['rafaga_restante']}"
                                        f" · página {cpu['pagina']}")
        if q and cpu["quantum_restante"] is not None:
            self.lbl_q.configure(text=f"{cpu['quantum_restante']} / {q}")
            self._frac = max(0.0, cpu["quantum_restante"] / q)
        else:
            self.lbl_q.configure(text="sin quantum" if not q else "—")
            self._frac = 1.0 if (not q and cpu["pid"] is not None) else 0.0
        self._dibujar_barra()
        for clave in self.colas:
            self._fichas(clave, colas[clave])
