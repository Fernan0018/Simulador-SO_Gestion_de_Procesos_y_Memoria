# Matriz de combinaciones

> **Documento generado automáticamente** con `python src/generar_matriz.py`. No se edita a mano: cualquier cambio en los escenarios o en los algoritmos se refleja volviendo a generarlo. Los números salen de correr el simulador real.

## 1. Qué se combina

Para cada escenario (carpeta `escenarios/`) se corre **algoritmo x quantum x memoria (N frames) x reemplazo**. Parámetros fijos: T = 4, K = 2 frames del SO, costo de carga de página = 2 ticks, 1 CPU. Cada fila es una simulación completa.

Columnas: *Estados L/B/S* = ticks totales (suma de procesos) en LISTO / BLOQUEADO / SUSPENDIDO; *Espera* = ticks en LISTO; *Retorno* = fin - llegada; *Respuesta* = primera ejecución - llegada (promedios); *Uso CPU* = ticks útiles / tiempo total; *Fallos* = fallos de página; *Reempl.* = páginas desalojadas; *Fin* = tick de fin de cada proceso (`KILL` = terminado por señal, `ERR` = terminado por `DIV_ZERO`). Debajo de cada tabla está desplegada la línea de tiempo (estado de cada proceso en cada tick) de cada combinación.

## 2. Qué cambia con cada parámetro

| Parámetro | Qué cambia | Qué no cambia |
|-----------|------------|---------------|
| **Algoritmo** (FCFS, SJF, SRTF, RR) | El orden en que los procesos toman la CPU: cambian espera, retorno, respuesta, el orden de los estados en la línea de tiempo y los cambios de contexto. SJF elige la menor ráfaga restante (en teoría minimiza la espera promedio); SRTF es SJF expropiativo: si llega uno más corto, desaloja al que está en CPU (más cambios de contexto, mejor respuesta); RR reparte la CPU por turnos y mejora la respuesta. | La cantidad de CPU útil: la suma de las ráfagas es la misma. |
| **Quantum** (solo RR) | Cada cuántos ticks se expulsa al proceso (`TIMER`). Quantum chico: más cambios de contexto y mejor respuesta. Quantum grande: se parece a FCFS. | FCFS, SJF y SRTF no usan quantum, por eso en sus filas la columna aparece como `-`. |
| **Memoria N** (frames) | Con pocos frames de usuario (N - K) hay que reemplazar páginas: aumentan los fallos de página. Cada fallo bloquea al proceso `costo_carga` ticks y pierde un tick de CPU, así que sube el tiempo total y baja el uso de CPU. | Si todas las páginas caben, aumentar N no cambia nada. |
| **Reemplazo** (FIFO, LRU) | Qué página sale cuando no hay frames libres. LRU aprovecha la localidad de las referencias, pero no siempre gana: con referencias cíclicas más largas que los frames disponibles puede fallar más que FIFO. FIFO puede incluso empeorar al agregar frames (anomalía de Belady). | Sin reemplazos (memoria suficiente) FIFO y LRU dan exactamente lo mismo. |
| **Escenario** | Llegadas, ráfagas, E/S (la CPU pasa a otro proceso mientras uno espera), señales (`STOP`, `CONT`, `KILL`), error `DIV_ZERO` y referencias de página. | - |

Cada fallo de página cuesta lo mismo para todos los algoritmos (`costo_carga` = 2 ticks, un tick de CPU perdido), pero el algoritmo decide quién usa la CPU mientras el proceso espera su página.

## 3. Resultados por escenario

### Básico: 4 procesos sin E/S

Cuatro procesos de CPU pura con ráfagas distintas y memoria amplia. Sirve para comparar FCFS, SJF y Round Robin sin ruido de E/S ni reemplazos.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 8 | 2 | - | - |
| P2 | 1 | 4 | 2 | - | - |
| P3 | 2 | 9 | 2 | - | - |
| P4 | 3 | 5 | 2 | - | - |

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 16 | FIFO | TERMINADO | 34 | 11.75 | 24.25 | 0.50 | 76.5% | 11 | 47/16/0 | 8 | 0 | P1=17 P2=22 P3=30 P4=34 |
| FCFS | - | 16 | LRU | TERMINADO | 34 | 11.75 | 24.25 | 0.50 | 76.5% | 11 | 47/16/0 | 8 | 0 | P1=17 P2=22 P3=30 P4=34 |
| SJF | - | 16 | FIFO | TERMINADO | 34 | 7.50 | 20.00 | 0.00 | 76.5% | 11 | 30/16/0 | 8 | 0 | P1=26 P2=11 P3=34 P4=15 |
| SJF | - | 16 | LRU | TERMINADO | 34 | 7.50 | 20.00 | 0.00 | 76.5% | 11 | 30/16/0 | 8 | 0 | P1=26 P2=11 P3=34 P4=15 |
| SRTF | - | 16 | FIFO | TERMINADO | 34 | 7.50 | 20.00 | 0.00 | 76.5% | 11 | 30/16/0 | 8 | 0 | P1=26 P2=11 P3=34 P4=15 |
| SRTF | - | 16 | LRU | TERMINADO | 34 | 7.50 | 20.00 | 0.00 | 76.5% | 11 | 30/16/0 | 8 | 0 | P1=26 P2=11 P3=34 P4=15 |
| RR | 2 | 16 | FIFO | TERMINADO | 34 | 15.50 | 28.00 | 0.50 | 76.5% | 19 | 62/16/0 | 8 | 0 | P1=32 P2=23 P3=34 P4=29 |
| RR | 2 | 16 | LRU | TERMINADO | 34 | 15.50 | 28.00 | 0.50 | 76.5% | 19 | 62/16/0 | 8 | 0 | P1=32 P2=23 P3=34 P4=29 |
| RR | 4 | 16 | FIFO | TERMINADO | 34 | 13.25 | 25.75 | 0.50 | 76.5% | 13 | 53/16/0 | 8 | 0 | P1=26 P2=19 P3=34 P4=30 |
| RR | 4 | 16 | LRU | TERMINADO | 34 | 13.25 | 25.75 | 0.50 | 76.5% | 13 | 53/16/0 | 8 | 0 | P1=26 P2=19 P3=34 P4=30 |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEEEEEEE..................
  P2        -EBBLLEEBBLLLLLLLLLEEE.............
  P3        --EBBLLLEEBBLLLLLLLLLLEEEEEEEE.....
  P4        ---LLEBBLLLLLLLLLEEBBLLLLLLLLLEEEE.
  CPU       1231142233111111144222333333334444_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3
  t= 17: PROCESS_END P1
  t= 19: PAGE_FAULT P4
  t= 21: IO_COMPLETE P4
  t= 22: PROCESS_END P2
  t= 30: PROCESS_END P3
  t= 34: PROCESS_END P4
```

**FCFS, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEEEEEEE..................
  P2        -EBBLLEEBBLLLLLLLLLEEE.............
  P3        --EBBLLLEEBBLLLLLLLLLLEEEEEEEE.....
  P4        ---LLEBBLLLLLLLLLEEBBLLLLLLLLLEEEE.
  CPU       1231142233111111144222333333334444_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3
  t= 17: PROCESS_END P1
  t= 19: PAGE_FAULT P4
  t= 21: IO_COMPLETE P4
  t= 22: PROCESS_END P2
  t= 30: PROCESS_END P3
  t= 34: PROCESS_END P4
```

