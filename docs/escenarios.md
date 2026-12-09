# Escenarios en JSON, métricas y matriz de combinaciones

Este documento describe el módulo de **escenarios y configuración** (`src/scenarios/`), de **métricas y línea de tiempo** (`src/metrics/`) y cómo se genera la **matriz de combinaciones** (`docs/combinaciones.md`). Sigue las secciones 9, 10 y 11 de [arquitectura.md](arquitectura.md).

## 1. Cómo se usa

```
python src/simular.py escenarios/basico.json                       # un escenario con su configuración
python src/simular.py escenarios/es_y_senales.json --log           # además, el log paso a paso
python src/simular.py escenarios/memoria_justa.json --algoritmo RR --quantum 3 --frames 8 --reemplazo LRU
python src/simular.py escenarios/basico.json --exportar salida.json # métricas en JSON
python src/generar_matriz.py                                       # regenera docs/combinaciones.md
```

Opciones de `simular.py` (pisan lo que diga el archivo): `--algoritmo` (`FCFS`, `SJF`, `SRTF`, `RR`; `SRTF` = SJF expropiativo), `--expropiativo` / `--no-expropiativo` (solo SJF), `--quantum`, `--frames`, `--tamano-frame`, `--frames-so`, `--reemplazo`, `--costo-carga`, `--max-ticks`, `--log`, `--sin-linea-tiempo`, `--exportar`.

Desde código:

```python
from scenarios import cargar_escenario, ejecutar_escenario

esc = cargar_escenario("escenarios/memoria_justa.json")
r = ejecutar_escenario(esc, algoritmo="RR", quantum=3, frames=8, reemplazo="LRU")
r.razon                     # TERMINADO | ESTANCADO | LIMITE
r.metricas["globales"]      # métricas globales (dict)
r.metricas["procesos"]      # una fila por proceso
r.linea_tiempo              # estado de cada proceso en cada tick
r.log                       # TransactionLog completo
```

## 2. Formato del escenario

```json
{
  "nombre": "...",
  "descripcion": "...",
  "configuracion": {
    "algoritmo": "RR",
    "quantum": 3,
    "memoria": {"frames": 16, "tamano_frame": 4, "frames_so": 2,
                "reemplazo": "FIFO", "costo_carga": 2},
    "cpus": 1,
    "max_ticks": 10000
  },
  "procesos": [
    {"pid": 1, "llegada": 0, "rafaga": 6, "prioridad": 0, "paginas": 2,
     "eventos_es": [{"tick_cpu": 3, "duracion": 2}],
     "referencias": [0, 1, 0, 1, 0, 1],
     "error": {"tick_cpu": 4}}
  ],
  "senales": [{"tick": 8, "pid": 2, "senal": "STOP"}],
  "matriz": {"algoritmos": ["FCFS", "RR"], "quantums": [2, 4], "frames": [16, 8],
             "reemplazos": ["FIFO", "LRU"]}
}
```

Solo `procesos` es obligatorio. Todo lo demás toma los valores acordados (sección 6 y 10 de `arquitectura.md`).

### Configuración

| Clave | Valores | Por defecto | Nota |
|-------|---------|-------------|------|
| `algoritmo` | `FCFS`, `SJF`, `RR` | `FCFS` | |
| `expropiativo` | `true`, `false` | `false` | Solo SJF: `true` = SRTF (desaloja al proceso en CPU si llega uno con ráfaga restante estrictamente menor). En FCFS y RR se ignora |
| `quantum` | entero >= 1 | `2` en RR | Solo RR; en FCFS y SJF se ignora |
| `memoria.frames` (N) | entero > `frames_so` | `16` | Frames físicos totales |
| `memoria.tamano_frame` (T) | entero >= 1 | `4` | El frame `i` cubre `[i*T, (i+1)*T - 1]` |
| `memoria.frames_so` (K) | entero >= 0 | `2` | Siempre ocupados por `SO` |
| `memoria.reemplazo` | `FIFO`, `LRU` | `FIFO` | |
| `memoria.costo_carga` | entero >= 1 | `2` | Ticks que el proceso queda BLOQUEADO por cada fallo |
| `cpus` | `1` | `1` | Por ahora solo una CPU (decisión del grupo) |
| `max_ticks` | entero >= 1 | `10000` | Tope de seguridad; si se alcanza, el resultado es `LIMITE` |

