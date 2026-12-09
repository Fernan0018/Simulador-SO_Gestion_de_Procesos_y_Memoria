"""Tarjetas de métricas (sección 9 de docs/arquitectura.md) y cambios de contexto."""
import tkinter as tk

from ui import tema as t

TARJETAS = ("cambios", "fallos", "uso", "rendimiento", "espera", "retorno", "respuesta", "terminados")
TITULOS = {"cambios": "Cambios contexto", "fallos": "Fallos de página", "uso": "Uso de CPU",
           "rendimiento": "Rendimiento", "espera": "Espera prom.", "retorno": "Retorno prom.",
           "respuesta": "Respuesta prom.", "terminados": "Terminados"}
COLUMNAS = 4


def _num(x, nd=2):
    return "—" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


class PanelMetricas:
    def __init__(self, padre, f: t.Fuentes):
        self.marco = tk.Frame(padre, bg=t.FONDO)
        self.valores, self.subs = {}, {}
        for i, clave in enumerate(TARJETAS):
            fila, col = divmod(i, COLUMNAS)
            card = tk.Frame(self.marco, bg=t.PANEL, highlightthickness=1, highlightbackground=t.BORDE)
            card.grid(row=fila, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0),
                      pady=(0 if fila == 0 else 10, 0))
            t.etiqueta(card, f, TITULOS[clave]).pack(anchor="w", padx=12, pady=(8, 0))
            self.valores[clave] = tk.Label(card, text="—", font=f.kpi, fg=t.BLANCO, bg=t.PANEL)
            self.valores[clave].pack(anchor="w", padx=12)
            sub = tk.Label(card, text="", font=f.mono_chica, fg=t.TEXTO_SUAVE, bg=t.PANEL,
                           anchor="w", justify="left")
            sub.pack(anchor="w", fill="x", padx=12, pady=(0, 8))
            sub.bind("<Configure>", lambda e, w=sub: w.configure(wraplength=max(60, e.width)))
            self.subs[clave] = sub
        for col in range(COLUMNAS):
            self.marco.columnconfigure(col, weight=1, uniform="kpi")
        for fila in range(2):
            self.marco.rowconfigure(fila, weight=1)

    def _poner(self, clave, valor, sub=""):
        self.valores[clave].configure(text=valor)
        self.subs[clave].configure(text=sub)

    def mostrar(self, metricas: dict, reemplazo: str, ultimo_cambio=None, expropiaciones=None):
        g = metricas["globales"]
        sub = "aún ninguno"
        if ultimo_cambio is not None:
            d = ultimo_cambio.datos
            sub = f"P{d.get('saliente')} → P{d.get('entrante', ultimo_cambio.pid)} · t={ultimo_cambio.tick}"
        if expropiaciones is not None:      # SRTF: cuántos cambios fueron expropiaciones
            sub = f"{expropiaciones} exprop. · " + (sub if ultimo_cambio is not None else "—")
        self._poner("cambios", str(g["cambios_contexto"]), sub)
        self._poner("fallos", str(g["fallos_pagina"]), f"{g['reemplazos']} reempl. · {reemplazo}")
        self._poner("uso", f"{g['uso_cpu'] * 100:.0f}%",
                    f"{g['cpu_util']} út · {g['ticks_perdidos']} perd · {g['ticks_ociosos']} ocio")
        self._poner("rendimiento", _num(g["rendimiento"], 3), "completados / tick")
        self._poner("espera", _num(g["espera_promedio"]), "ticks en LISTO")
        self._poner("retorno", _num(g["retorno_promedio"]), "fin − llegada")
        self._poner("respuesta", _num(g["respuesta_promedio"]), "1ª CPU − llegada")
        self._poner("terminados", f"{g['completados']} / {g['procesos']}",
                    f"KILL {g['terminados_por_kill']} · ERR {g['terminados_por_error']}")
