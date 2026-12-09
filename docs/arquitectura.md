# Arquitectura del simulador de SO

> Decisiones acordadas por el grupo (noviembre 2026). Los valores de este documento quedan fijos; cualquier cambio posterior se hace por Pull Request. Última actualización: 9 de diciembre de 2026 (SRTF, prioridad por ingreso a listos, páginas en tránsito e interfaz terminada).

## 1. Objetivo y requisitos del profesor

Emular un sistema operativo en dos niveles, **gestión de procesos** y **gestión de memoria**, aplicando los algoritmos vistos en clase y mostrando cada paso **en tiempo real** (no solo el resultado final). Conceptos que deben verse: estados, scheduler, dispatcher, interrupciones, PCB, cambios de contexto, frames.

Requisitos que condicionan el diseño:

- Algoritmos de planificación: **FCFS, SJF y Round Robin** (además implementamos SJF expropiativo, **SRTF**).
- Memoria con **paginación**: lista de frames con registro inicial, registro final, proceso (o `SO` si no hay proceso) y estado de ese proceso.
- Línea de tiempo con todos los procesos, sus estados y cómo cada interrupción encaja en el tiempo.
- Mostrar cada PCB y el total de cambios de contexto; mostrar métricas.
- Cada interrupción se muestra con su **tipo** (división entre cero, E/S, etc.).
- Todo configurable y explicable: el grupo debe dominar qué cambia en cada combinación de configuración.
- Entrega con documento de **cómo correr el programa** y **manual de uso**.
- Opcional: varios procesadores.

## 2. Estructura del proyecto

```
src/
  kernel/       interrupts.py, transaction_log.py, clock.py (reloj), handlers.py (manejadores),
                sistema.py (estado compartido), simulacion.py (construir),
                stubs.py (módulos provisionales hasta que existan los reales)
  processes/    pcb.py, dispatcher.py, schedulers/ (base.py, fcfs.py, sjf.py, rr.py)
  memory/       memory.py (paginación, mapa de frames, páginas en tránsito), reemplazo.py (FIFO, LRU)
  metrics/      cálculo de métricas y línea de tiempo desde los eventos
  scenarios/    configuración, carga y validación de escenarios JSON, ejecutor y matriz
  ui/           interfaz en vivo (Tkinter): controlador.py, app.py, tema.py y vistas/ (un archivo por panel)
  interfaz.py   abre la interfaz en vivo
  simular.py    corre un escenario JSON por consola
  generar_matriz.py  genera docs/combinaciones.md
  demo_reloj.py demo del núcleo de punta a punta por consola
escenarios/     escenarios de ejemplo en JSON
docs/           arquitectura, contratos, escenarios, matriz, guía de SRTF y manual de uso (md y PDF)
notebooks/      cuaderno para Google Colab
tests/          pruebas
```

## 3. Flujo general

1. El **reloj** avanza un `tick` a la vez.
2. Los módulos (CPU simulada, E/S, memoria, escenario) **levantan interrupciones** con `raise_int(tick, tipo, **payload)`.
3. El `InterruptController` las guarda en una cola con prioridad y las atiende con `dispatch_all(tick)`, llamando al **manejador** de cada tipo.
4. Cada manejador ejecuta el algoritmo correspondiente y **registra cada paso en el log estructurado**.
5. La **UI y las métricas se suscriben al log** y se actualizan en vivo con cada evento.

Manejadores: `handler(tick, **payload)`. Registro: `controller.register(IntType.TIMER, handler)`.

### 3.1 El reloj genera los eventos

El **reloj** (`kernel/clock.py`) es el dueño del tiempo y levanta las interrupciones del sistema: `PROCESS_ARRIVAL`, `IO_REQUEST`, `IO_COMPLETE` (incluye la carga de páginas), `PROCESS_END` y `TIMER`. El scheduler solo decide quién usa la CPU. `PAGE_FAULT` la levanta la memoria dentro de `acceder()`; `SIGNAL` viene del escenario (`reloj.programar(tick, tipo, **payload)`) y `DIV_ZERO` también: o programado con `reloj.programar`, o por la instrucción de error de un proceso (`pcb.error_en`, ver 5.1), que el reloj levanta al completar ese tick de CPU.