**SJF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBLLLLLLLLLLLLEEBBEEEEEEE.........
  P2        -EBBEEBBEEE........................
  P3        --EBBLLLLLLLLLLLLEEBBLLLLLEEEEEEEE.
  P4        ---EBBEEBBLEEEE....................
  CPU       1234224422244441133111111133333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: PAGE_FAULT P4, IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2, IO_COMPLETE P4
  t=  8: PAGE_FAULT P4, IO_COMPLETE P2
  t= 10: IO_COMPLETE P4
  t= 11: PROCESS_END P2
  t= 15: PROCESS_END P4
  t= 17: PAGE_FAULT P1
  t= 19: PAGE_FAULT P3, IO_COMPLETE P1
  t= 21: IO_COMPLETE P3
  t= 26: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**SJF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBLLLLLLLLLLLLEEBBEEEEEEE.........
  P2        -EBBEEBBEEE........................
  P3        --EBBLLLLLLLLLLLLEEBBLLLLLEEEEEEEE.
  P4        ---EBBEEBBLEEEE....................
  CPU       1234224422244441133111111133333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: PAGE_FAULT P4, IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2, IO_COMPLETE P4
  t=  8: PAGE_FAULT P4, IO_COMPLETE P2
  t= 10: IO_COMPLETE P4
  t= 11: PROCESS_END P2
  t= 15: PROCESS_END P4
  t= 17: PAGE_FAULT P1
  t= 19: PAGE_FAULT P3, IO_COMPLETE P1
  t= 21: IO_COMPLETE P3
  t= 26: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**SRTF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBLLLLLLLLLLLLEEBBEEEEEEE.........
  P2        -EBBEEBBEEE........................
  P3        --EBBLLLLLLLLLLLLEEBBLLLLLEEEEEEEE.
  P4        ---EBBEEBBLEEEE....................
  CPU       1234224422244441133111111133333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: PAGE_FAULT P4, IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2, IO_COMPLETE P4
  t=  8: PAGE_FAULT P4, IO_COMPLETE P2
  t= 10: IO_COMPLETE P4
  t= 11: PROCESS_END P2
  t= 15: PROCESS_END P4
  t= 17: PAGE_FAULT P1
  t= 19: PAGE_FAULT P3, IO_COMPLETE P1
  t= 21: IO_COMPLETE P3
  t= 26: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**SRTF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBLLLLLLLLLLLLEEBBEEEEEEE.........
  P2        -EBBEEBBEEE........................
  P3        --EBBLLLLLLLLLLLLEEBBLLLLLEEEEEEEE.
  P4        ---EBBEEBBLEEEE....................
  CPU       1234224422244441133111111133333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: PAGE_FAULT P4, IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2, IO_COMPLETE P4
  t=  8: PAGE_FAULT P4, IO_COMPLETE P2
  t= 10: IO_COMPLETE P4
  t= 11: PROCESS_END P2
  t= 15: PROCESS_END P4
  t= 17: PAGE_FAULT P1
  t= 19: PAGE_FAULT P3, IO_COMPLETE P1
  t= 21: IO_COMPLETE P3
  t= 26: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**RR q=2, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEELLLLLLEELLLLLEELLLLE...
  P2        -EBBLLEEBBLLLLEELLLLLLE............
  P3        --EBBLLLEEBBLLLLEELLLLLEELLLLEELEE.
  P4        ---LLEBBLLLLEEBBLLLLEELLLLLEE......
  CPU       1231142233114422331144233114433133_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3, TIMER P1
  t= 14: PAGE_FAULT P4
  t= 16: IO_COMPLETE P4, TIMER P2
  t= 18: TIMER P3
  t= 20: TIMER P1
  t= 22: TIMER P4
  t= 23: PROCESS_END P2
  t= 25: TIMER P3
  t= 27: TIMER P1
  t= 29: PROCESS_END P4
  t= 31: TIMER P3
  t= 32: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**RR q=2, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEELLLLLLEELLLLLEELLLLE...
  P2        -EBBLLEEBBLLLLEELLLLLLE............
  P3        --EBBLLLEEBBLLLLEELLLLLEELLLLEELEE.
  P4        ---LLEBBLLLLEEBBLLLLEELLLLLEE......
  CPU       1231142233114422331144233114433133_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3, TIMER P1
  t= 14: PAGE_FAULT P4
  t= 16: IO_COMPLETE P4, TIMER P2
  t= 18: TIMER P3
  t= 20: TIMER P1
  t= 22: TIMER P4
  t= 23: PROCESS_END P2
  t= 25: TIMER P3
  t= 27: TIMER P1
  t= 29: PROCESS_END P4
  t= 31: TIMER P3
  t= 32: PROCESS_END P1
  t= 34: PROCESS_END P3
```

**RR q=4, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEEEELLLLLLLLLEEE.........
  P2        -EBBLLEEBBLLLLLLEEE................
  P3        --EBBLLLEEBBLLLLLLLEEEELLLLLLLEEEE.
  P4        ---LLEBBLLLLLLEEBBLLLLLLLLEEEE.....
  CPU       1231142233111144222333311144443333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3
  t= 14: TIMER P1
  t= 16: PAGE_FAULT P4
  t= 18: IO_COMPLETE P4
  t= 19: PROCESS_END P2
  t= 23: TIMER P3
  t= 26: PROCESS_END P1
  t= 30: PROCESS_END P4
  t= 34: PROCESS_END P3
```

**RR q=4, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234
  P1        EBBEEBBLLLEEEELLLLLLLLLEEE.........
  P2        -EBBLLEEBBLLLLLLEEE................
  P3        --EBBLLLEEBBLLLLLLLEEEELLLLLLLEEEE.
  P4        ---LLEBBLLLLLLEEBBLLLLLLLLEEEE.....
  CPU       1231142233111144222333311144443333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1, PROCESS_ARRIVAL P4
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  6: PAGE_FAULT P4
  t=  7: IO_COMPLETE P1
  t=  8: PAGE_FAULT P2, IO_COMPLETE P4
  t= 10: PAGE_FAULT P3, IO_COMPLETE P2
  t= 12: IO_COMPLETE P3
  t= 14: TIMER P1
  t= 16: PAGE_FAULT P4
  t= 18: IO_COMPLETE P4
  t= 19: PROCESS_END P2
  t= 23: TIMER P3
  t= 26: PROCESS_END P1
  t= 30: PROCESS_END P4
  t= 34: PROCESS_END P3
```

</details>

**Qué cambió en este escenario**

- **Planificación** (N=16, FIFO): la menor espera promedio es de SJF (7.5) y la mayor de RR q=2 (15.5).
- **Cambios de contexto** (N=16, FIFO): FCFS = 11, SJF = 11, SRTF = 11, RR q=2 = 19, RR q=4 = 13.
- **Reemplazo**: FIFO y LRU dan los mismos fallos y tiempos en todas las combinaciones (no hay presión de memoria suficiente para que la política importe).

### Anomalía de Belady (1 proceso, 12 referencias)

Un proceso con la secuencia 0,1,2,3,0,1,4,0,1,2,3,4. Con FIFO, pasar de 3 a 4 frames de usuario (N=5 a N=6, con K=2) aumenta los fallos de página de 9 a 10. Con LRU disminuyen de 10 a 8.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 12 | 5 | - | refs: 0,1,2,3,0,1,4,0,1,2,3,4 |

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 5 | FIFO | TERMINADO | 39 | 0.00 | 39.00 | 0.00 | 30.8% | 0 | 0/18/0 | 9 | 6 | P1=39 |
| FCFS | - | 5 | LRU | TERMINADO | 42 | 0.00 | 42.00 | 0.00 | 28.6% | 0 | 0/20/0 | 10 | 7 | P1=42 |
| FCFS | - | 6 | FIFO | TERMINADO | 42 | 0.00 | 42.00 | 0.00 | 28.6% | 0 | 0/20/0 | 10 | 6 | P1=42 |
| FCFS | - | 6 | LRU | TERMINADO | 36 | 0.00 | 36.00 | 0.00 | 33.3% | 0 | 0/16/0 | 8 | 4 | P1=36 |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=5, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456789
  P1        EBBEEBBEEBBEEBBEEBBEEBBEEBBEEEEBBEEBBEE.
  CPU       1__11__11__11__11__11__11__1111__11__11_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  3: IO_COMPLETE P1
  t=  5: PAGE_FAULT P1
  t=  7: IO_COMPLETE P1
  t=  9: PAGE_FAULT P1
  t= 11: IO_COMPLETE P1
  t= 13: PAGE_FAULT P1
  t= 15: IO_COMPLETE P1
  t= 17: PAGE_FAULT P1
  t= 19: IO_COMPLETE P1
  t= 21: PAGE_FAULT P1
  t= 23: IO_COMPLETE P1
  t= 25: PAGE_FAULT P1
  t= 27: IO_COMPLETE P1
  t= 31: PAGE_FAULT P1
  t= 33: IO_COMPLETE P1
  t= 35: PAGE_FAULT P1
  t= 37: IO_COMPLETE P1
  t= 39: PROCESS_END P1
```

