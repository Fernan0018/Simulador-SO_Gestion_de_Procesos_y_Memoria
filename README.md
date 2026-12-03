# Simulador de SO: Gestión de Procesos y Memoria

Simulador de un sistema operativo que emula la **gestión de procesos** y la **gestión de memoria** de forma **transaccional**: cada paso y cada cambio de estado del sistema queda registrado y se muestra en tiempo real. Los algoritmos de gestión se ejecutan como respuesta a **interrupciones**, igual que en un sistema operativo real.

> **Estado del proyecto:** en desarrollo. El núcleo (reloj, interrupciones, PCB y manejadores), el dispatcher con cambios de contexto y los planificadores (FCFS, SJF y Round Robin) ya están implementados e integrados. Faltan los módulos de memoria, escenarios, métricas e interfaz. Última actualización: 3 de diciembre de 2026.

## Qué incluye (objetivo del proyecto)

**Gestión de procesos**

- Planificación con **FCFS**, **SJF** y **Round Robin**.
- Scheduler y dispatcher separados, con conteo de **cambios de contexto**.
- **PCB** de cada proceso y sus estados: NUEVO, LISTO, EJECUCION, BLOQUEADO, SUSPENDIDO y TERMINADO.
- Señales `KILL`, `STOP` y `CONT` sobre los procesos.

**Gestión de memoria**

- **Paginación** con mapa de frames (registro inicial, registro final, proceso o SO, y estado del proceso).
- Reemplazo de páginas (FIFO y LRU).

**Interrupciones**

- Cada interrupción se muestra con su tipo: división entre cero, fallo de página, fin de E/S, solicitud de E/S, fin de proceso, timer, llegada de proceso y señal.

**Visualización en vivo**

- Mapa de frames, línea de tiempo, tabla de PCB, métricas y log paso a paso.

## Avance

| Módulo | Responsable | Estado |
|--------|-------------|--------|
| Log transaccional e interrupciones | Fernando | Hecho |
| PCB y estados | Fernando | Hecho |
| Reloj y manejadores de interrupciones | Fernando | Hecho |
| Contratos entre módulos | Fernando | Hecho (`docs/contratos.md`) |
| Planificación (FCFS, SJF, RR), dispatcher y cambios de contexto | Percy | Hecho (`src/processes/dispatcher.py`, `src/processes/schedulers/`) |
| Memoria: paginación, mapa de frames, FIFO y LRU | Angel | Pendiente (hay una versión básica provisional) |
| Escenarios en JSON, métricas y matriz de combinaciones | Paolo | Pendiente |
| Interfaz en vivo y manual de uso | Sotelo | Pendiente |

**Hitos**

- **28 nov:** núcleo funcionando por consola.
- **4 dic:** integración completa (interfaz en vivo, métricas, LRU y señales) y congelar funcionalidades.
- **8 dic:** pruebas, manual de uso y matriz de combinaciones.
- **9 dic:** exposición y entrega.

## Requisitos

- Python 3.10 o superior
- Git (solo para clonar el repositorio)

## Instalación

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

**Demo del núcleo de punta a punta.** Corre un escenario con tres procesos, Round Robin, E/S, fallos de página y las señales `STOP`, `CONT` y `KILL`. Muestra cada tick, cada interrupción y cada cambio de estado, y al final una tabla resumen por proceso:

```
python src/demo_reloj.py
```

**Demo del núcleo de interrupciones y del log.** Muestra cómo se encolan y se atienden las interrupciones según su prioridad:

```
python src/main.py
```

**Pruebas:**

```
python -m unittest discover tests
```

*(Esta sección se actualizará con los pasos de la interfaz en vivo cuando esté lista.)*

## Estructura del proyecto

```
src/
  kernel/       interrupciones, log transaccional, reloj, manejadores y contratos entre módulos
  processes/    PCB, dispatcher (`dispatcher.py`) y planificadores (`schedulers/`: base, fcfs, sjf, rr)
  memory/       paginación, mapa de frames y reemplazo de páginas
  metrics/      métricas y línea de tiempo
  ui/           interfaz en vivo
  main.py       demo del núcleo de interrupciones y del log
  demo_reloj.py demo del núcleo de punta a punta
docs/           arquitectura, contratos entre módulos y manuales
tests/          pruebas
```

## Documentación

- [Arquitectura](docs/arquitectura.md): diseño del simulador, interrupciones, PCB, memoria, reloj y log.
- [Contratos entre módulos](docs/contratos.md): firmas que deben cumplir el scheduler, el dispatcher y la memoria para conectarse con el núcleo.
- Manual de uso y matriz de combinaciones: *(pendientes)*

## Integrantes

| Integrante | Rol / módulo |
| ---------- | ------------ |
| Fernando   | Núcleo: PCB y estados, reloj y manejadores |
| Percy      | Planificación: FCFS, SJF y Round Robin, dispatcher y cambios de contexto |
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