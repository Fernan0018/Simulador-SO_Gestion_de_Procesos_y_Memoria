# Guía de integración en la UI: SJF expropiativo (SRTF)

> **Estado (9 de diciembre de 2026): integrado.** La interfaz ya tiene la casilla *Modo expropiativo (SRTF)* (PR #39), y `Configuracion` tiene el campo `expropiativo` (sección 3.B), así que el modo se guarda en el JSON del escenario (`"expropiativo": true`), se puede usar en `simular.py --algoritmo SRTF` y aparece en la matriz de combinaciones. El caso clásico de la sección 5 está en `escenarios/srtf_clasico.json`; con paginación real (un fallo de página inicial por proceso) da espera promedio 4.25 y 9 cambios de contexto en vez de 3.0 y 5.

Esta guía resume los cambios realizados en el núcleo del simulador para soportar **SJF expropiativo (SRTF — Shortest Remaining Time First)** y detalla qué ajustes hacer en la interfaz gráfica y en la capa de configuración para exponer esta opción al usuario.

---

## 1. Resumen del cambio en el núcleo

Se agregó soporte configurable de expropiación en `SchedulerSJF` manteniendo compatibilidad total con el comportamiento anterior:

- **`SchedulerSJF(log=None, expropiativo: bool = False)`** (`src/processes/schedulers/sjf.py`):
  - Por defecto `expropiativo=False` (SJF no expropiativo clásico).
  - Cuando `expropiativo=True` (SRTF):
    - El criterio de selección es la menor **ráfaga restante de CPU** (`rafaga_restante`), con desempate por orden de llegada (`llegada`) y orden FIFO en cola.
    - Al entrar un proceso a la cola de listos (por llegada `PROCESS_ARRIVAL`, fin de E/S o carga de página `IO_COMPLETE`, o reanudación `CONT`) con una ráfaga restante **estrictamente menor** a la del proceso en CPU, el núcleo (`Sistema.asignar_cpu`) desaloja el proceso actual, lo devuelve a `LISTO` (reencolándolo en el planificador) y despacha al proceso más corto mediante el `Dispatcher`.
    - Ante un empate en `rafaga_restante`, **no** se expropia al proceso en ejecución.
    - En el log transaccional se registran los eventos `SCHED_EXPROPIACION`, `SCHED_ENCOLAR`, `SCHED_SELECCION` (componente `SCHED`, con `expropiativo=True`) y `CAMBIO_CONTEXTO` (componente `DISPATCH`).
- **`construir(..., expropiativo: bool = False)`** (`src/kernel/simulacion.py`):
  - También acepta `expropiativo: bool = False`.
  - Si pasas `scheduler=SchedulerSJF(log=log, expropiativo=True)` ya queda configurado.
  - Alternativamente, puedes pasar `construir(procesos, scheduler=SchedulerSJF(log=log), expropiativo=True)` o `construir(procesos, expropiativo=True)`.

---

## 2. Control a agregar en la UI

En el panel de configuración (`src/ui/vistas/configuracion.py`, clase `PanelConfiguracion`):

- Agregar un **`tk.Checkbutton`** (checkbox) con la etiqueta **"Modo expropiativo (SRTF)"**, enlazado a una variable `tk.BooleanVar(value=False)`.
- **Estado por defecto**: desmarcado (`False`).
- **Visibilidad / habilitación**:
  - Solo debe mostrarse o habilitarse (`state="normal"`) cuando `self.v_algoritmo.get() == "SJF"`.
  - Cuando el algoritmo seleccionado sea `FCFS` o `RR`, debe quedar deshabilitado (`state="disabled"`) — y opcionalmente desmarcado — igual que hoy se hace con `self.spin_quantum` en `_algoritmo_cambiado()`.
- Incluir su valor en `PanelConfiguracion.leer()` (por ejemplo `d["expropiativo"] = self.v_expropiativo.get()`) y cargarlo en `PanelConfiguracion.cargar(...)`.

---

## 3. Ejemplo concreto de código Python (conexión UI → Configuración → Kernel)

### A. En `src/ui/vistas/configuracion.py` (`PanelConfiguracion`)

```python
# 1. En __init__ (junto a self.v_algoritmo):
self.v_expropiativo = tk.BooleanVar(value=False)

# Justo debajo del selector segmentado de Algoritmo:
self.chk_expropiativo = tk.Checkbutton(
    c,
    text="Modo expropiativo (SRTF)",
    variable=self.v_expropiativo,
    font=f.cuerpo,
    bg=t.PANEL,
    fg=t.TEXTO,
    selectcolor=t.FONDO,
    activebackground=t.PANEL,
    activeforeground=t.TEXTO,
    cursor="hand2",
)
self.chk_expropiativo.pack(anchor="w", pady=(0, 10))

# 2. En _algoritmo_cambiado(self):
def _algoritmo_cambiado(self):
    alg = self.v_algoritmo.get()
    rr = alg == "RR"
    sjf = alg == "SJF"
    self.spin_quantum.configure(state="normal" if rr else "disabled")
    if rr and not self.v["quantum"].get().strip():
        self.v["quantum"].set("2")
    self.chk_expropiativo.configure(state="normal" if sjf else "disabled")
    if not sjf:
        self.v_expropiativo.set(False)

# 3. En cargar(self, nombre_escenario, escenario, config):
self.v_expropiativo.set(bool(getattr(config, "expropiativo", False)))

# 4. En leer(self) -> dict:
def leer(self) -> dict:
    d = {k: v.get() for k, v in self.v.items()}
    d["algoritmo"] = self.v_algoritmo.get()
    d["reemplazo"] = self.v_reemplazo.get()
    d["expropiativo"] = self.v_expropiativo.get()
    return d
```

### B. En `src/scenarios/config.py` y `src/ui/controlador.py`

Si la UI arma el planificador a través de `Configuracion` y `crear_scheduler`:

```python
# En src/scenarios/config.py:
@dataclass(frozen=True)
class Configuracion:
    algoritmo: str = "FCFS"
    expropiativo: bool = False          # solo aplica a SJF (en FCFS/RR se fuerza a False)
    quantum: Optional[int] = None
    # ... resto de campos ...

# Dentro de Configuracion.__post_init__:
expropiativo = bool(self.expropiativo) if algoritmo == "SJF" else False
object.__setattr__(self, "expropiativo", expropiativo)

# En crear_scheduler(config, log=None):
def crear_scheduler(config: Configuracion, log=None):
    if config.algoritmo == "FCFS":
        return SchedulerFCFS(log=log)
    if config.algoritmo == "SJF":
        return SchedulerSJF(log=log, expropiativo=config.expropiativo)
    return SchedulerRR(quantum=config.quantum, log=log)
```

Y en `configuracion_desde_formulario` (`src/ui/controlador.py`):

```python
if "expropiativo" in valores:
    cambios["expropiativo"] = bool(valores["expropiativo"])
```

### C. Conexión directa con el núcleo (`construir(...)`)

Si en alguna vista o prueba se invoca directamente al núcleo sin pasar por `Configuracion`:

```python
from kernel.simulacion import construir
from processes.schedulers import SchedulerSJF

es_expropiativo = self.v_expropiativo.get()  # bool desde el Checkbutton
scheduler = SchedulerSJF(log=log, expropiativo=es_expropiativo)
reloj = construir(procesos, scheduler=scheduler, log=log)

# Equivalente usando el parámetro de construir(...):
reloj = construir(procesos, scheduler=SchedulerSJF(log=log), expropiativo=es_expropiativo, log=log)
```

---

## 4. Notas visuales y de métricas para la UI

Al activar **Modo expropiativo (SRTF)** hay tres efectos importantes que conviene tener en cuenta en las vistas:

1. **Diagrama de Gantt / Línea de tiempo (`src/ui/vistas/linea_tiempo.py`)**:
   - Un mismo proceso puede aparecer **fragmentado en múltiples bloques no contiguos** de `EJECUCION` (por ejemplo, `P1` ejecuta en `[0, 2)`, pasa a `LISTO` al ser expropiado y retoma en `[11, 16)`).
   - El `RecolectorMetricas` ya registra cada tick por separado a partir de los eventos `TICK`, por lo que no requiere cambios en el recolector, pero verifica que las etiquetas o tooltips de cada bloque muestren bien los segmentos repetidos del mismo PID.
2. **Contador de cambios de contexto (`src/ui/vistas/metricas.py` y vista de CPU)**:
   - En modo expropiativo el número de `cambios_contexto` del `Dispatcher` aumenta respecto a SJF no expropiativo (en el caso clásico de 4 procesos pasa de **3** a **5** cambios de contexto).
   - En el panel de log aparecerán eventos `SCHED_EXPROPIACION` con prefijo `[SRTF]` seguidos del `CAMBIO_CONTEXTO` correspondiente.
   - Opcionalmente, en la etiqueta de algoritmo de la vista de CPU o barra superior se puede mostrar `SJF (SRTF)` cuando `config.expropiativo` sea `True` para dejar claro el modo activo.
3. **Diferencia entre `Tiempo de Espera` y `Tiempo de Respuesta`**:
   - En SJF no expropiativo (sin bloqueos por E/S ni fallos de página), `Tiempo de Espera` y `Tiempo de Respuesta` suelen coincidir porque el proceso corre de corrido desde su primera ejecución.
   - En **SRTF (expropiativo)** dejan de ser iguales: un proceso puede empezar a ejecutar de inmediato (`respuesta = 0`) pero ser desalojado luego y acumular espera adicional en `LISTO`.
   - Ejemplo (caso clásico): para `P1(llegada=0, ráfaga=7)`, su `primera_ejecucion` es `0` (`respuesta = 0`), pero es expropiado en `t=2` y retoma en `t=11`, terminando en `t=16` con `espera = 9`. Asegúrate de mostrar ambas métricas por separado en la tabla/resumen.

---

## 5. Checklist de verificación en la UI

- [ ] Al seleccionar **FCFS** o **RR**, el checkbox **"Modo expropiativo (SRTF)"** aparece deshabilitado (y desmarcado).
- [ ] Al seleccionar **SJF**, el checkbox se habilita y comienza desmarcado (`False`) por defecto.
- [ ] Al ejecutar SJF con el checkbox **desmarcado**, el comportamiento y las métricas son idénticos al SJF no expropiativo actual.
- [ ] Al cargar el caso clásico `P1(llegada=0, ráfaga=7)`, `P2(2, 4)`, `P3(4, 1)`, `P4(5, 4)` con **SJF + Modo expropiativo (SRTF)** marcado y pulsar **APLICAR Y REINICIAR**:
  - [ ] La línea de tiempo muestra el orden `P1(0-2) → P2(2-4) → P3(4-5) → P2(5-7) → P4(7-11) → P1(11-16)`.
  - [ ] El contador de cambios de contexto marca **5**.
  - [ ] El log muestra eventos `SCHED_EXPROPIACION` en `t=2` (P1) y `t=4` (P2).
  - [ ] Las métricas de `P1` reflejan `Respuesta = 0` y `Espera = 9` (espera promedio global = `3.0`).
- [ ] Al guardar o recargar un escenario (si se persiste `expropiativo` en `Configuracion`), el estado del checkbox se sincroniza correctamente con `PanelConfiguracion.cargar(...)`.