**FCFS, N=5, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456789012
  P1        EBBEEBBEEBBEEBBEEBBEEBBEEBBEEEEBBEEBBEEBBE.
  CPU       1__11__11__11__11__11__11__1111__11__11__1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  3: IO_COMPLETE P1
  t=  5: PAGE_FAULT P1
  t=  7: IO_COMPLETE P1
  t=  9: PAGE_FAULT P1
  t= 11: IO_COMPLETE P1
  t= 13: PAGE_FAULT P1
  t= 15: IO_COMPLETE P1
  t= 17: PAGE_FAULT P1
  t= 19: IO_COMPLETE P1
  t= 21: PAGE_FAULT P1
  t= 23: IO_COMPLETE P1
  t= 25: PAGE_FAULT P1
  t= 27: IO_COMPLETE P1
  t= 31: PAGE_FAULT P1
  t= 33: IO_COMPLETE P1
  t= 35: PAGE_FAULT P1
  t= 37: IO_COMPLETE P1
  t= 39: PAGE_FAULT P1
  t= 41: IO_COMPLETE P1
  t= 42: PROCESS_END P1
```

**FCFS, N=6, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456789012
  P1        EBBEEBBEEBBEEBBEEEEBBEEBBEEBBEEBBEEBBEEBBE.
  CPU       1__11__11__11__1111__11__11__11__11__11__1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  3: IO_COMPLETE P1
  t=  5: PAGE_FAULT P1
  t=  7: IO_COMPLETE P1
  t=  9: PAGE_FAULT P1
  t= 11: IO_COMPLETE P1
  t= 13: PAGE_FAULT P1
  t= 15: IO_COMPLETE P1
  t= 19: PAGE_FAULT P1
  t= 21: IO_COMPLETE P1
  t= 23: PAGE_FAULT P1
  t= 25: IO_COMPLETE P1
  t= 27: PAGE_FAULT P1
  t= 29: IO_COMPLETE P1
  t= 31: PAGE_FAULT P1
  t= 33: IO_COMPLETE P1
  t= 35: PAGE_FAULT P1
  t= 37: IO_COMPLETE P1
  t= 39: PAGE_FAULT P1
  t= 41: IO_COMPLETE P1
  t= 42: PROCESS_END P1
```

**FCFS, N=6, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456
  P1        EBBEEBBEEBBEEBBEEEEBBEEEEBBEEBBEEBBE.
  CPU       1__11__11__11__1111__1111__11__11__1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  3: IO_COMPLETE P1
  t=  5: PAGE_FAULT P1
  t=  7: IO_COMPLETE P1
  t=  9: PAGE_FAULT P1
  t= 11: IO_COMPLETE P1
  t= 13: PAGE_FAULT P1
  t= 15: IO_COMPLETE P1
  t= 19: PAGE_FAULT P1
  t= 21: IO_COMPLETE P1
  t= 25: PAGE_FAULT P1
  t= 27: IO_COMPLETE P1
  t= 29: PAGE_FAULT P1
  t= 31: IO_COMPLETE P1
  t= 33: PAGE_FAULT P1
  t= 35: IO_COMPLETE P1
  t= 36: PROCESS_END P1
```

</details>

**Qué cambió en este escenario**

- **Memoria** (FCFS, FIFO): N=6 -> 10 fallos, 6 reemplazos, tiempo total 42; N=5 -> 9 fallos, 6 reemplazos, tiempo total 39.
- **Reemplazo** (FIFO vs LRU): N=5, FCFS: FIFO 9 fallos / t=39 vs LRU 10 fallos / t=42; N=6, FCFS: FIFO 10 fallos / t=42 vs LRU 8 fallos / t=36.

### Error de división entre cero

P2 ejecuta una instrucción inválida en su 3.er tick de CPU y es terminado por DIV_ZERO; su memoria se libera y los demás procesos siguen.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 5 | 2 | (2, 3) | - |
| P2 | 1 | 6 | 2 | - | DIV_ZERO en tick CPU 3 |
| P3 | 2 | 4 | 1 | - | - |

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 16 | FIFO | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=18 P2=14 ERR P3=11 |
| FCFS | - | 16 | LRU | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=18 P2=14 ERR P3=11 |
| SJF | - | 16 | FIFO | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=16 P2=18 ERR P3=9 |
| SJF | - | 16 | LRU | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=16 P2=18 ERR P3=9 |
| SRTF | - | 16 | FIFO | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=16 P2=18 ERR P3=9 |
| SRTF | - | 16 | LRU | TERMINADO | 18 | 3.33 | 13.33 | 0.00 | 66.7% | 8 | 10/13/0 | 5 | 0 | P1=16 P2=18 ERR P3=9 |
| RR | 2 | 16 | FIFO | TERMINADO | 17 | 3.33 | 13.33 | 0.00 | 70.6% | 9 | 10/13/0 | 5 | 0 | P1=17 P2=12 ERR P3=14 |
| RR | 2 | 16 | LRU | TERMINADO | 17 | 3.33 | 13.33 | 0.00 | 70.6% | 9 | 10/13/0 | 5 | 0 | P1=17 P2=12 ERR P3=14 |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLLLEBBBEEE.
  P2        -EBBLEEBBLLLEE.....
  P3        --EBBLLEEEE........
  CPU       12311223333122_111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: IO_COMPLETE P2
  t= 11: PROCESS_END P3
  t= 12: IO_REQUEST P1
  t= 14: DIV_ZERO P2
  t= 15: IO_COMPLETE P1
  t= 18: PROCESS_END P1
```

**FCFS, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLLLEBBBEEE.
  P2        -EBBLEEBBLLLEE.....
  P3        --EBBLLEEEE........
  CPU       12311223333122_111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: IO_COMPLETE P2
  t= 11: PROCESS_END P3
  t= 12: IO_REQUEST P1
  t= 14: DIV_ZERO P2
  t= 15: IO_COMPLETE P1
  t= 18: PROCESS_END P1
```

**SJF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLEBBBEEE...
  P2        -EBBLLLLLLEEBBLLEE.
  P3        --EBBEEEE..........
  CPU       123113333122_11122_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: IO_COMPLETE P1
  t=  9: PROCESS_END P3
  t= 10: IO_REQUEST P1
  t= 12: PAGE_FAULT P2
  t= 13: IO_COMPLETE P1
  t= 14: IO_COMPLETE P2
  t= 16: PROCESS_END P1
  t= 18: DIV_ZERO P2
```

**SJF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLEBBBEEE...
  P2        -EBBLLLLLLEEBBLLEE.
  P3        --EBBEEEE..........
  CPU       123113333122_11122_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: IO_COMPLETE P1
  t=  9: PROCESS_END P3
  t= 10: IO_REQUEST P1
  t= 12: PAGE_FAULT P2
  t= 13: IO_COMPLETE P1
  t= 14: IO_COMPLETE P2
  t= 16: PROCESS_END P1
  t= 18: DIV_ZERO P2
