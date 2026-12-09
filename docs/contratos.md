# Contratos entre módulos

Este documento define cómo se conectan el **núcleo** (reloj y manejadores, de Fernando) con el **scheduler y el dispatcher** (Percy) y con la **memoria** (Angel). Si cumples estas firmas, tu módulo funciona con el resto sin tocar el núcleo. `src/kernel/stubs.py` trae versiones básicas de cada módulo como ejemplo y para probar mientras tanto.

## 1. Reglas generales

- Todo se registra con `TransactionLog.log(...)`. Nadie usa `print`.
- El estado de un proceso cambia **solo** con `pcb.cambiar_estado(tick, nuevo, log, causa)`, que valida la transición (ver 5.2 de `arquitectura.md`).
- Cada módulo toca solo lo suyo: el scheduler, la cola de listos; el dispatcher, el paso de LISTO a EJECUCION y el contador de cambios de contexto; la memoria, los frames. Los demás cambios de estado los hace el núcleo.
- Los módulos pueden **leer** estos campos del PCB: `pid`, `estado`, `prioridad`, `llegada`, `rafaga_cpu`, `rafaga_restante`, `paginas`, `tabla_paginas`, `pc` y `registros` (el dispatcher además actualiza `pc` y `registros` al guardar el contexto del proceso saliente).
- Cada módulo se prueba en solitario con sus propios tests, y de punta a punta con `construir(...)` (ver sección 5).

## 2. Scheduler (Percy)

Decide qué proceso sigue. Solo administra la cola de LISTOS. Implementado en `src/processes/schedulers/` mediante la clase base abstracta `Scheduler` (`base.py`) y los planificadores `SchedulerFCFS` (`fcfs.py`), `SchedulerSJF` (`sjf.py`) y `SchedulerRR` (`rr.py`).

| Miembro | Descripción |
|---------|-------------|
| `quantum` | `None` si el algoritmo no usa quantum (`SchedulerFCFS`, `SchedulerSJF`). Un entero positivo en `SchedulerRR`: el reloj levanta `TIMER` cuando el proceso consume ese número de ticks seguidos |
| `agregar(pcb)` | Mete un proceso que **ya está en LISTO** en la cola (admite opcionalmente `tick` y `motivo` para el log) |
| `siguiente()` | **Saca** y devuelve el próximo proceso a ejecutar, o `None` si no hay |
| `quitar(pid)` | Retira un proceso de la cola. Si no está, no hace nada |
| `listos()` | Lista de los procesos en la cola, **en el orden en que `siguiente()` los elegiría** (el primero es el próximo). No modifica la cola |

Para trazabilidad en el log, la clase base `Scheduler` ofrece también `vincular_log(log)` (llamado por `Sistema` si el scheduler no recibió `log`) y `fijar_tick(tick)` (actualizado por el reloj y los manejadores), registrando `SCHED_ENCOLAR` y `SCHED_SELECCION`. En Round Robin, el manejador de `TIMER` invoca `al_expirar_quantum(pcb, tick=tick)` (si existe), que registra `SCHED_EXPROPIACION` y reencola el proceso al final.

Cuándo llama el núcleo a `agregar`: al llegar un proceso (NUEVO a LISTO), al terminar una E/S o una carga de página (BLOQUEADO a LISTO), al expirar el quantum (EJECUCION a LISTO, vía `al_expirar_quantum` en RR) y con `CONT` cuando el proceso vuelve a LISTO. Llama a `quitar` con `KILL` y `STOP` sobre un proceso LISTO.

Criterios por algoritmo implementado:

- **FCFS** (`SchedulerFCFS`): orden FIFO estricto de llegada a la cola (`quantum=None`).
- **SJF** (`SchedulerSJF`): el de menor `rafaga_restante` (`quantum=None`); en modo no expropiativo (`expropiativo=False`) desempata por menor `pcb.prioridad` (asignada automáticamente según el orden de ingreso a la cola de listos: `0, 1, 2...` con `0 > 1`). En modo expropiativo (`expropiativo=True`, SRTF) desaloja al proceso en CPU si entra uno con `rafaga_restante` estrictamente menor.
- **Round Robin** (`SchedulerRR(quantum=...)`): cola FIFO con `quantum` entero positivo configurable (por defecto `2`). El reloj reinicia el quantum cada vez que un proceso toma la CPU y levanta `TIMER` al agotarse.

