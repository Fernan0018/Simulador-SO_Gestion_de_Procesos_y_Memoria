# Simulador de SO: Gestión de Procesos y Memoria

Simulador de un sistema operativo que emula la **gestión de procesos** y la **gestión de memoria** de forma **transaccional**: cada paso y cada cambio de estado del sistema queda registrado y se muestra en tiempo real. Los algoritmos de gestión se ejecutan como respuesta a **interrupciones**, igual que en un sistema operativo real.

> **Estado del proyecto:** completo, versión de entrega. Están implementados e integrados el núcleo (reloj, interrupciones, PCB y manejadores), la planificación (FCFS, SJF con modo expropiativo SRTF y Round Robin) con dispatcher y cambios de contexto, la memoria paginada con reemplazo FIFO y LRU, los escenarios en JSON, las métricas, la línea de tiempo, la matriz de combinaciones, la interfaz en vivo y los manuales de instalación y de uso. Última actualización: 9 de diciembre de 2026.

## Qué incluye (objetivo del proyecto)

**Gestión de procesos**

- Planificación con **FCFS**, **SJF** (no expropiativo, o expropiativo / **SRTF**) y **Round Robin** con quantum configurable.
- Prioridad asignada según el orden de ingreso a la cola de listos, usada para desempatar en SJF.
- Scheduler y dispatcher separados, con conteo de **cambios de contexto**.
- **PCB** de cada proceso y sus estados: NUEVO, LISTO, EJECUCION, BLOQUEADO, SUSPENDIDO y TERMINADO.
- Señales `KILL`, `STOP` y `CONT` sobre los procesos.

**Gestión de memoria**

- **Paginación** con mapa de frames (registro inicial, registro final, proceso o SO, y estado del proceso).
- Reemplazo de páginas (FIFO y LRU). Las páginas en carga quedan protegidas hasta que su proceso las usa, así que con poca memoria no hay thrashing sin salida.

**Interrupciones**

- Cada interrupción se muestra con su tipo: división entre cero, fallo de página, fin de E/S, solicitud de E/S, fin de proceso, timer, llegada de proceso y señal.

**Visualización en vivo**

- Mapa de frames, línea de tiempo, tabla de PCB, métricas y log paso a paso, actualizados en cada tick.
- Controles de ejecución (iniciar, pausar, paso a paso, reiniciar, velocidad), configuración en vivo y procesos que se pueden agregar, quitar y guardar desde la ventana.

## Avance

| Módulo | Responsable | Estado |
|--------|-------------|--------|
| Log transaccional e interrupciones | Fernando | Hecho |
| PCB y estados | Fernando | Hecho |
| Reloj y manejadores de interrupciones | Fernando | Hecho |
| Contratos entre módulos | Fernando | Hecho (`docs/contratos.md`) |
| Planificación (FCFS, SJF y SRTF, RR), prioridad por ingreso a listos, dispatcher y cambios de contexto | Percy | Hecho (`src/processes/dispatcher.py`, `src/processes/schedulers/`) |
| Memoria: paginación, mapa de frames, FIFO y LRU | Angel | Hecho (`src/memory/`) |
| Escenarios en JSON, métricas y matriz de combinaciones | Paolo | Hecho (`src/scenarios/`, `src/metrics/`, `escenarios/`, `docs/combinaciones.md`) |
| Interfaz en vivo (con SRTF) y manual de uso | Sotelo | Hecho (`src/ui/`, `src/interfaz.py`, `docs/manual_de_uso.md`, `docs/manual/`) |

**Hitos** (todos cumplidos)

- **6 dic:** núcleo funcionando por consola.
- **7 dic:** integración completa (interfaz en vivo, métricas, LRU y señales) y congelar funcionalidades.
- **8 dic:** pruebas, manual de uso y matriz de combinaciones.
- **9 dic:** exposición y entrega.

## Requisitos

- Python 3.10 o superior, con Tkinter para la interfaz en vivo (viene incluido en el instalador de python.org para Windows y macOS; en Linux puede ser un paquete aparte, por ejemplo `python3-tk` o `tk`)
- Git (solo para clonar el repositorio)

