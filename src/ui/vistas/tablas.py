"""Tablas en vivo: mapa de frames y tabla de PCB."""
from tkinter import ttk

from ui import tema as t


def _guion(x):
    return "—" if x is None else x


class _Tabla:
    """Treeview con barra de desplazamiento que actualiza filas sin recrearlas."""

    def __init__(self, cuerpo, columnas, anchos, alto=8):
        self.tree = ttk.Treeview(cuerpo, columns=[c for c, _ in columnas], show="headings",
                                 height=alto, selectmode="browse")
        for (clave, titulo), ancho in zip(columnas, anchos):
            self.tree.heading(clave, text=titulo, anchor="w")
            self.tree.column(clave, width=ancho, minwidth=30, anchor="w", stretch=True)
        barra = ttk.Scrollbar(cuerpo, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=barra.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        cuerpo.rowconfigure(0, weight=1)
        cuerpo.columnconfigure(0, weight=1)
        self._previas = {}

    def poner(self, filas):
        """`filas`: lista de (iid, valores, tag). Solo toca las filas que cambiaron."""
        iids = [str(i) for i, _, _ in filas]
        if list(self._previas) != iids:
            self.tree.delete(*self.tree.get_children())
            self._previas = {}
            for iid, valores, tag in filas:
                self.tree.insert("", "end", iid=str(iid), values=valores, tags=(tag,))
                self._previas[str(iid)] = (valores, tag)
            return
        for iid, valores, tag in filas:
            if self._previas.get(str(iid)) != (valores, tag):
                self.tree.item(str(iid), values=valores, tags=(tag,))
                self._previas[str(iid)] = (valores, tag)


class MapaFrames:
    def __init__(self, padre, f: t.Fuentes):
        self.marco, c, self.det = t.panel(padre, f, "Mapa de frames")
        self.tabla = _Tabla(c, [("frame", "FRAME"), ("rango", "RANGO"), ("proc", "PROCESO"),
                                ("pag", "PÁG."), ("estado", "ESTADO")],
                            [48, 78, 64, 44, 104], alto=8)
        tv = self.tabla.tree
        tv.tag_configure("so", foreground=t.ACENTO_CLARO, background="#1A1214")
        tv.tag_configure("libre", foreground=t.TEXTO_APAGADO)
        for est, color in t.TEXTO_ESTADO.items():
            tv.tag_configure(est, foreground=color)

    def mostrar(self, filas, config):
        self.det.configure(text=f"N={config.frames} · T={config.tamano_frame} · K={config.frames_so}"
                                f" · {config.reemplazo}")
        datos = []
        for fr in filas:
            proc = fr["proceso"]
            if proc == "SO":
                tag, estado, proc_txt = "so", "reservado", "SO"
            elif fr["pagina"] is None:
                tag, estado, proc_txt = "libre", "—", "libre"
            else:
                tag, estado, proc_txt = fr["estado"] or "libre", fr["estado"] or "—", proc
            datos.append((fr["frame"], (fr["frame"], f"{fr['inicio']}–{fr['fin']}", proc_txt,
                                        _guion(fr["pagina"]), estado), tag))
        self.tabla.poner(datos)


class TablaPCB:
    def __init__(self, padre, f: t.Fuentes):
        self.marco, c, self.det = t.panel(padre, f, "Tabla de PCB")
        self.tabla = _Tabla(c, [("pid", "PID"), ("estado", "ESTADO"), ("lleg", "LLEG."),
                                ("raf", "RÁFAGA"), ("rest", "REST."), ("prio", "PRIO."),
                                ("pc", "PC"), ("tabla", "TABLA DE PÁGINAS"), ("esp", "ESPERA"),
                                ("cpu1", "1ª CPU"), ("fin", "FIN")],
                            [50, 104, 50, 60, 50, 50, 40, 150, 60, 60, 80], alto=4)
        tv = self.tabla.tree
        for est, color in t.TEXTO_ESTADO.items():
            tv.tag_configure(est, foreground=color)
        tv.tag_configure("EJECUCION", foreground=t.TEXTO_ESTADO["EJECUCION"], background="#24121A")

    def mostrar(self, filas):
        vivos = sum(1 for p in filas if p["estado"] != "TERMINADO")
        self.det.configure(text=f"{len(filas)} procesos · {vivos} activos")
        datos = []
        for p in filas:
            fin = _guion(p["fin"])
            if p["fin"] is not None and p["causa_fin"] in ("KILL", "DIV_ZERO"):
                fin = f"{p['fin']} ({'KILL' if p['causa_fin'] == 'KILL' else 'ERR'})"
            datos.append((p["pid"], (f"P{p['pid']}", p["estado"], p["llegada"], p["rafaga"],
                                     p["restante"], _guion(p["prioridad"]), p["pc"], p["tabla"],
                                     p["espera"],
                                     _guion(p["primera_ejecucion"]), fin), p["estado"]))
        self.tabla.poner(datos)