**Modelo de tiempo.** `avanzar()` procesa el instante `t` y deja la CPU trabajando durante [t, t+1). Los efectos de ese trabajo (fin de ráfaga, pedido de E/S, fin de quantum, fallo de página) quedan con tiempo `t+1` y se atienden al inicio del siguiente avance. Por eso un proceso que llega en 0 con ráfaga 3 tiene `fin = 3`.

**Orden dentro de un avance:**

1. Se levantan las llegadas del instante (`PROCESS_ARRIVAL`).
2. Se levantan las interrupciones programadas por el escenario (señales, `DIV_ZERO`).
3. Cuenta regresiva de las E/S y cargas de página en curso; al llegar a 0 se levanta `IO_COMPLETE`.
4. `dispatch_all(t)` atiende todo lo pendiente por prioridad.
5. Si la CPU está libre: `scheduler.siguiente()` y `dispatcher.despachar(...)`. Si está ocupada y el scheduler es expropiativo (SRTF), `Sistema.asignar_cpu` le pregunta `debe_expropiar(en_cpu)`: si hay un listo con ráfaga restante estrictamente menor, el proceso en CPU vuelve a LISTO (`causa="EXPROPIACION"`, evento `SCHED_EXPROPIACION`) y se despacha al más corto.
6. Se registra el evento `TICK` y se suma 1 a `espera` de cada proceso LISTO.
7. La CPU ejecuta un tick: consulta la memoria (`acceder`); si hay fallo, el tick se pierde; si no, baja `rafaga_restante` y levanta `PROCESS_END`, `IO_REQUEST` o `TIMER` según corresponda (en ese orden de preferencia).

**Duración de una E/S.** Si una E/S de `d` ticks se atiende en el instante `t0`, `IO_COMPLETE` se atiende en `t0 + d`. Lo mismo vale para la carga de una página (`d` = costo de carga).

**Referencias de página.** Si el escenario define `referencias` para el proceso, en cada tick de CPU usa `referencias[consumido % len(referencias)]`. Si no, regla por defecto: la página `consumido % paginas` (recorre sus páginas en ciclo). Está aislada en `Sistema.pagina_de()`.

`ejecutar()` devuelve `TERMINADO` cuando todos los procesos terminaron, `ESTANCADO` cuando nada puede volver a cambiar (por ejemplo, solo quedan procesos SUSPENDIDOS) y `LIMITE` al llegar al máximo de ticks.

## 4. Interrupciones

Número menor = mayor prioridad (prioridades acordadas por el grupo). Si llega una interrupción sin manejador registrado, queda en el log como `INT_SIN_MANEJADOR`.

| Tipo | Nombre mostrado | Origen | Efecto principal |
|------|-----------------|--------|------------------|
| `DIV_ZERO` (1) | División entre cero | Escenario (error del proceso en ejecución) | El proceso pasa a TERMINADO |
| `PAGE_FAULT` (2) | Fallo de página | Memoria | El proceso pasa a BLOQUEADO mientras se carga la página |
| `IO_COMPLETE` (3) | Fin de E/S | Reloj (termina la espera de E/S o de la carga de página) | El proceso pasa de BLOQUEADO a LISTO (si está SUSPENDIDO, sigue suspendido; ver 5.2) |
| `IO_REQUEST` (4) | Solicitud de E/S | Reloj (el proceso llegó al tick de CPU de su `eventos_es`) | El proceso pasa a BLOQUEADO |
| `PROCESS_END` (5) | Fin de proceso | Reloj (la ráfaga restante llegó a 0) | El proceso pasa a TERMINADO y se libera su memoria |
| `TIMER` (6) | Fin de quantum | Reloj | Round Robin expulsa al proceso (EJECUCION a LISTO) |
| `PROCESS_ARRIVAL` (7) | Llegada de proceso | Reloj (llega el tick de llegada del escenario) | NUEVO a LISTO y se reevalúa el scheduler |
| `SIGNAL` (8) | Señal | Usuario / escenario (`reloj.programar`) | `KILL`, `STOP`, `CONT` |