### Procesos

| Clave | Obligatoria | Descripción |
|-------|-------------|-------------|
| `pid` | sí | Entero >= 1, único |
| `llegada` | sí | Tick de llegada (>= 0) |
| `rafaga` | sí | Ticks de CPU que necesita (>= 1) |
| `prioridad` | no | Entero, menor = más importante (`0 > 1`). Al ingresar a la cola de listos se asigna automáticamente según el orden de ingreso (`0, 1, 2...`) y se utiliza como criterio de desempate en SJF no expropiativo |
| `paginas` | no | Cantidad de páginas (>= 1, por defecto 1) |
| `eventos_es` | no | Lista de `{"tick_cpu": n, "duracion": d}` (o `[n, d]`). El proceso pide E/S al completar `n` ticks de CPU, con `1 <= n < rafaga`; no puede haber dos en el mismo `n` |
| `referencias` | no | Página que usa en cada tick de CPU (valores `0 .. paginas-1`). Si el proceso consume más ticks que referencias, la secuencia se repite. Sin `referencias`: recorre sus páginas en ciclo (0, 1, ..., 0, 1, ...) |
| `error` | no | `{"tick_cpu": n}` con `1 <= n <= rafaga`: al completar `n` ticks de CPU ejecuta una instrucción inválida y se levanta `DIV_ZERO` (el proceso pasa a TERMINADO y se libera su memoria). Si coincide con el fin de ráfaga, una E/S o el quantum, el error gana |

### Señales

`{"tick": t, "pid": p, "senal": "KILL" | "STOP" | "CONT"}`. Se levantan como interrupción `SIGNAL` en el instante `t` (`reloj.programar`). Las reglas de cada señal son las de la sección 5.2 de `arquitectura.md`; una señal que no aplica (por ejemplo `KILL` a un proceso aún NUEVO) queda en el log como `INT_IGNORADA`.

### Matriz (opcional)

Rejilla propia del escenario para `generar_matriz.py`: `algoritmos`, `quantums` (para RR), `frames` y `reemplazos`. En `algoritmos` se puede usar `SRTF` (SJF expropiativo). Lo que falte usa la rejilla por defecto: FCFS, SJF, SRTF y RR con quantum 2 y 4; la N del escenario; FIFO y LRU.

### Validación

El cargador rechaza con un mensaje que indica la ruta exacta del problema (por ejemplo `basico.json.procesos[1].referencias[3]: debe ser <= 1 (recibido: 5)`):

- claves desconocidas (un typo no se ignora en silencio; las claves que empiezan con `_` se ignoran y sirven de comentario),
- PID repetido o menor que 1, rafaga/páginas/llegada fuera de rango,
- E/S fuera de `[1, rafaga-1]` o repetida, referencias fuera de `[0, paginas-1]`, error fuera de `[1, rafaga]`,
- señales a procesos que no existen o con una señal desconocida,
- configuración imposible (algoritmo o reemplazo desconocido, `frames_so >= frames`, `cpus != 1`, etc.),
- JSON mal formado (indica línea y columna).

## 3. Escenarios incluidos (`escenarios/`)

| Archivo | Para qué sirve |
|---------|----------------|
| `basico.json` | 4 procesos de CPU pura y memoria amplia: comparar FCFS, SJF y RR sin ruido |
| `es_y_senales.json` | E/S, `STOP`, `CONT` y `KILL` (es el escenario de `demo_reloj.py`) |
| `error_div_cero.json` | Un proceso termina por `DIV_ZERO`; su memoria se libera |
| `memoria_justa.json` | Presión de memoria con referencias propias: fallos, reemplazos, FIFO vs LRU |
| `belady.json` | 1 proceso con 12 referencias: FIFO empeora de 9 a 10 fallos al pasar de N=5 a N=6; LRU mejora de 10 a 8 |
| `srtf_clasico.json` | Caso clásico de SJF expropiativo (SRTF): P3 desaloja a P1 y luego a P2. Con SRTF, espera promedio 4.25 y 9 cambios de contexto (2 expropiaciones); con SJF normal, 6.25 y 6 |