```

**SRTF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLEBBBEEE...
  P2        -EBBLLLLLLEEBBLLEE.
  P3        --EBBEEEE..........
  CPU       123113333122_11122_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: IO_COMPLETE P1
  t=  9: PROCESS_END P3
  t= 10: IO_REQUEST P1
  t= 12: PAGE_FAULT P2
  t= 13: IO_COMPLETE P1
  t= 14: IO_COMPLETE P2
  t= 16: PROCESS_END P1
  t= 18: DIV_ZERO P2
```

**SRTF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBLLEBBBEEE...
  P2        -EBBLLLLLLEEBBLLEE.
  P3        --EBBEEEE..........
  CPU       123113333122_11122_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: IO_COMPLETE P1
  t=  9: PROCESS_END P3
  t= 10: IO_REQUEST P1
  t= 12: PAGE_FAULT P2
  t= 13: IO_COMPLETE P1
  t= 14: IO_COMPLETE P2
  t= 16: PROCESS_END P1
  t= 18: DIV_ZERO P2
```

**RR q=2, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567
  P1        EBBEEBBLLEBBBLEEE.
  P2        -EBBLEEBBLEE......
  P3        --EBBLLEELLLEE....
  CPU       12311223312233111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: IO_COMPLETE P2, TIMER P3
  t= 10: IO_REQUEST P1
  t= 12: DIV_ZERO P2
  t= 13: IO_COMPLETE P1
  t= 14: PROCESS_END P3
  t= 16: TIMER P1
  t= 17: PROCESS_END P1
```

**RR q=2, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567
  P1        EBBEEBBLLEBBBLEEE.
  P2        -EBBLEEBBLEE......
  P3        --EBBLLEELLLEE....
  CPU       12311223312233111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: IO_COMPLETE P2, TIMER P3
  t= 10: IO_REQUEST P1
  t= 12: DIV_ZERO P2
  t= 13: IO_COMPLETE P1
  t= 14: PROCESS_END P3
  t= 16: TIMER P1
  t= 17: PROCESS_END P1
```

</details>

**Qué cambió en este escenario**

- **Planificación** (N=16, FIFO): todos los algoritmos dan la misma espera promedio (3.33); con este escenario el orden de ejecución no cambia los tiempos.
- **Cambios de contexto** (N=16, FIFO): FCFS = 8, SJF = 8, SRTF = 8, RR q=2 = 9.
- **Tiempo total**: FCFS = 18, SJF = 18, SRTF = 18, RR q=2 = 17.
- **Reemplazo**: FIFO y LRU dan los mismos fallos y tiempos en todas las combinaciones (no hay presión de memoria suficiente para que la política importe).

### E/S y señales STOP, CONT y KILL

Escenario de la demo del núcleo: P1 pide E/S, P2 se suspende con STOP y se reanuda con CONT, y P3 es eliminado con KILL antes de terminar.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 6 | 2 | (3, 2) | - |
| P2 | 1 | 4 | 2 | - | - |
| P3 | 2 | 8 | 1 | - | - |

Señales: t=8 STOP P2, t=12 KILL P3, t=14 CONT P2.

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 16 | FIFO | TERMINADO | 20 | 3.00 | 15.33 | 0.00 | 75.0% | 8 | 9/11/6 | 5 | 0 | P1=20 P2=17 P3=12 KILL |
| FCFS | - | 16 | LRU | TERMINADO | 20 | 3.00 | 15.33 | 0.00 | 75.0% | 8 | 9/11/6 | 5 | 0 | P1=20 P2=17 P3=12 KILL |
| SJF | - | 16 | FIFO | TERMINADO | 18 | 2.33 | 14.00 | 0.00 | 72.2% | 8 | 7/11/6 | 5 | 0 | P1=15 P2=18 P3=12 KILL |
| SJF | - | 16 | LRU | TERMINADO | 18 | 2.33 | 14.00 | 0.00 | 72.2% | 8 | 7/11/6 | 5 | 0 | P1=15 P2=18 P3=12 KILL |
| SRTF | - | 16 | FIFO | TERMINADO | 19 | 2.67 | 14.67 | 0.00 | 68.4% | 10 | 8/12/6 | 5 | 0 | P1=16 P2=19 P3=12 KILL |
| SRTF | - | 16 | LRU | TERMINADO | 19 | 2.67 | 14.67 | 0.00 | 68.4% | 10 | 8/12/6 | 5 | 0 | P1=16 P2=19 P3=12 KILL |
| RR | 2 | 16 | FIFO | TERMINADO | 19 | 3.67 | 15.33 | 0.00 | 68.4% | 11 | 11/11/6 | 5 | 0 | P1=18 P2=19 P3=12 KILL |
| RR | 2 | 16 | LRU | TERMINADO | 19 | 3.67 | 15.33 | 0.00 | 68.4% | 11 | 11/11/6 | 5 | 0 | P1=18 P2=19 P3=12 KILL |
| RR | 3 | 16 | FIFO | TERMINADO | 20 | 3.67 | 15.33 | 0.00 | 65.0% | 7 | 11/11/6 | 5 | 0 | P1=17 P2=20 P3=12 KILL |
| RR | 3 | 16 | LRU | TERMINADO | 20 | 3.67 | 15.33 | 0.00 | 65.0% | 7 | 11/11/6 | 5 | 0 | P1=17 P2=20 P3=12 KILL |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890
  P1        EBBEEBBLLLLLEEBBLEEE.
  P2        -EBBLEEBSSSSSSEEE....
  P3        --EBBLLEEEEE.........
  CPU       12311223333311222111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2
  t= 12: SIGNAL(KILL) P3
  t= 14: IO_REQUEST P1, SIGNAL(CONT) P2
  t= 16: IO_COMPLETE P1
  t= 17: PROCESS_END P2
  t= 20: PROCESS_END P1
```

**FCFS, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890
  P1        EBBEEBBLLLLLEEBBLEEE.
  P2        -EBBLEEBSSSSSSEEE....
  P3        --EBBLLEEEEE.........
  CPU       12311223333311222111_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2
  t= 12: SIGNAL(KILL) P3
  t= 14: IO_REQUEST P1, SIGNAL(CONT) P2
  t= 16: IO_COMPLETE P1
  t= 17: PROCESS_END P2
  t= 20: PROCESS_END P1
```

**SJF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBEEBBLEEE....
  P2        -EBBLEEBSSSSSSLEEE.
  P3        --EBBLLLLEEE.......
  CPU       123112211333111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2, IO_REQUEST P1
  t= 11: IO_COMPLETE P1
  t= 12: SIGNAL(KILL) P3
  t= 14: SIGNAL(CONT) P2
  t= 15: PROCESS_END P1
  t= 18: PROCESS_END P2
```

**SJF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678
  P1        EBBEEBBEEBBLEEE....
  P2        -EBBLEEBSSSSSSLEEE.
  P3        --EBBLLLLEEE.......
  CPU       123112211333111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2, IO_REQUEST P1
  t= 11: IO_COMPLETE P1
  t= 12: SIGNAL(KILL) P3
  t= 14: SIGNAL(CONT) P2
  t= 15: PROCESS_END P1
  t= 18: PROCESS_END P2
```

**SRTF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789
  P1        EBBELLEBBEEBBEEE....
  P2        -EBBEEBBSSSSSSLLEEE.
  P3        --EBBLLEELLE........
  CPU       123122133113_111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2
  t=  7: PAGE_FAULT P1
  t=  8: IO_COMPLETE P2, SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P1
  t= 11: IO_REQUEST P1
  t= 12: SIGNAL(KILL) P3
  t= 13: IO_COMPLETE P1
  t= 14: SIGNAL(CONT) P2
  t= 16: PROCESS_END P1
  t= 19: PROCESS_END P2
```