## Instalación

Resumen rápido para dejar el simulador funcionando. El **manual de instalación completo** —Windows, Linux, macOS, sin Git, sin internet, Google Colab, verificación y problemas frecuentes— está en [`docs/manual_de_instalacion.md`](docs/manual_de_instalacion.md) y en [PDF](docs/manual/manual_de_instalacion.pdf).

1. Clonar el repositorio:

   ```
   git clone https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria.git
   cd Simulador-SO_Gestion_de_Procesos_y_Memoria
   ```

2. Crear y activar el entorno virtual:
   - Windows (PowerShell):

     ```
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```

   - Linux / macOS:

     ```
     python3 -m venv .venv
     source .venv/bin/activate
     ```
3. Instalar las dependencias:

   ```
   pip install -r requirements.txt
   ```

## Cómo ejecutar

Todos los comandos se corren desde la carpeta del proyecto, con el entorno virtual activado.

**Interfaz en vivo.** Abre la ventana con el mapa de frames, la línea de tiempo, la tabla de PCB, las métricas y el log paso a paso, que se actualizan en cada tick. Desde la ventana se elige el escenario, el algoritmo (FCFS, SJF con o sin expropiación / SRTF, o RR), el quantum, la memoria (N, T, K) y el reemplazo, y se controla la simulación (iniciar, pausar, paso a paso, reiniciar y velocidad). También se pueden agregar procesos en vivo (uno o muchos a la vez), quitarlos y guardar el escenario modificado en JSON. Cómo se usa cada pantalla: [manual de uso](docs/manual_de_uso.md).

```
python src/interfaz.py
python src/interfaz.py escenarios/memoria_justa.json
```

![Interfaz en vivo](docs/img/vista_general.png)

**Demo del núcleo de punta a punta.** Corre un escenario con tres procesos, Round Robin, E/S, fallos de página y las señales `STOP`, `CONT` y `KILL`. Muestra cada tick, cada interrupción y cada cambio de estado, y al final una tabla resumen por proceso:

```
python src/demo_reloj.py
```

**Escenarios en JSON.** Corre un escenario de la carpeta `escenarios/` y muestra línea de tiempo, tabla de procesos y métricas. Los parámetros de la línea de comandos pisan los del archivo (ver [docs/escenarios.md](docs/escenarios.md)). `--algoritmo SRTF` (o `--expropiativo`) usa SJF expropiativo:

```
python src/simular.py escenarios/basico.json
python src/simular.py escenarios/memoria_justa.json --algoritmo RR --quantum 3 --frames 8 --reemplazo LRU
python src/simular.py escenarios/es_y_senales.json --log
python src/simular.py escenarios/srtf_clasico.json --no-expropiativo
```

**Matriz de combinaciones.** Corre todas las combinaciones (algoritmo —FCFS, SJF, SRTF, RR— x quantum x memoria x reemplazo) de cada escenario y regenera `docs/combinaciones.md`:

```
python src/generar_matriz.py
```

**En Google Colab.** El cuaderno `notebooks/Simulador_SO_Colab.ipynb` explica cómo ver resultados, métricas, línea de tiempo y matriz, y corre todo paso a paso. Descarga el proyecto desde GitHub (**Code > Download ZIP**), sube ese zip al panel de archivos de Colab y abre el cuaderno en colab.research.google.com.

**Pruebas** (190 pruebas, incluida la interfaz si hay pantalla):

```
python -m unittest discover tests
```

## Estructura del proyecto