## 5. Procesos

### 5.1 PCB

| Campo | Descripción |
|-------|-------------|
| `pid` | Identificador único |
| `estado` | Ver 5.2 |
| `prioridad` | Entero (menor = más importante, `0 > 1`). Al ingresar a la cola de listos se asigna secuencialmente según el orden de ingreso (`0, 1, 2...`) y se usa para desempatar en SJF no expropiativo |
| `llegada` | Tick de llegada |
| `rafaga_cpu` / `rafaga_restante` | CPU total y pendiente |
| `eventos_es` | Lista de (tick de CPU en que pide E/S, duración) |
| `paginas` | Cantidad de páginas que usa |
| `tabla_paginas` | Página a frame (o ausente) |
| `primera_ejecucion` | Tick en que corrió por primera vez (tiempo de respuesta) |
| `fin` | Tick en que terminó |
| `espera` | Tiempo acumulado en LISTO |
| `espera_es` | `True` mientras el proceso aguarda una E/S o la carga de una página; permite decidir, al recibir `CONT`, si vuelve a BLOQUEADO o a LISTO |
| `pc` | Contador de programa (ticks/instrucciones ejecutadas), guardado y restaurado por el dispatcher |
| `registros` | Registros de CPU guardados en el último cambio de contexto |
| `referencias` | Secuencia de páginas que usa el proceso, una por tick de CPU (la define el escenario; vacía = recorre sus páginas en ciclo) |
| `error_en` | Tick de CPU en que el proceso ejecuta una instrucción inválida y se levanta `DIV_ZERO` (`None` = sin error) |

### 5.2 Estados y transiciones

| Transición | Causa |
|------------|-------|
| NUEVO a LISTO | `PROCESS_ARRIVAL` |
| LISTO a EJECUCION | Dispatcher (elegido por el scheduler) |
| EJECUCION a LISTO | `TIMER` (RR) o expropiación |
| EJECUCION a BLOQUEADO | `IO_REQUEST` o `PAGE_FAULT` |
| BLOQUEADO a LISTO | `IO_COMPLETE` |
| EJECUCION a TERMINADO | `PROCESS_END` o `DIV_ZERO` |
| LISTO, EJECUCION o BLOQUEADO a SUSPENDIDO | `SIGNAL STOP` |
| SUSPENDIDO a LISTO | `SIGNAL CONT` (la E/S ya terminó o no había E/S pendiente) |
| SUSPENDIDO a BLOQUEADO | `SIGNAL CONT` (la E/S aún está pendiente) |
| LISTO, EJECUCION, BLOQUEADO o SUSPENDIDO a TERMINADO | `SIGNAL KILL` |

El estado SUSPENDIDO queda incluido (acordado) para las señales `STOP` / `CONT`. Reglas de las señales, como en un sistema operativo real:

- **`KILL`** puede llegar en cualquier estado que no sea NUEVO ni TERMINADO. Al matar un proceso se libera su memoria y se descarta cualquier `IO_COMPLETE` o `PROCESS_END` que tuviera pendiente.
- **`STOP`** sobre un proceso BLOQUEADO lo pasa a SUSPENDIDO, pero su E/S sigue pendiente (`espera_es = True`).
- Si el `IO_COMPLETE` llega estando el proceso SUSPENDIDO, **no lo reanuda**: solo marca la E/S como terminada (evento `ES_COMPLETADA_SUSPENDIDO`) y el proceso sigue suspendido hasta recibir `CONT`.
- Una transición que no esté en esta tabla lanza `TransicionInvalida` y no modifica el PCB ni el log.

### 5.3 Scheduler y dispatcher (roles separados)