**SRTF, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789
  P1        EBBELLEBBEEBBEEE....
  P2        -EBBEEBBSSSSSSLLEEE.
  P3        --EBBLLEELLE........
  CPU       123122133113_111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: IO_COMPLETE P3
  t=  6: PAGE_FAULT P2
  t=  7: PAGE_FAULT P1
  t=  8: IO_COMPLETE P2, SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P1
  t= 11: IO_REQUEST P1
  t= 12: SIGNAL(KILL) P3
  t= 13: IO_COMPLETE P1
  t= 14: SIGNAL(CONT) P2
  t= 16: PROCESS_END P1
  t= 19: PROCESS_END P2
```

**RR q=2, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789
  P1        EBBEEBBLLEEBBEELLE..
  P2        -EBBLEEBSSSSSSLEELE.
  P3        --EBBLLEELLE........
  CPU       123112233113_112212_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2, TIMER P3
  t= 11: IO_REQUEST P1
  t= 12: SIGNAL(KILL) P3
  t= 13: IO_COMPLETE P1
  t= 14: SIGNAL(CONT) P2
  t= 15: TIMER P1
  t= 17: TIMER P2
  t= 18: PROCESS_END P1
  t= 19: PROCESS_END P2
```

**RR q=2, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789
  P1        EBBEEBBLLEEBBEELLE..
  P2        -EBBLEEBSSSSSSLEELE.
  P3        --EBBLLEELLE........
  CPU       123112233113_112212_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2, TIMER P3
  t= 11: IO_REQUEST P1
  t= 12: SIGNAL(KILL) P3
  t= 13: IO_COMPLETE P1
  t= 14: SIGNAL(CONT) P2
  t= 15: TIMER P1
  t= 17: TIMER P2
  t= 18: PROCESS_END P1
  t= 19: PROCESS_END P2
```

**RR q=3, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890
  P1        EBBEEBBLLLEEBBEEE....
  P2        -EBBLEEBSSSSSSLLLEEE.
  P3        --EBBLLEEELL.........
  CPU       123112233311__111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2
  t= 10: TIMER P3
  t= 12: IO_REQUEST P1, SIGNAL(KILL) P3
  t= 14: IO_COMPLETE P1, SIGNAL(CONT) P2
  t= 17: PROCESS_END P1
  t= 20: PROCESS_END P2
```

**RR q=3, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890
  P1        EBBEEBBLLLEEBBEEE....
  P2        -EBBLEEBSSSSSSLLLEEE.
  P3        --EBBLLEEELL.........
  CPU       123112233311__111222_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  8: SIGNAL(STOP) P2
  t=  9: IO_COMPLETE P2
  t= 10: TIMER P3
  t= 12: IO_REQUEST P1, SIGNAL(KILL) P3
  t= 14: IO_COMPLETE P1, SIGNAL(CONT) P2
  t= 17: PROCESS_END P1
  t= 20: PROCESS_END P2
```

</details>

**Qué cambió en este escenario**

- **Planificación** (N=16, FIFO): la menor espera promedio es de SJF (2.33) y la mayor de RR q=2 (3.67).
- **Cambios de contexto** (N=16, FIFO): FCFS = 8, SJF = 8, SRTF = 10, RR q=2 = 11, RR q=3 = 7.
- **Tiempo total**: FCFS = 20, SJF = 18, SRTF = 19, RR q=2 = 19, RR q=3 = 20.
- **Reemplazo**: FIFO y LRU dan los mismos fallos y tiempos en todas las combinaciones (no hay presión de memoria suficiente para que la política importe).

### Memoria justa: tres procesos con localidad

Tres procesos de 3 páginas con secuencias de referencias propias. Con 16 frames todo cabe; con pocos frames hay reemplazos y FIFO y LRU se comportan distinto.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 10 | 3 | - | refs: 0,1,0,2,0,1,0,2,0,1 |
| P2 | 1 | 8 | 3 | - | refs: 0,1,2,1,0,1,2,1 |
| P3 | 2 | 9 | 3 | - | refs: 0,1,2,0,1,2,0,1,2 |

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 16 | FIFO | TERMINADO | 36 | 10.33 | 28.33 | 0.00 | 75.0% | 11 | 31/18/0 | 9 | 0 | P1=23 P2=29 P3=36 |
| FCFS | - | 16 | LRU | TERMINADO | 36 | 10.33 | 28.33 | 0.00 | 75.0% | 11 | 31/18/0 | 9 | 0 | P1=23 P2=29 P3=36 |
| RR | 3 | 16 | FIFO | TERMINADO | 36 | 15.00 | 33.00 | 0.00 | 75.0% | 16 | 45/18/0 | 9 | 0 | P1=35 P2=31 P3=36 |
| RR | 3 | 16 | LRU | TERMINADO | 36 | 15.00 | 33.00 | 0.00 | 75.0% | 16 | 45/18/0 | 9 | 0 | P1=35 P2=31 P3=36 |
| FCFS | - | 8 | FIFO | TERMINADO | 48 | 14.00 | 44.00 | 0.00 | 56.2% | 23 | 42/42/0 | 21 | 13 | P1=48 P2=40 P3=47 |
| FCFS | - | 8 | LRU | TERMINADO | 47 | 13.00 | 42.00 | 0.00 | 57.5% | 22 | 39/40/0 | 20 | 12 | P1=38 P2=44 P3=47 |
| RR | 3 | 8 | FIFO | TERMINADO | 48 | 14.00 | 44.00 | 0.00 | 56.2% | 23 | 42/42/0 | 21 | 13 | P1=48 P2=40 P3=47 |
| RR | 3 | 8 | LRU | TERMINADO | 47 | 13.00 | 42.00 | 0.00 | 57.5% | 22 | 39/40/0 | 20 | 12 | P1=38 P2=44 P3=47 |
| FCFS | - | 6 | FIFO | TERMINADO | 55 | 15.00 | 51.00 | 0.00 | 49.1% | 29 | 45/54/0 | 27 | 22 | P1=55 P2=48 P3=53 |
| FCFS | - | 6 | LRU | TERMINADO | 55 | 15.00 | 51.00 | 0.00 | 49.1% | 29 | 45/54/0 | 27 | 22 | P1=55 P2=48 P3=53 |
| RR | 3 | 6 | FIFO | TERMINADO | 55 | 15.00 | 51.00 | 0.00 | 49.1% | 29 | 45/54/0 | 27 | 22 | P1=55 P2=48 P3=53 |
| RR | 3 | 6 | LRU | TERMINADO | 55 | 15.00 | 51.00 | 0.00 | 49.1% | 29 | 45/54/0 | 27 | 22 | P1=55 P2=48 P3=53 |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456
  P1        EBBEEBBLLEEEBBLLEEEEEEE..............
  P2        -EBBLEEBBLLLEEBBLLLLLLLEEEEEE........
  P3        --EBBLLEEBBLLLEEBBLLLLLLLLLLLEEEEEEE.
  CPU       123112233111223311111112222223333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 23: PROCESS_END P1
  t= 29: PROCESS_END P2
  t= 36: PROCESS_END P3
```

**FCFS, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456
  P1        EBBEEBBLLEEEBBLLEEEEEEE..............
  P2        -EBBLEEBBLLLEEBBLLLLLLLEEEEEE........
  P3        --EBBLLEEBBLLLEEBBLLLLLLLLLLLEEEEEEE.
  CPU       123112233111223311111112222223333333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 23: PROCESS_END P1
  t= 29: PROCESS_END P2
  t= 36: PROCESS_END P3
