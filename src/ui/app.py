"""Ventana principal de la interfaz en vivo.

Une el controlador (`ui/controlador.py`) con las vistas (`ui/vistas/`). Un
temporizador de Tkinter (`after`) avanza la simulación de a un tick mientras
está en marcha; después de cada tick se vacían los eventos que llegaron por
`log.subscribe(...)` y se redibujan los paneles.

Atajos: Espacio = iniciar / pausar, Flecha derecha = un paso, Ctrl+R = reiniciar.
"""
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from scenarios import (ConfiguracionInvalida, EscenarioInvalido, cargar_escenario,
                       listar_escenarios)
from ui import tema as t
from ui.controlador import (SimulacionEnVivo, configuracion_desde_formulario, escenario_a_dict,
                            expropiativo_desde_formulario, procesos_desde_formulario)
from ui.vistas.barra import BarraSuperior
from ui.vistas.configuracion import PanelConfiguracion
from ui.vistas.cpu import PanelCPU
from ui.vistas.linea_tiempo import LineaTiempo
from ui.vistas.log import PanelLog
from ui.vistas.metricas import PanelMetricas
from ui.vistas.procesos import DialogoAgregar, DialogoQuitar
from ui.vistas.tablas import MapaFrames, TablaPCB

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_ESCENARIOS = RAIZ / "escenarios"
ESCENARIO_INICIAL = "es_y_senales.json"
VELOCIDAD_INICIAL = 4           # ticks por segundo
NO_ATAJOS = {"Entry", "Spinbox", "TCombobox", "Button", "Radiobutton"}