- **Scheduler** (`src/processes/schedulers/`): *decide* qué proceso sigue y solo administra la cola de LISTOS (no cambia estados ni toca la CPU). Todos los algoritmos heredan de la clase abstracta `Scheduler` (`base.py`), con interfaz común:
  - `agregar(pcb, tick=None, motivo=None)`: encola un proceso en estado LISTO.
  - `siguiente(tick=None)`: selecciona, saca y devuelve el próximo proceso a ejecutar, o `None` si la cola está vacía.
  - `quitar(pid)`: retira un proceso de la cola por PID (lo usan `KILL` y `STOP`).
  - `listos()`: devuelve la cola en el orden en que `siguiente()` los elegiría, sin modificarla (usado por el evento `TICK` y la interfaz).
  - `quantum`: `None` si el algoritmo no usa quantum; entero positivo en Round Robin (el reloj levanta `TIMER` al agotarse).
  - Integración con el log del núcleo: `vincular_log(log)` y `fijar_tick(tick)` permiten registrar `SCHED_ENCOLAR`, `SCHED_SELECCION` y `SCHED_EXPROPIACION`.
- **Dispatcher** (`src/processes/dispatcher.py`): *ejecuta* el cambio de contexto decidido por el scheduler mediante `despachar(tick, saliente, entrante)`. Mantiene el contexto activo de la CPU (`ContextoCPU`: `pid`, `pc`, `registros` y `tabla_paginas`), guarda el contexto del saliente en su PCB (`guardar_contexto`, también llamado por `Sistema.liberar_cpu()`), carga el del entrante (`cargar_contexto`) pasándolo de LISTO a EJECUCION (`causa="dispatcher"`), **mantiene el contador acumulativo `cambios_contexto`** (expuesto también vía `metricas()`) y registra el evento `CAMBIO_CONTEXTO` (componente `DISPATCH`) en el log transaccional cuando `saliente` existe y es distinto de `entrante`.

Las firmas completas y las reglas de cada módulo están en [contratos.md](contratos.md).

Algoritmos implementados (`src/processes/schedulers/`):

- **FCFS** (`SchedulerFCFS`, `fcfs.py`): no expropiativo, cola FIFO estricta por orden de llegada a la cola de listos (`quantum=None`). Es el planificador por defecto en `kernel/simulacion.py`.
- **SJF** (`SchedulerSJF`, `sjf.py`): elige el proceso con menor `rafaga_restante` (`quantum=None`). Tiene dos modos:
  - **No expropiativo** (`expropiativo=False`, por defecto): el proceso en CPU sigue hasta bloquearse o terminar. Desempata por `pcb.prioridad`, que el scheduler asigna al encolar según el orden de ingreso a la cola de listos (`0, 1, 2...`; menor = entró antes).
  - **Expropiativo, SRTF** (`expropiativo=True`): si entra a LISTO un proceso con `rafaga_restante` estrictamente menor que la del proceso en CPU, este se expropia (ver 3.1, paso 5). A igual ráfaga restante no se expropia; desempata por llegada y orden FIFO.
  - Se elige con `Configuracion(algoritmo="SJF", expropiativo=True)` (clave `"expropiativo": true` en el JSON), con la casilla *Modo expropiativo (SRTF)* de la interfaz o con `simular.py --algoritmo SRTF`. Ver [guia_ui_sjf_expropiativo.md](guia_ui_sjf_expropiativo.md).
- **Round Robin** (`SchedulerRR`, `rr.py`): cola FIFO con `quantum` entero positivo configurable (por defecto `2`). Al consumirse el quantum, el reloj levanta `TIMER` y el manejador reencola el proceso al final mediante `al_expirar_quantum(...)`.

## 6. Memoria (paginación)

Parámetros configurables (valores por defecto acordados; todos se pueden cambiar desde la configuración):

- `N` = 16 frames y tamaño de página/frame `T` = 4.
- `K` = 2 frames reservados para el SO (siempre ocupados por `SO`).
- Algoritmo de reemplazo: FIFO y LRU.
- Costo de carga de página = 2 ticks: el proceso queda BLOQUEADO y la carga termina con `IO_COMPLETE`.

El frame `i` ocupa las direcciones `[i*T, (i+1)*T - 1]`. El **mapa de frames** se muestra siempre así:

| Frame | Inicio | Fin | Proceso | Página | Estado del proceso |
|-------|--------|-----|---------|--------|--------------------|
| 0 | 0 | T-1 | SO | - | - |
| 4 | 4T | 5T-1 | P2 | 3 | EJECUCION |
| 5 | 5T | 6T-1 | SO (libre) | - | - |

API del gestor de memoria:

```python
acceder(tick, pid, pagina)   # True si la página está cargada; si no, asigna frame (reemplazando si hace falta), levanta PAGE_FAULT y devuelve False
liberar(tick, pid)           # libera los frames del proceso (se llama al terminar)
mapa_frames()                # lista de filas como la tabla anterior
```

La memoria se crea con `Memoria(log, ic, procesos)` (`procesos` es el diccionario `pid -> PCB`). La memoria **no cambia el estado de los procesos ni cuenta el tiempo de carga**: ante un `PAGE_FAULT` el manejador del núcleo pasa el proceso a BLOQUEADO y el reloj levanta `IO_COMPLETE` a los `costo de carga` ticks.

**Páginas en tránsito (bloqueo de frames).** La página que se asigna en un fallo queda protegida frente a los *demás* procesos hasta que su dueño la usa por primera vez (como el *lock bit* de un SO real). Sin esto, con pocos frames y varios procesos, cada proceso le quitaba la página al anterior antes de que la usara y la simulación no terminaba nunca (thrashing sin salida, llegaba a `LIMITE`). Reglas:

- Si todos los frames de usuario tienen páginas protegidas, el proceso que falla no recibe frame: se registra `SIN_FRAME`, queda BLOQUEADO el tiempo de una carga y vuelve a intentar.
- La protección no cuenta si el dueño está SUSPENDIDO (un `STOP` sin `CONT` no debe retener frames) ni si lleva más de `costo_carga + 2 × procesos + 2` ticks sin usarla (así un proceso largo que SJF o SRTF nunca elige no bloquea a los demás).
- Con memoria suficiente nada cambia: solo actúa cuando hay que reemplazar.

## 7. Log estructurado

Cada paso es un `Evento` con: `n`, `tick`, `componente`, `mensaje`, `evento` (tipo), `pid`, `antes`, `despues` y `datos`. La línea de texto se genera a partir del evento: `[#007 t=012] SCHED  P3 pasa de EJECUCION a LISTO`.

Tipos de evento (lista inicial; se puede ampliar por Pull Request si hace falta): `INT_ENCOLADA`, `INT_ATENDIDA`, `INT_SIN_MANEJADOR`, `INT_IGNORADA`, `INT_DESCARTADA`, `CAMBIO_ESTADO`, `ES_COMPLETADA_SUSPENDIDO`, `SCHED_ENCOLAR`, `SCHED_SELECCION`, `SCHED_EXPROPIACION`, `CAMBIO_CONTEXTO`, `TICK`, `FRAME_ASIGNADO`, `FRAME_LIBERADO`, `REEMPLAZO_PAGINA`, `SIN_FRAME`.

`TICK` es una foto que deja el reloj en cada tick (`pid` = proceso en CPU, o `None`; `datos`: `listos`, en el orden de la cola del scheduler, y `bloqueados` y `suspendidos`, por pid) y es la base de la línea de tiempo. `INT_IGNORADA` se registra cuando llega una interrupción que ya no aplica (por ejemplo un `TIMER` de un proceso que ya no está en la CPU); `INT_DESCARTADA`, cuando `KILL` retira interrupciones pendientes de un proceso.

Nadie usa `print` directamente: todo pasa por `TransactionLog.log`. La UI y las métricas usan `log.subscribe(callback)` para recibir los eventos en vivo.

## 8. Interfaz en vivo

Vistas obligatorias, actualizadas en tiempo real:

1. **Mapa de frames** (tabla de la sección 6).
2. **Línea de tiempo** con todos los procesos, su estado en cada tick y las interrupciones marcadas con su tipo.
3. **Tabla de PCB** de todos los procesos.
4. **Métricas** y contador de cambios de contexto.
5. **Log** paso a paso.