```

**RR q=3, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456
  P1        EBBEEBBLLEEEBBLLEEELLLLLLEEELLLLLLE..
  P2        -EBBLEEBBLLLEEBBLLLEEELLLLLLEEE......
  P3        --EBBLLEEBBLLLEEBBLLLLEEELLLLLLEEELE.
  CPU       123112233111223311122233311122233313_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 19: TIMER P1
  t= 22: TIMER P2
  t= 25: TIMER P3
  t= 28: TIMER P1
  t= 31: PROCESS_END P2
  t= 34: TIMER P3
  t= 35: PROCESS_END P1
  t= 36: PROCESS_END P3
```

**RR q=3, N=16, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456
  P1        EBBEEBBLLEEEBBLLEEELLLLLLEEELLLLLLE..
  P2        -EBBLEEBBLLLEEBBLLLEEELLLLLLEEE......
  P3        --EBBLLEEBBLLLEEBBLLLLEEELLLLLLEEELE.
  CPU       123112233111223311122233311122233313_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 19: TIMER P1
  t= 22: TIMER P2
  t= 25: TIMER P3
  t= 28: TIMER P1
  t= 31: PROCESS_END P2
  t= 34: TIMER P3
  t= 35: PROCESS_END P1
  t= 36: PROCESS_END P3
```

**FCFS, N=8, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456789012345678
  P1        EBBEEBBLLEEEBBLLEEBBLLLEEBBLLEEEBBLLEEBBLLEEBBLE.
  P2        -EBBLEEBBLLLEEBBLLEEEBBLLEEBBLLLEEBBLLEE.........
  P3        --EBBLLEEBBLLLEEBBLLLEEBBLLEEBBLLLEEBBLLEEBBEEE..
  CPU       123112233111223311222331122331112233112233113331_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: PAGE_FAULT P1, IO_COMPLETE P3
  t= 20: IO_COMPLETE P1
  t= 21: PAGE_FAULT P2
  t= 23: PAGE_FAULT P3, IO_COMPLETE P2
  t= 25: PAGE_FAULT P1, IO_COMPLETE P3
  t= 27: PAGE_FAULT P2, IO_COMPLETE P1
  t= 29: PAGE_FAULT P3, IO_COMPLETE P2
  t= 31: IO_COMPLETE P3
  t= 32: PAGE_FAULT P1
  t= 34: PAGE_FAULT P2, IO_COMPLETE P1
  t= 36: PAGE_FAULT P3, IO_COMPLETE P2
  t= 38: PAGE_FAULT P1, IO_COMPLETE P3
  t= 40: IO_COMPLETE P1, PROCESS_END P2
  t= 42: PAGE_FAULT P3
  t= 44: PAGE_FAULT P1, IO_COMPLETE P3
  t= 46: IO_COMPLETE P1
  t= 47: PROCESS_END P3
  t= 48: PROCESS_END P1
```

**FCFS, N=8, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890123456789012345678901234567
  P1        EBBEEBBLLEEEBBLLEEEBBLLEEEBBLLEEEBBLLE..........
  P2        -EBBLEEBBLLLEEBBLLLEEBBLLLEEBBLLLEEBBLEEBBEE....
  P3        --EBBLLEEBBLLLEEBBLLLEEBBLLLEEBBLLLEEBBLEEBBEEE.
  CPU       12311223311122331112233111223311122331223322333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 19: PAGE_FAULT P1
  t= 21: PAGE_FAULT P2, IO_COMPLETE P1
  t= 23: PAGE_FAULT P3, IO_COMPLETE P2
  t= 25: IO_COMPLETE P3
  t= 26: PAGE_FAULT P1
  t= 28: PAGE_FAULT P2, IO_COMPLETE P1
  t= 30: PAGE_FAULT P3, IO_COMPLETE P2
  t= 32: IO_COMPLETE P3
  t= 33: PAGE_FAULT P1
  t= 35: PAGE_FAULT P2, IO_COMPLETE P1
  t= 37: PAGE_FAULT P3, IO_COMPLETE P2
  t= 38: PROCESS_END P1
  t= 39: IO_COMPLETE P3
  t= 40: PAGE_FAULT P2
  t= 42: PAGE_FAULT P3, IO_COMPLETE P2
  t= 44: IO_COMPLETE P3, PROCESS_END P2
  t= 47: PROCESS_END P3
```

**RR q=3, N=8, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901234567890123456789012345678
  P1        EBBEEBBLLEEEBBLLEEBBLLLEEBBLLEEEBBLLEEBBLLEEBBLE.
  P2        -EBBLEEBBLLLEEBBLLEEEBBLLEEBBLLLEEBBLLEE.........
  P3        --EBBLLEEBBLLLEEBBLLLEEBBLLEEBBLLLEEBBLLEEBBEEE..
  CPU       123112233111223311222331122331112233112233113331_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: PAGE_FAULT P1, IO_COMPLETE P3
  t= 20: IO_COMPLETE P1
  t= 21: PAGE_FAULT P2
  t= 23: PAGE_FAULT P3, IO_COMPLETE P2
  t= 25: PAGE_FAULT P1, IO_COMPLETE P3
  t= 27: PAGE_FAULT P2, IO_COMPLETE P1
  t= 29: PAGE_FAULT P3, IO_COMPLETE P2
  t= 31: IO_COMPLETE P3
  t= 32: PAGE_FAULT P1
  t= 34: PAGE_FAULT P2, IO_COMPLETE P1
  t= 36: PAGE_FAULT P3, IO_COMPLETE P2
  t= 38: PAGE_FAULT P1, IO_COMPLETE P3
  t= 40: IO_COMPLETE P1, PROCESS_END P2
  t= 42: PAGE_FAULT P3
  t= 44: PAGE_FAULT P1, IO_COMPLETE P3
  t= 46: IO_COMPLETE P1
  t= 47: PROCESS_END P3
  t= 48: PROCESS_END P1
```

**RR q=3, N=8, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890123456789012345678901234567
  P1        EBBEEBBLLEEEBBLLEEEBBLLEEEBBLLEEEBBLLE..........
  P2        -EBBLEEBBLLLEEBBLLLEEBBLLLEEBBLLLEEBBLEEBBEE....
  P3        --EBBLLEEBBLLLEEBBLLLEEBBLLLEEBBLLLEEBBLEEBBEEE.
  CPU       12311223311122331112233111223311122331223322333_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: IO_COMPLETE P3
  t= 12: PAGE_FAULT P1
  t= 14: PAGE_FAULT P2, IO_COMPLETE P1
  t= 16: PAGE_FAULT P3, IO_COMPLETE P2
  t= 18: IO_COMPLETE P3
  t= 19: PAGE_FAULT P1
  t= 21: PAGE_FAULT P2, IO_COMPLETE P1
  t= 23: PAGE_FAULT P3, IO_COMPLETE P2
  t= 25: IO_COMPLETE P3
  t= 26: PAGE_FAULT P1
  t= 28: PAGE_FAULT P2, IO_COMPLETE P1
  t= 30: PAGE_FAULT P3, IO_COMPLETE P2
  t= 32: IO_COMPLETE P3
  t= 33: PAGE_FAULT P1
  t= 35: PAGE_FAULT P2, IO_COMPLETE P1
  t= 37: PAGE_FAULT P3, IO_COMPLETE P2
  t= 38: PROCESS_END P1
  t= 39: IO_COMPLETE P3
  t= 40: PAGE_FAULT P2
  t= 42: PAGE_FAULT P3, IO_COMPLETE P2
  t= 44: IO_COMPLETE P3, PROCESS_END P2
  t= 47: PROCESS_END P3