class App:
    def __init__(self, root: tk.Tk, ruta_escenario: Path):
        self.root = root
        root.title("Simulador SO — Gestión de procesos y memoria")
        root.minsize(1100, 720)
        _maximizar(root)
        self.f = t.Fuentes(root)
        t.configurar_estilos(root, self.f)

        self.rutas = {r.name: r for r in listar_escenarios(CARPETA_ESCENARIOS)}
        ruta_escenario = Path(ruta_escenario)
        self.rutas.setdefault(ruta_escenario.name, ruta_escenario)
        self.nombre = ruta_escenario.name
        self.modificado = False         # se agregaron o quitaron procesos sin guardar
        self.sim = SimulacionEnVivo(cargar_escenario(ruta_escenario))
        self.corriendo = False
        self._job = None
        self.intervalo = 1000 // VELOCIDAD_INICIAL

        self._construir()
        self._atajos()
        self.configuracion.cargar(self.nombre, self.sim.escenario, self.sim.config,
                                 self.sim.expropiativo)
        self.refrescar()

    # --- armado de la ventana ---------------------------------------------------------

    def _construir(self):
        r, f = self.root, self.f
        self.barra = BarraSuperior(r, f, self.iniciar_pausar, self.paso, self.reiniciar,
                                   self._velocidad, VELOCIDAD_INICIAL)
        self.barra.grid(row=0, column=0, sticky="ew")
        r.rowconfigure(1, weight=1)
        r.columnconfigure(0, weight=1)

        cuerpo = tk.Frame(r, bg=t.FONDO)
        cuerpo.grid(row=1, column=0, sticky="nsew", padx=16, pady=16)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        self.configuracion = PanelConfiguracion(cuerpo, f, sorted(self.rutas), self.elegir_escenario,
                                                self.abrir_archivo, self.aplicar, self.agregar_procesos,
                                                self.quitar_proceso, self.guardar_escenario)
        self.configuracion.grid(row=0, column=0, sticky="nsw", padx=(0, 16))

        principal = tk.Frame(cuerpo, bg=t.FONDO)
        principal.grid(row=0, column=1, sticky="nsew")
        principal.columnconfigure(0, weight=1)
        principal.rowconfigure(1, weight=4, minsize=285)    # línea de tiempo
        principal.rowconfigure(2, weight=5, minsize=240)    # tablas y log

        arriba = tk.Frame(principal, bg=t.FONDO)
        arriba.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        arriba.columnconfigure(0, weight=0, minsize=330)
        arriba.columnconfigure(1, weight=1)
        self.cpu = PanelCPU(arriba, f)
        self.cpu.marco.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.metricas = PanelMetricas(arriba, f)
        self.metricas.marco.grid(row=0, column=1, sticky="nsew")

        self.linea = LineaTiempo(principal, f)
        self.linea.marco.grid(row=1, column=0, sticky="nsew", pady=(0, 16))

        abajo = tk.Frame(principal, bg=t.FONDO)
        abajo.grid(row=2, column=0, sticky="nsew")
        abajo.columnconfigure(0, weight=2, minsize=330)
        abajo.columnconfigure(1, weight=5)
        abajo.rowconfigure(0, weight=3)     # tabla de PCB
        abajo.rowconfigure(1, weight=2)     # log
        self.frames = MapaFrames(abajo, f)
        self.frames.marco.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 16))
        self.pcb = TablaPCB(abajo, f)
        self.pcb.marco.grid(row=0, column=1, sticky="nsew", pady=(0, 16))
        self.log = PanelLog(abajo, f)
        self.log.marco.grid(row=1, column=1, sticky="nsew")

    def _atajos(self):
        def si_no_escribe(accion):
            def manejar(e):
                if e.widget.winfo_class() not in NO_ATAJOS:
                    accion()
            return manejar
        self.root.bind("<space>", si_no_escribe(self.iniciar_pausar))
        self.root.bind("<Right>", si_no_escribe(self.paso))
        self.root.bind("<Control-r>", lambda e: self.reiniciar())

    # --- bucle de simulación ----------------------------------------------------------------

    def _velocidad(self, ticks_por_segundo: int):
        self.intervalo = max(1, 1000 // ticks_por_segundo)

    def _programar(self):
        self._cancelar()
        self._job = self.root.after(self.intervalo, self._bucle)

    def _cancelar(self):
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None

    def _bucle(self):
        self._job = None
        if not self.corriendo:
            return
        self.sim.paso()
        if self.sim.finalizada:
            self.corriendo = False
        self.refrescar()
        if self.corriendo:
            self._programar()

    # --- acciones -------------------------------------------------------------------------

    def iniciar_pausar(self):
        if self.sim.finalizada:
            return
        self.corriendo = not self.corriendo
        if self.corriendo:
            self._programar()
        else:
            self._cancelar()
        self._mostrar_barra()

    def pausar(self):
        self.corriendo = False
        self._cancelar()

    def paso(self):
        self.pausar()
        self.sim.paso()
        self.refrescar()

    def reiniciar(self, configuracion=None, escenario=None, expropiativo=None):
        self.pausar()
        self.sim.reiniciar(configuracion, escenario, expropiativo)
        self.log.limpiar()
        self.linea.seguir = True
        self.linea.fila0 = 0
        self.refrescar()

    def aplicar(self):
        valores = self.configuracion.leer()
        try:
            cfg = configuracion_desde_formulario(self.sim.config, valores)
        except ConfiguracionInvalida as e:
            self.configuracion.mostrar_error(str(e))
            return
        self.reiniciar(configuracion=cfg, expropiativo=expropiativo_desde_formulario(valores))
        self.configuracion.cargar(self.nombre, self.sim.escenario, self.sim.config,
                                 self.sim.expropiativo)

    def elegir_escenario(self, nombre: str):
        self._cargar(self.rutas[nombre])

    def abrir_archivo(self):
        ruta = filedialog.askopenfilename(parent=self.root, title="Abrir escenario",
                                          initialdir=str(CARPETA_ESCENARIOS),
                                          filetypes=[("Escenarios JSON", "*.json"), ("Todos", "*")])
        if ruta:
            self._cargar(Path(ruta))

    def _cargar(self, ruta: Path):
        try:
            escenario = cargar_escenario(ruta)
        except (EscenarioInvalido, ConfiguracionInvalida) as e:
            messagebox.showerror("Escenario inválido", str(e), parent=self.root)
            self.configuracion.v_escenario.set(self.nombre)
            return
        self.rutas[ruta.name] = ruta
        self.configuracion.combo.configure(values=sorted(self.rutas))
        self.nombre = ruta.name
        self.modificado = False
        self.reiniciar(escenario=escenario)
        self.configuracion.cargar(self.nombre, self.sim.escenario, self.sim.config,
                                 self.sim.expropiativo)

    # --- procesos del escenario ----------------------------------------------------------

    def _procesos_cambiaron(self, reiniciado: bool):
        self.modificado = True
        if reiniciado:
            self.log.limpiar()
            self.linea.seguir = True
            self.linea.fila0 = 0
        self.configuracion.actualizar_info(self.sim.escenario)
        self.refrescar()

    def agregar_procesos(self):
        self.pausar()
        self._mostrar_barra()
        sim = self.sim
        minimo = sim.reloj.tick if sim.empezada else 0
        if sim.empezada:
            aviso = (f"La simulación va por el tick {sim.tick_actual}: los procesos entran en vivo, "
                     f"sin reiniciar, y deben llegar en el tick {minimo} o después.")
        else:
            aviso = "La simulación todavía no empezó: los procesos se suman al escenario."
        iniciales = {"pid": sim.siguiente_pid(), "cantidad": 1, "llegada": minimo, "separacion": 1,
                     "rafaga": 5, "paginas": 2, "es_tick": "", "es_duracion": ""}

        def agregar(valores):
            try:
                specs = procesos_desde_formulario(valores, [p.pid for p in sim.escenario.procesos], minimo)
                en_vivo = sim.agregar_procesos(specs)
            except EscenarioInvalido as e:
                return str(e)
            self._procesos_cambiaron(reiniciado=not en_vivo)
            return None

        DialogoAgregar(self.root, self.f, iniciales, aviso, agregar)

    def quitar_proceso(self):
        self.pausar()
        self._mostrar_barra()

        def quitar(pid):
            try:
                self.sim.quitar_proceso(pid)
            except EscenarioInvalido as e:
                return str(e)
            self._procesos_cambiaron(reiniciado=True)
            return None

        DialogoQuitar(self.root, self.f, sorted(p.pid for p in self.sim.escenario.procesos), quitar)

    def guardar_escenario(self):
        self.pausar()
        self._mostrar_barra()
        sugerido = Path(self.nombre).stem + ("_modificado" if self.modificado else "") + ".json"
        ruta = filedialog.asksaveasfilename(parent=self.root, title="Guardar escenario",
                                            initialdir=str(CARPETA_ESCENARIOS), initialfile=sugerido,
                                            defaultextension=".json",
                                            filetypes=[("Escenarios JSON", "*.json")])
        if ruta:
            self.guardar_en(Path(ruta))

    def guardar_en(self, ruta: Path):
        datos = escenario_a_dict(self.sim.escenario_actual())
        try:
            ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as e:
            messagebox.showerror("No se pudo guardar", str(e), parent=self.root)
            return
        self.rutas[ruta.name] = ruta
        self.configuracion.combo.configure(values=sorted(self.rutas))
        self.nombre = ruta.name
        self.modificado = False
        self.configuracion.v_escenario.set(self.nombre)
        self._mostrar_barra()
        if self.sim.expropiativo:
            messagebox.showinfo(
                "Escenario guardado",
                "El modo expropiativo (SRTF) no se guarda en el archivo: el formato JSON de los "
                "escenarios todavía no lo admite. Al abrirlo, vuelve a marcarlo.", parent=self.root)

    # --- dibujo ---------------------------------------------------------------------------

    def _estado(self) -> str:
        if self.sim.finalizada:
            return self.sim.razon
        if self.corriendo:
            return "CORRIENDO"
        return "LISTA" if self.sim.tick_actual is None else "PAUSADA"

    def _mostrar_barra(self):
        nombre = self.nombre + (" · modificado" if self.modificado else "")
        self.barra.mostrar(nombre, self._estado(), self.sim.tick_actual,
                           self.corriendo, self.sim.finalizada)

    def refrescar(self):
        sim = self.sim
        self.log.agregar(sim.eventos_nuevos())
        self.cpu.mostrar(sim.cpu(), sim.colas())
        self.metricas.mostrar(sim.metricas(), sim.config.reemplazo, sim.ultimo_cambio_contexto,
                              sim.expropiaciones if sim.expropiativo else None)
        self.linea.mostrar(sim.linea_tiempo())
        self.frames.mostrar(sim.mapa_frames(), sim.config)
        self.pcb.mostrar(sim.filas_pcb())
        self._mostrar_barra()


def _maximizar(root: tk.Tk):
    """Abre la ventana a pantalla completa (sin ocultar la barra del sistema)."""
    ancho, alto = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{min(ancho, 1600)}x{min(alto - 80, 1000)}+0+0")
    try:
        if sys.platform.startswith("win"):
            root.state("zoomed")
        else:
            root.attributes("-zoomed", True)
    except tk.TclError:
        pass


def _nitidez_windows():
    """En Windows con pantallas escaladas, evita que la ventana se vea borrosa."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("-h", "--help"):
        print("Uso: python src/interfaz.py [escenario.json]")
        return 0
    ruta = Path(argv[0]) if argv else CARPETA_ESCENARIOS / ESCENARIO_INICIAL
    if not ruta.exists() and not argv:
        disponibles = listar_escenarios(CARPETA_ESCENARIOS)
        if not disponibles:
            print(f"No hay escenarios .json en {CARPETA_ESCENARIOS}", file=sys.stderr)
            return 1
        ruta = disponibles[0]
    try:
        cargar_escenario(ruta)          # valida antes de abrir la ventana
    except (EscenarioInvalido, ConfiguracionInvalida) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    _nitidez_windows()
    root = tk.Tk()
    App(root, ruta)
    root.mainloop()
    return 0