```
src/
  kernel/       interrupciones, log transaccional, reloj y manejadores
  processes/    PCB, dispatcher (`dispatcher.py`) y planificadores (`schedulers/`: base, fcfs, sjf con SRTF, rr)
  memory/       paginación, mapa de frames y reemplazo de páginas
  metrics/      recolector de métricas, línea de tiempo y formato de salida
  scenarios/    configuración, lectura/validación de escenarios JSON, ejecutor y matriz
  ui/           interfaz en vivo (Tkinter): controlador, ventana y un archivo por panel en `vistas/`
  interfaz.py   abre la interfaz en vivo
  demo_reloj.py demo del núcleo de punta a punta
  simular.py    corre un escenario JSON y muestra métricas
  generar_matriz.py  genera docs/combinaciones.md
escenarios/     escenarios de ejemplo en JSON (básico, E/S y señales, error, memoria justa, Belady y SRTF clásico)
notebooks/      cuaderno para correr el simulador en Google Colab
docs/           arquitectura, contratos, escenarios, matriz, guía de SRTF y manuales
  img/          capturas de la interfaz usadas en el manual
  manual/       manuales de instalación y de uso en PDF (y su fuente en Typst)
tests/          pruebas
```

## Tamaño del proyecto

El proyecto es liviano y no tiene dependencias externas. Cifras de la carpeta de entrega, sin `.venv` ni `.git` (9 de diciembre de 2026):

| Métrica | Valor |
|---|---|
| Archivos versionados | 95 |
| Peso total en disco | **2,6 MB** (2.622 KB) |
| ZIP de entrega | 1,9 MB |
| Código Python | 6.152 líneas en 56 archivos (3.919 en `src/` y 2.233 en `tests/`), sin comentarios ni docstrings |
| Documentación | 3.635 líneas en 8 archivos Markdown |
| Capturas de la interfaz | 16 PNG (956 KB) |
| Manuales en PDF | 2 (instalación y uso) |
| Pruebas | 190, incluidas las de interfaz si hay pantalla |

## Documentación

- [Arquitectura](docs/arquitectura.md): diseño del simulador, interrupciones, PCB, memoria, reloj y log.
- [Contratos entre módulos](docs/contratos.md): firmas que deben cumplir el scheduler, el dispatcher y la memoria para conectarse con el núcleo.
- [Escenarios, métricas y matriz](docs/escenarios.md): formato JSON, validaciones, definición de cada métrica y cómo se genera la matriz.
- [Guía de integración de SJF expropiativo (SRTF)](docs/guia_ui_sjf_expropiativo.md): cambios del núcleo para SRTF y cómo se conectan con la interfaz.
- [Matriz de combinaciones](docs/combinaciones.md): qué cambia en cada combinación de algoritmo, quantum, memoria y reemplazo (generada automáticamente).
- [Manual de instalación](docs/manual_de_instalacion.md): requisitos, instalación paso a paso en Windows, Linux y macOS, sin Git, sin internet y en Google Colab, verificación y problemas frecuentes. Versión para enviar: [PDF](docs/manual/manual_de_instalacion.pdf).
- [Manual de uso](docs/manual_de_uso.md): cada pantalla de la interfaz, opciones, escenarios, recorridos guiados y problemas frecuentes. Versión para enviar: [PDF](docs/manual/manual_de_uso.pdf).

## Integrantes

| Integrante | Rol / módulo |
| ---------- | ------------ |
| Fernando   | Núcleo: PCB y estados, reloj y manejadores |
| Percy      | Planificación: FCFS, SJF (y SRTF) y Round Robin, dispatcher y cambios de contexto |
| Sotelo     | Interfaz en vivo y manual de uso |
| Angel      | Memoria: paginación, mapa de frames, FIFO y LRU |
| Paolo      | Escenarios y configuración, métricas y matriz de combinaciones |

## Cómo trabajamos

- Las tareas están en los **Issues** del repositorio.
- Cada tarea se hace en su propia rama (`feature/N-descripcion`) creada desde `main`.
- Todo cambio entra a `main` mediante **Pull Request** con revisión de otro integrante y `Closes #N` en la descripción.
- Commits con prefijo: `feat:`, `fix:`, `docs:`, `chore:`.
- Los módulos se conectan con el núcleo a través de las firmas de `docs/contratos.md`. Si una firma cambia, se hace por Pull Request y se avisa al grupo.

## Curso

*SI421U Arquitectura de Computador y Sistemas Operativos, Profesor: Carlos Nelson Ramos Montes, Ciclo 2026-II*