```

**FCFS, N=6, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234567890123456789012345
  P1        EBBEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE.
  P2        -EBBLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLE........
  P3        --EBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE...
  CPU       12311223311223311223311223311223311223311223311233113_1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: PAGE_FAULT P1, IO_COMPLETE P3
  t= 13: PAGE_FAULT P2, IO_COMPLETE P1
  t= 15: PAGE_FAULT P3, IO_COMPLETE P2
  t= 17: PAGE_FAULT P1, IO_COMPLETE P3
  t= 19: PAGE_FAULT P2, IO_COMPLETE P1
  t= 21: PAGE_FAULT P3, IO_COMPLETE P2
  t= 23: PAGE_FAULT P1, IO_COMPLETE P3
  t= 25: PAGE_FAULT P2, IO_COMPLETE P1
  t= 27: PAGE_FAULT P3, IO_COMPLETE P2
  t= 29: PAGE_FAULT P1, IO_COMPLETE P3
  t= 31: PAGE_FAULT P2, IO_COMPLETE P1
  t= 33: PAGE_FAULT P3, IO_COMPLETE P2
  t= 35: PAGE_FAULT P1, IO_COMPLETE P3
  t= 37: PAGE_FAULT P2, IO_COMPLETE P1
  t= 39: PAGE_FAULT P3, IO_COMPLETE P2
  t= 41: PAGE_FAULT P1, IO_COMPLETE P3
  t= 43: PAGE_FAULT P2, IO_COMPLETE P1
  t= 45: PAGE_FAULT P3, IO_COMPLETE P2
  t= 47: PAGE_FAULT P1, IO_COMPLETE P3
  t= 48: PROCESS_END P2
  t= 49: IO_COMPLETE P1
  t= 50: PAGE_FAULT P3
  t= 52: PAGE_FAULT P1, IO_COMPLETE P3
  t= 53: PROCESS_END P3
  t= 54: IO_COMPLETE P1
  t= 55: PROCESS_END P1
```

**FCFS, N=6, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234567890123456789012345
  P1        EBBEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE.
  P2        -EBBLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLE........
  P3        --EBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE...
  CPU       12311223311223311223311223311223311223311223311233113_1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: PAGE_FAULT P1, IO_COMPLETE P3
  t= 13: PAGE_FAULT P2, IO_COMPLETE P1
  t= 15: PAGE_FAULT P3, IO_COMPLETE P2
  t= 17: PAGE_FAULT P1, IO_COMPLETE P3
  t= 19: PAGE_FAULT P2, IO_COMPLETE P1
  t= 21: PAGE_FAULT P3, IO_COMPLETE P2
  t= 23: PAGE_FAULT P1, IO_COMPLETE P3
  t= 25: PAGE_FAULT P2, IO_COMPLETE P1
  t= 27: PAGE_FAULT P3, IO_COMPLETE P2
  t= 29: PAGE_FAULT P1, IO_COMPLETE P3
  t= 31: PAGE_FAULT P2, IO_COMPLETE P1
  t= 33: PAGE_FAULT P3, IO_COMPLETE P2
  t= 35: PAGE_FAULT P1, IO_COMPLETE P3
  t= 37: PAGE_FAULT P2, IO_COMPLETE P1
  t= 39: PAGE_FAULT P3, IO_COMPLETE P2
  t= 41: PAGE_FAULT P1, IO_COMPLETE P3
  t= 43: PAGE_FAULT P2, IO_COMPLETE P1
  t= 45: PAGE_FAULT P3, IO_COMPLETE P2
  t= 47: PAGE_FAULT P1, IO_COMPLETE P3
  t= 48: PROCESS_END P2
  t= 49: IO_COMPLETE P1
  t= 50: PAGE_FAULT P3
  t= 52: PAGE_FAULT P1, IO_COMPLETE P3
  t= 53: PROCESS_END P3
  t= 54: IO_COMPLETE P1
  t= 55: PROCESS_END P1
```

**RR q=3, N=6, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234567890123456789012345
  P1        EBBEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE.
  P2        -EBBLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLE........
  P3        --EBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE...
  CPU       12311223311223311223311223311223311223311223311233113_1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: PAGE_FAULT P1, IO_COMPLETE P3
  t= 13: PAGE_FAULT P2, IO_COMPLETE P1
  t= 15: PAGE_FAULT P3, IO_COMPLETE P2
  t= 17: PAGE_FAULT P1, IO_COMPLETE P3
  t= 19: PAGE_FAULT P2, IO_COMPLETE P1
  t= 21: PAGE_FAULT P3, IO_COMPLETE P2
  t= 23: PAGE_FAULT P1, IO_COMPLETE P3
  t= 25: PAGE_FAULT P2, IO_COMPLETE P1
  t= 27: PAGE_FAULT P3, IO_COMPLETE P2
  t= 29: PAGE_FAULT P1, IO_COMPLETE P3
  t= 31: PAGE_FAULT P2, IO_COMPLETE P1
  t= 33: PAGE_FAULT P3, IO_COMPLETE P2
  t= 35: PAGE_FAULT P1, IO_COMPLETE P3
  t= 37: PAGE_FAULT P2, IO_COMPLETE P1
  t= 39: PAGE_FAULT P3, IO_COMPLETE P2
  t= 41: PAGE_FAULT P1, IO_COMPLETE P3
  t= 43: PAGE_FAULT P2, IO_COMPLETE P1
  t= 45: PAGE_FAULT P3, IO_COMPLETE P2
  t= 47: PAGE_FAULT P1, IO_COMPLETE P3
  t= 48: PROCESS_END P2
  t= 49: IO_COMPLETE P1
  t= 50: PAGE_FAULT P3
  t= 52: PAGE_FAULT P1, IO_COMPLETE P3
  t= 53: PROCESS_END P3
  t= 54: IO_COMPLETE P1
  t= 55: PROCESS_END P1
```

**RR q=3, N=6, LRU**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012345678901234567890123456789012345
  P1        EBBEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE.
  P2        -EBBLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLE........
  P3        --EBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLLEEBBLEEBBE...
  CPU       12311223311223311223311223311223311223311223311233113_1_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1, PROCESS_ARRIVAL P2
  t=  2: PAGE_FAULT P2, PROCESS_ARRIVAL P3
  t=  3: PAGE_FAULT P3, IO_COMPLETE P1
  t=  4: IO_COMPLETE P2
  t=  5: PAGE_FAULT P1, IO_COMPLETE P3
  t=  7: PAGE_FAULT P2, IO_COMPLETE P1
  t=  9: PAGE_FAULT P3, IO_COMPLETE P2
  t= 11: PAGE_FAULT P1, IO_COMPLETE P3
  t= 13: PAGE_FAULT P2, IO_COMPLETE P1
  t= 15: PAGE_FAULT P3, IO_COMPLETE P2
  t= 17: PAGE_FAULT P1, IO_COMPLETE P3
  t= 19: PAGE_FAULT P2, IO_COMPLETE P1
  t= 21: PAGE_FAULT P3, IO_COMPLETE P2
  t= 23: PAGE_FAULT P1, IO_COMPLETE P3
  t= 25: PAGE_FAULT P2, IO_COMPLETE P1
  t= 27: PAGE_FAULT P3, IO_COMPLETE P2
  t= 29: PAGE_FAULT P1, IO_COMPLETE P3
  t= 31: PAGE_FAULT P2, IO_COMPLETE P1
  t= 33: PAGE_FAULT P3, IO_COMPLETE P2
  t= 35: PAGE_FAULT P1, IO_COMPLETE P3
  t= 37: PAGE_FAULT P2, IO_COMPLETE P1
  t= 39: PAGE_FAULT P3, IO_COMPLETE P2
  t= 41: PAGE_FAULT P1, IO_COMPLETE P3
  t= 43: PAGE_FAULT P2, IO_COMPLETE P1
  t= 45: PAGE_FAULT P3, IO_COMPLETE P2
  t= 47: PAGE_FAULT P1, IO_COMPLETE P3
  t= 48: PROCESS_END P2
  t= 49: IO_COMPLETE P1
  t= 50: PAGE_FAULT P3
  t= 52: PAGE_FAULT P1, IO_COMPLETE P3
  t= 53: PROCESS_END P3
  t= 54: IO_COMPLETE P1
  t= 55: PROCESS_END P1