`listos()` la usan el log (evento `TICK`) y la interfaz para mostrar la cola de listos tal como está. En FCFS y Round Robin es el orden de la cola; en SJF, el orden de menor a mayor `rafaga_restante` (con el mismo desempate FIFO de `siguiente()`).

El scheduler **no cambia estados** ni toca la CPU.

## 3. Dispatcher (Percy)

Ejecuta el cambio de contexto que decidió el scheduler. Implementado en `src/processes/dispatcher.py` (`Dispatcher` y `ContextoCPU`).

| Miembro | Descripción |
|---------|-------------|
| `cambios_contexto` | Contador acumulativo total de cambios de contexto |
| `contexto_activo` | `ContextoCPU` (`pid`, `pc`, `registros`, `tabla_paginas`) cargado actualmente en la CPU, o `None` |
| `despachar(tick, saliente, entrante)` | Guarda el contexto del saliente, registra el cambio si corresponde y carga a `entrante` en la CPU |
| `guardar_contexto(pcb)` | Guarda `pc` y `registros` desde `contexto_activo` en el PCB del proceso saliente (también lo invoca `Sistema.liberar_cpu()`) |
| `cargar_contexto(pcb)` | Crea `ContextoCPU` a partir del PCB del proceso entrante y lo deja activo en la CPU |
| `metricas()` / `reiniciar_contador()` | Consultan el resumen de métricas del dispatcher o reinician `cambios_contexto` |

`despachar` realiza los siguientes pasos:

1. Valida que `entrante` no sea `None` y que pueda pasar a `EJECUCION` (sin alterar el contador ni loguear si la transición es inválida).
2. Si existe `saliente`, guarda su contexto en su PCB con `guardar_contexto(saliente)` y, si aún estaba en `EJECUCION` (expropiación directa), lo pasa a `LISTO` (`causa="dispatcher"`).
3. Si `saliente` existe y es distinto de `entrante`, incrementa el contador acumulativo `cambios_contexto` y registra `evento="CAMBIO_CONTEXTO"` (componente `"DISPATCH"`, `pid=entrante.pid` y en `datos`: `saliente`, `entrante`, `pc_saliente`, `pc_entrante` y `total`).
4. Pasa a `entrante` de `LISTO` a `EJECUCION` (`entrante.cambiar_estado(tick, Estado.EJECUCION, log, causa="dispatcher")`) y carga su contexto en la CPU con `cargar_contexto(entrante)`.

`saliente` es el último proceso que tuvo la CPU. Puede ser `None` (primer despacho), estar ya TERMINADO, o ser el mismo `entrante` (Round Robin con un solo proceso listo). El cambio de contexto se cuenta únicamente cuando `saliente` existe y es distinto de `entrante` (el primer despacho o el re-despacho del mismo proceso no incrementan el contador).

El núcleo lo llama cuando la CPU queda libre, después de atender las interrupciones del tick.

## 4. Memoria (Angel)

Paginación con mapa de frames y reemplazo FIFO / LRU. Se crea con `Memoria(log, ic, procesos)`: el log, el controlador de interrupciones (para levantar `PAGE_FAULT`) y el diccionario `pid -> PCB` (los mismos objetos que usa el núcleo, para leer `paginas` y `estado` y mantener `tabla_paginas`).

| Miembro | Descripción |
|---------|-------------|
| `acceder(tick, pid, pagina) -> bool` | Un proceso usa una página |
| `liberar(tick, pid)` | Libera todos los frames del proceso |
| `mapa_frames() -> list[dict]` | Filas del mapa de frames |

**`acceder`**: el reloj lo llama una vez por cada tick de CPU del proceso en ejecución.

- Si la página **está cargada**: actualiza lo que necesite (por ejemplo, el orden de LRU) y devuelve `True`.
- Si **no está**: asigna un frame (uno libre o una víctima según FIFO / LRU), registra `FRAME_ASIGNADO` (y `REEMPLAZO_PAGINA` si desalojó otra), actualiza `tabla_paginas`, levanta la interrupción con exactamente este formato y devuelve `False`:

  ```python
  self.ic.raise_int(tick, IntType.PAGE_FAULT, pid=pid, pagina=pagina)
  ```