Controles: elegir escenario, algoritmo (con la casilla *Modo expropiativo (SRTF)* para SJF), quantum, costo de carga, `N`, `T`, `K` y reemplazo; iniciar, pausar, paso a paso, reiniciar y velocidad; agregar procesos en vivo, quitarlos y guardar el escenario en JSON. La línea de tiempo marca las expropiaciones de SRTF y la tabla de PCB muestra la prioridad por ingreso a listos. Tecnología: **Tkinter** (acordado).

Implementación (`src/ui/`): `controlador.py` (`SimulacionEnVivo`) arma la simulación con las mismas piezas que `ejecutar_escenario` y la avanza de a un tick con `paso()`, sin depender de Tkinter (se prueba sin pantalla y da exactamente los mismos resultados que correr el escenario entero). `app.py` es la ventana y `vistas/` tiene un archivo por panel. Cómo se usa: [manual_de_uso.md](manual_de_uso.md).

## 9. Métricas

Por proceso: tiempo de espera, de retorno y de respuesta. Globales: promedios, uso de CPU, rendimiento (procesos por unidad de tiempo), cambios de contexto, fallos de página. Implementadas en `src/metrics/`; las definiciones exactas están en [escenarios.md](escenarios.md).

## 10. Configuración y escenarios

Parámetros: algoritmo de planificación (y `expropiativo` para SJF), quantum, `N`, `T`, `K`, reemplazo, costo de carga de página y número de CPUs (1, acordado por ahora; la CPU debe ser un objeto para poder sumar más sin reescribir). Escenario: lista de procesos (`pid`, llegada, ráfaga, prioridad, páginas, eventos de E/S, instrucción de error opcional) y señales programadas. Formato: **JSON** (acordado). Implementado en `src/scenarios/`; el formato completo y las validaciones están en [escenarios.md](escenarios.md).

## 11. Matriz de pruebas

`docs/combinaciones.md` se **genera** con `python src/generar_matriz.py` (no se edita a mano): para cada combinación (algoritmo —FCFS, SJF, SRTF, RR— x quantum x memoria x reemplazo x escenario) anotar qué cambia en tiempos, estados, fallos de página y cambios de contexto. Cada integrante debe poder explicarla.

## 12. Entregables

- `README.md` con cómo instalar y ejecutar paso a paso. **Hecho.**
- Manual de uso (documento adjunto): [manual_de_uso.md](manual_de_uso.md) y su [PDF](manual/manual_de_uso.pdf). **Hecho.**
- Programa que corra con una sola instrucción documentada: `python src/interfaz.py`. **Hecho.**

## 13. Convenciones de trabajo

- Una rama por tarea: `feature/N-descripcion`, `fix/...`, `docs/...`.
- Commits con prefijo `feat:`, `fix:`, `docs:`, `chore:`.
- Pull Request pequeño con revisión de otro integrante y `Closes #N` en la descripción.
- Antes de empezar: `git checkout main` y `git pull origin main`.

## 14. Decisiones tomadas

- [x] Prioridades de las interrupciones: las de la sección 4
- [x] SJF no expropiativo por defecto; SRTF (SJF expropiativo) implementado como opción (`expropiativo`)
- [x] Desempate de SJF no expropiativo: prioridad por orden de ingreso a la cola de listos
- [x] Páginas en tránsito protegidas hasta su primer uso, con plazo (evita el thrashing sin salida)
- [x] `N` = 16, `T` = 4, `K` = 2 y costo de carga de página = 2 ticks
- [x] Reemplazo de páginas: FIFO y LRU
- [x] Estado SUSPENDIDO para STOP/CONT
- [x] Formato de escenarios: JSON
- [x] Tecnología de la UI: Tkinter
- [x] Varios procesadores: no por ahora (opcional, la CPU queda como objeto)
- [x] El reloj genera todos los eventos del sistema (llegadas, E/S, fin de proceso, `TIMER`); el scheduler solo decide quién usa la CPU
- [x] Firmas de scheduler, dispatcher y memoria en [contratos.md](contratos.md)