```

</details>

**Qué cambió en este escenario**

- **Planificación** (N=16, FIFO): la menor espera promedio es de FCFS (10.33) y la mayor de RR q=3 (15.0).
- **Cambios de contexto** (N=16, FIFO): FCFS = 11, RR q=3 = 16.
- **Memoria** (FCFS, FIFO): N=16 -> 9 fallos, 0 reemplazos, tiempo total 36; N=8 -> 21 fallos, 13 reemplazos, tiempo total 48; N=6 -> 27 fallos, 22 reemplazos, tiempo total 55.
- **Quantum sin efecto**: con N=8, N=6, RR q=3 no atendió ningún `TIMER`: los procesos se bloquearon o terminaron antes de agotar el quantum, por eso coincide con FCFS.
- **Reemplazo** (FIFO vs LRU): N=8, FCFS: FIFO 21 fallos / t=48 vs LRU 20 fallos / t=47; N=8, RR q=3: FIFO 21 fallos / t=48 vs LRU 20 fallos / t=47.

### SRTF clásico: SJF expropiativo

Caso clásico de clase para SJF expropiativo (SRTF): P3 (ráfaga 1) desaloja a P1 y luego a P2. Marca o desmarca el modo expropiativo para comparar con SJF normal.

| PID | Llegada | Ráfaga | Páginas | E/S (tick CPU, duración) | Otros |
|-----|---------|--------|---------|--------------------------|-------|
| P1 | 0 | 7 | 1 | - | - |
| P2 | 2 | 4 | 1 | - | - |
| P3 | 4 | 1 | 1 | - | - |
| P4 | 5 | 4 | 1 | - | - |

| Algoritmo | Quantum | N | Reemplazo | Resultado | T. total | Espera | Retorno | Respuesta | Uso CPU | Cambios ctx | Estados L/B/S | Fallos | Reempl. | Fin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FCFS | - | 16 | FIFO | TERMINADO | 22 | 6.25 | 13.25 | 4.00 | 72.7% | 7 | 25/8/0 | 4 | 0 | P1=10 P2=15 P3=17 P4=22 |
| SJF | - | 16 | FIFO | TERMINADO | 23 | 6.25 | 13.25 | 4.25 | 69.6% | 6 | 25/8/0 | 4 | 0 | P1=10 P2=15 P3=16 P4=23 |
| SRTF | - | 16 | FIFO | TERMINADO | 21 | 4.25 | 11.25 | 1.25 | 76.2% | 9 | 17/8/0 | 4 | 0 | P1=17 P2=10 P3=8 P4=21 |
| RR | 2 | 16 | FIFO | TERMINADO | 21 | 6.75 | 13.75 | 1.50 | 76.2% | 12 | 27/8/0 | 4 | 0 | P1=19 P2=14 P3=12 P4=21 |

<details><summary>Línea de tiempo de cada combinación</summary>

**FCFS, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 01234567890123456789012
  P1        EBBEEEEEEE.............
  P2        --EBBLLLLLLEEEE........
  P3        ----LLLLLLEBBLLLE......
  P4        -----LLLLLLLLLLEBBEEEE.
  CPU       1_211111113222243_4444_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  2: PROCESS_ARRIVAL P2
  t=  3: PAGE_FAULT P2, IO_COMPLETE P1
  t=  4: PROCESS_ARRIVAL P3
  t=  5: IO_COMPLETE P2, PROCESS_ARRIVAL P4
  t= 10: PROCESS_END P1
  t= 11: PAGE_FAULT P3
  t= 13: IO_COMPLETE P3
  t= 15: PROCESS_END P2
  t= 16: PAGE_FAULT P4
  t= 17: PROCESS_END P3
  t= 18: IO_COMPLETE P4
  t= 22: PROCESS_END P4
```

**SJF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 012345678901234567890123
  P1        EBBEEEEEEE..............
  P2        --EBBLLLLLLEEEE.........
  P3        ----LLLLLLEBBLLE........
  P4        -----LLLLLLLLLLLEBBEEEE.
  CPU       1_211111113222234__4444_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  2: PROCESS_ARRIVAL P2
  t=  3: PAGE_FAULT P2, IO_COMPLETE P1
  t=  4: PROCESS_ARRIVAL P3
  t=  5: IO_COMPLETE P2, PROCESS_ARRIVAL P4
  t= 10: PROCESS_END P1
  t= 11: PAGE_FAULT P3
  t= 13: IO_COMPLETE P3
  t= 15: PROCESS_END P2
  t= 16: PROCESS_END P3
  t= 17: PAGE_FAULT P4
  t= 19: IO_COMPLETE P4
  t= 23: PROCESS_END P4
```

**SRTF, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901
  P1        EBBELLLLLLLEEEEEE.....
  P2        --EBBEELEE............
  P3        ----EBBE..............
  P4        -----LLLLLEBBLLLLEEEE.
  CPU       1_2132232241111114444_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  2: PROCESS_ARRIVAL P2
  t=  3: PAGE_FAULT P2, IO_COMPLETE P1
  t=  4: PROCESS_ARRIVAL P3
  t=  5: PAGE_FAULT P3, IO_COMPLETE P2, PROCESS_ARRIVAL P4
  t=  7: IO_COMPLETE P3
  t=  8: PROCESS_END P3
  t= 10: PROCESS_END P2
  t= 11: PAGE_FAULT P4
  t= 13: IO_COMPLETE P4
  t= 17: PROCESS_END P1
  t= 21: PROCESS_END P4
```

**RR q=2, N=16, FIFO**

```text
Leyenda: E=ejecución L=listo B=bloqueado S=suspendido -=nuevo .=terminado

tick    0 0123456789012345678901
  P1        EBBEELLLEELLLLEELLE...
  P2        --EBBLEELLLLEE........
  P3        ----LEBBLLLE..........
  P4        -----LLLLLEBBLLLEELEE.
  CPU       1_2113221143221144144_

Interrupciones atendidas:
  t=  0: PROCESS_ARRIVAL P1
  t=  1: PAGE_FAULT P1
  t=  2: PROCESS_ARRIVAL P2
  t=  3: PAGE_FAULT P2, IO_COMPLETE P1
  t=  4: PROCESS_ARRIVAL P3
  t=  5: IO_COMPLETE P2, TIMER P1, PROCESS_ARRIVAL P4
  t=  6: PAGE_FAULT P3
  t=  8: IO_COMPLETE P3, TIMER P2
  t= 10: TIMER P1
  t= 11: PAGE_FAULT P4
  t= 12: PROCESS_END P3
  t= 13: IO_COMPLETE P4
  t= 14: PROCESS_END P2
  t= 16: TIMER P1
  t= 18: TIMER P4
  t= 19: PROCESS_END P1
  t= 21: PROCESS_END P4
```

</details>

**Qué cambió en este escenario**

- **Planificación** (N=16, FIFO): la menor espera promedio es de SRTF (4.25) y la mayor de RR q=2 (6.75).
- **Cambios de contexto** (N=16, FIFO): FCFS = 7, SJF = 6, SRTF = 9, RR q=2 = 12.
- **Tiempo total**: FCFS = 22, SJF = 23, SRTF = 21, RR q=2 = 21.