## 4. Métricas (`src/metrics/`)

El `RecolectorMetricas` se suscribe al log (`log.subscribe`) y cuenta en vivo; el resto sale de los PCB. También puede reconstruirse desde un log terminado con `RecolectorMetricas.desde_log(log)`.

**Por proceso**

| Métrica | Definición |
|---------|------------|
| Espera | Ticks acumulados en LISTO (`pcb.espera`) |
| Retorno | `fin - llegada` |
| Respuesta | `primera_ejecucion - llegada` (primer despacho a la CPU) |
| Fallos | Fallos de página del proceso |
| Terminó por | `PROCESS_END`, `KILL` o `DIV_ZERO` (vacío si no terminó) |

**Globales**

| Métrica | Definición |
|---------|------------|
| Tiempo total | Último `fin` (o el tick final si algún proceso no terminó) |
| Promedios | Espera sobre todos los procesos; retorno sobre los que terminaron; respuesta sobre los que llegaron a ejecutarse (incluye los terminados por `KILL` o `DIV_ZERO`) |
| Uso de CPU | Ticks de CPU útiles / tiempo total |
| Ticks perdidos | Ticks con un proceso en la CPU que no avanzó por un fallo de página (siempre igual al número de fallos ocurridos con el proceso en CPU) |
| Ticks ociosos | Ticks sin ningún proceso en la CPU |
| Rendimiento | Procesos completados (`PROCESS_END`) / tiempo total |
| Cambios de contexto | `dispatcher.cambios_contexto` |
| Fallos de página y reemplazos | Conteo desde el log (`PAGE_FAULT` encolados y `REEMPLAZO_PAGINA`) |
| Interrupciones | Atendidas, por tipo |

Se cumple siempre: **útiles + perdidos + ociosos = tiempo total** (hay un test que lo comprueba en todos los escenarios).

**Línea de tiempo.** `RecolectorMetricas.linea_tiempo()` devuelve el estado de cada proceso en cada tick (`ticks`, `pids`, `cpu`, `estados`, `interrupciones`), construido solo con la foto `TICK` y las `INT_ATENDIDA` del log; también puede reconstruirse desde un log terminado con `RecolectorMetricas.desde_log(log)`. `formatear_linea_tiempo` la dibuja en texto; la interfaz usa los mismos datos.

## 5. Matriz de combinaciones

`python src/generar_matriz.py` corre todas las combinaciones **algoritmo x quantum x memoria (N) x reemplazo** de cada escenario y escribe [combinaciones.md](combinaciones.md): una tabla por escenario con espera, retorno, respuesta, uso de CPU, cambios de contexto, fallos y reemplazos, más observaciones calculadas de los propios resultados. Las observaciones nunca se escriben a mano: así no pueden contradecir la tabla.

Para que el documento no quede desactualizado hay un test (`tests/test_matriz.py`) que falla si `docs/combinaciones.md` no coincide con lo que generan hoy los escenarios. Si cambias un escenario o un algoritmo, vuelve a ejecutar el generador y sube el archivo.

## 6. Cambios hechos en módulos compartidos

Para soportar los escenarios fue necesario tocar el núcleo de forma mínima y compatible hacia atrás (los tests anteriores pasan sin cambios):

- `PCB` (`processes/pcb.py`): dos campos opcionales, `referencias` (lista vacía por defecto) y `error_en` (`None` por defecto).
- `Sistema.pagina_de` (`kernel/sistema.py`): usa `pcb.referencias` si existe; si no, mantiene la regla cíclica. Es el punto que `arquitectura.md` §3.1 ya dejaba preparado.
- `Reloj._trabajar_cpu` (`kernel/clock.py`): si `pcb.error_en` coincide con los ticks consumidos, levanta `DIV_ZERO`.
- `Configuracion` (`scenarios/config.py`): campo `expropiativo` (solo SJF) para SRTF; `crear_scheduler` lo pasa a `SchedulerSJF` y `crear_memoria` pasa `costo_carga` a la memoria (plazo de las páginas en tránsito).