- Cuando el proceso vuelve a la CPU después de la carga, su acceso a esa página debe dar `True`. Para garantizarlo, la página asignada queda **protegida frente a los demás procesos** hasta que su dueño la usa (salvo que el dueño esté SUSPENDIDO o que pase el plazo `plazo_bloqueo()` = `costo_carga + 2 × procesos + 2` ticks). Si todos los frames están protegidos, `acceder` registra `SIN_FRAME`, levanta igual `PAGE_FAULT` sin asignar frame y devuelve `False`: el proceso espera una carga y reintenta. Ver arquitectura.md §6.
- `Memoria(..., costo_carga=2)`: recibe el costo de carga para calcular ese plazo (`scenarios.config.crear_memoria` lo pasa).

**Lo que NO hace la memoria**: no cambia el estado del proceso y no cuenta el tiempo de carga. Ante `PAGE_FAULT`, el núcleo pasa el proceso a BLOQUEADO y el reloj levanta `IO_COMPLETE` a los 2 ticks (costo de carga configurable).

**`liberar`**: el núcleo lo llama cuando el proceso termina (`PROCESS_END`), por `DIV_ZERO` o por `KILL`. Registra `FRAME_LIBERADO`. Debe poder llamarse dos veces seguidas sin problema.

**`mapa_frames`**: una fila por frame, con estas claves (siguen la tabla de la sección 6 de `arquitectura.md`):

| Clave | Valor |
|-------|-------|
| `frame` | Número de frame |
| `inicio`, `fin` | `i*T` y `(i+1)*T - 1` |
| `proceso` | `"SO"` (reservado), `"SO (libre)"` o `"P<pid>"` |
| `pagina` | Número de página, o `None` |
| `estado` | `Estado.value` del proceso dueño, o `None` |

**Qué página usa cada tick**: si el escenario define `referencias` para el proceso, `Sistema.pagina_de()` usa esa secuencia (en ciclo); si no, la página `consumido % paginas` (recorre las páginas del proceso en ciclo). Para probar con la secuencia de 13 referencias de las diapositivas, llama a `acceder` directamente en un test, sin el reloj.

## 5. Cómo conectar y probar tu módulo

```python
from kernel.simulacion import construir
from kernel.transaction_log import TransactionLog
from processes.dispatcher import Dispatcher
from processes.pcb import PCB
from processes.schedulers import SchedulerRR  # o SchedulerFCFS, SchedulerSJF

procesos = [PCB(pid=1, llegada=0, rafaga_cpu=5, paginas=2),
            PCB(pid=2, llegada=1, rafaga_cpu=3, paginas=2)]

log = TransactionLog()
reloj = construir(procesos,
                  scheduler=SchedulerRR(quantum=3, log=log),
                  dispatcher=Dispatcher(log),
                  crear_memoria=MiMemoria,              # Angel: MiMemoria(log, ic, procesos)
                  costo_carga=2,
                  log=log)
print(reloj.ejecutar())   # TERMINADO, ESTANCADO o LIMITE
```

- Por defecto, `construir(...)` usa `SchedulerFCFS(log=log)`, `Dispatcher(log)` y `MemoriaSinFallos` (stub en `kernel/stubs.py`): puedes probar solo tu parte.
- `python src/demo_reloj.py` corre un escenario completo por consola.
- Para tests de punta a punta y unitarios, mira `tests/test_clock.py`, `tests/test_dispatcher.py` y `tests/test_schedulers.py` (usan `construir(..., echo=False)`).

## 6. Eventos de log por módulo

| Módulo | Eventos |
|--------|---------|
| Núcleo | `INT_ENCOLADA`, `INT_ATENDIDA`, `INT_SIN_MANEJADOR`, `INT_IGNORADA`, `INT_DESCARTADA`, `CAMBIO_ESTADO`, `ES_COMPLETADA_SUSPENDIDO`, `TICK` |
| Scheduler | `SCHED_ENCOLAR`, `SCHED_SELECCION`, `SCHED_EXPROPIACION` |
| Dispatcher | `CAMBIO_CONTEXTO` |
| Memoria | `FRAME_ASIGNADO`, `FRAME_LIBERADO`, `REEMPLAZO_PAGINA`, `SIN_FRAME` |

Si necesitas cambiar una firma de este documento, se hace por Pull Request y se avisa al grupo, porque el núcleo y los demás módulos dependen de ella.
