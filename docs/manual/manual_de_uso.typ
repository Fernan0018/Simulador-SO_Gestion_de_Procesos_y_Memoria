// Manual de uso en PDF (documento para enviar junto al programa).
// Fuente: docs/manual_de_uso.md. Para regenerar el PDF:
//   typst compile --root docs docs/manual/manual_de_uso.typ
#let guinda = rgb("#8E1B2E")
#let guinda-claro = rgb("#F7E8EA")
#let gris = rgb("#5E5053")

#set document(title: "Manual de uso — Simulador de SO", author: "Grupo del Simulador de SO")
#set page(paper: "a4", margin: (x: 2.2cm, top: 2.4cm, bottom: 2.2cm),
  header: context if counter(page).get().first() > 1 [
    #set text(size: 8pt, fill: gris)
    Simulador de SO: Gestión de Procesos y Memoria #h(1fr) Manual de uso
    #v(-6pt) #line(length: 100%, stroke: 0.5pt + guinda)
  ],
  footer: context if counter(page).get().first() > 1 [
    #set text(size: 8pt, fill: gris)
    SI421U · Ciclo 2026-II #h(1fr) #counter(page).display()
  ])
#set text(font: ("Noto Sans", "DejaVu Sans"), size: 10pt, lang: "es")
#set par(justify: true, leading: 0.62em)
#show raw: set text(font: ("JetBrainsMono NFM", "DejaVu Sans Mono"), size: 8.5pt)
#show raw.where(block: true): it => block(fill: luma(245), inset: 8pt, radius: 3pt, width: 100%, it)
#show raw.where(block: false): box.with(fill: luma(242), inset: (x: 2pt), outset: (y: 2pt), radius: 2pt)
#set heading(numbering: "1.")
#show heading.where(level: 1): it => {
  v(10pt)
  block(below: 10pt)[#text(fill: guinda, size: 15pt, weight: "bold")[#it]]
}
#show heading.where(level: 2): set text(fill: guinda, size: 11.5pt)
#set table(stroke: 0.5pt + luma(205), inset: 5.5pt,
  fill: (x, y) => if y == 0 { guinda } else if calc.even(y) { luma(248) })
#show table.cell.where(y: 0): set text(fill: white, weight: "bold")
#show table: set text(size: 9pt)
#show table: set par(justify: false)
#show figure.caption: set text(size: 8.5pt, fill: gris)
#let captura(ruta, pie, ancho: 100%) = figure(image("../img/" + ruta, width: ancho), caption: pie)
#let nota(cuerpo) = block(fill: guinda-claro, inset: 9pt, radius: 3pt, width: 100%,
  stroke: (left: 2.5pt + guinda), cuerpo)

// ---------------------------------------------------------------- portada
#page(margin: 0pt, header: none, footer: none)[
  #block(width: 100%, height: 9.5cm, fill: guinda, inset: (x: 2.2cm, y: 2cm))[
    #set text(fill: white)
    #text(size: 10pt, tracking: 2pt)[UNIVERSIDAD NACIONAL DE INGENIERÍA]
    #v(1fr)
    #text(size: 30pt, weight: "bold")[Simulador de SO]
    #v(2pt)
    #text(size: 16pt)[Gestión de Procesos y Memoria]
    #v(14pt)
    #text(size: 13pt, tracking: 1pt)[MANUAL DE USO]
  ]
  #block(inset: (x: 2.2cm, y: 1.2cm), width: 100%)[
    #grid(columns: (auto, 1fr), column-gutter: 14pt, row-gutter: 9pt,
      text(fill: gris)[Curso], [SI421U Arquitectura de Computador y Sistemas Operativos],
      text(fill: gris)[Profesor], [Carlos Nelson Ramos Montes],
      text(fill: gris)[Ciclo], [2026-II],
      text(fill: gris)[Fecha], [Diciembre de 2026],
    )
    #v(18pt)
    #text(fill: guinda, weight: "bold")[Integrantes]
    #v(4pt)
    #table(columns: (auto, 1fr),
      table.header[Integrante][Rol / módulo],
      [Fernando], [Núcleo: PCB y estados, reloj y manejadores de interrupciones],
      [Percy], [Planificación: FCFS, SJF y Round Robin, dispatcher y cambios de contexto],
      [Angel], [Memoria: paginación, mapa de frames, FIFO y LRU],
      [Paolo], [Escenarios y configuración, métricas y matriz de combinaciones],
      [Sotelo], [Interfaz en vivo y manual de uso],
    )
    #v(1fr)
    #text(size: 9pt, fill: gris)[Repositorio: github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria]
  ]
]

#outline(title: [Contenido], depth: 1, indent: auto)
#pagebreak()

// ---------------------------------------------------------------- 1
= Qué hace el simulador

El simulador emula cómo un sistema operativo gestiona *procesos* y *memoria*. Cada paso queda registrado en un log transaccional y los algoritmos se ejecutan como respuesta a *interrupciones*, igual que en un sistema operativo real.

- *Planificación de la CPU:* FCFS, SJF (no expropiativo o expropiativo, también llamado SRTF) y Round Robin con quantum configurable. El _scheduler_ elige el proceso y el _dispatcher_ hace el cambio de contexto.
- *Estados del proceso (PCB):* NUEVO, LISTO, EJECUCION, BLOQUEADO, SUSPENDIDO y TERMINADO.
- *Memoria paginada:* frames de tamaño fijo, frames reservados para el SO, fallos de página y reemplazo FIFO o LRU.
- *Interrupciones:* llegada de proceso, fallo de página, solicitud y fin de E/S, fin de quantum (timer), fin de proceso, división entre cero y señales `KILL`, `STOP` y `CONT`.

El tiempo avanza en *ticks*. En cada tick el reloj atiende las interrupciones pendientes por prioridad, el scheduler asigna la CPU si está libre y el proceso en ejecución trabaja un tick.

// ---------------------------------------------------------------- 2
= Requisitos e instalación

== Requisitos
- *Python 3.10 o superior.* La interfaz usa *Tkinter*, que viene incluido en el instalador de python.org para Windows y macOS.
- *Git*, solo para clonar el repositorio. También se puede descargar como ZIP desde GitHub (*Code › Download ZIP*).
- No hay que instalar paquetes adicionales: el simulador solo usa la biblioteca estándar de Python.

== Pasos
+ Clonar el repositorio y entrar a la carpeta:
  ```
  git clone https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria.git
  cd Simulador-SO_Gestion_de_Procesos_y_Memoria
  ```
+ Crear y activar el entorno virtual. En Windows (PowerShell):
  ```
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```
  En Linux o macOS:
  ```
  python3 -m venv .venv
  source .venv/bin/activate
  ```
+ Instalar las dependencias (la lista está vacía, pero el paso deja el entorno listo si se agregan en el futuro):
  ```
  pip install -r requirements.txt
  ```
+ Comprobar que todo funciona corriendo las pruebas. Debe terminar con `OK`:
  ```
  python -m unittest discover tests
  ```

#nota[*Linux:* algunas distribuciones separan Tkinter de Python. Si al abrir la interfaz aparece un aviso de que falta Tkinter, instala el paquete de Tk de tu distribución (por ejemplo `python3-tk` en Debian/Ubuntu o `tk` en Arch).]

// ---------------------------------------------------------------- 3
= Abrir la interfaz en vivo

Desde la carpeta del proyecto, con el entorno virtual activado:
```
python src/interfaz.py
```
Se abre con el escenario `es_y_senales.json`. Para abrir otro escenario directamente:
```
python src/interfaz.py escenarios/memoria_justa.json
```
La ventana se abre maximizada. Funciona desde 1100 × 720 píxeles, pero se aprovecha mejor en una pantalla de 1920 × 1080 o mayor.

// ---------------------------------------------------------------- 4
= Vista general de la ventana

#captura("vista_general_numerada.png", [Vista general de la interfaz, con cada zona numerada (escenario `es_y_senales.json` en el tick 11).])

#table(columns: (auto, auto, 1fr),
  table.header[N.º][Zona][Para qué sirve],
  [1], [Barra superior], [Escenario abierto, estado de la simulación, tick actual y controles (iniciar, pausar, paso, reiniciar, velocidad).],
  [2], [Configuración], [Escenario, algoritmo, quantum, costo de carga de página, memoria (N, T, K), reemplazo, y los botones para agregar, quitar y guardar procesos.],
  [3], [CPU], [Proceso en ejecución, quantum restante y colas de listos, bloqueados y suspendidos.],
  [4], [Métricas], [Cambios de contexto, fallos de página, uso de CPU, rendimiento y tiempos promedio.],
  [5], [Línea de tiempo], [Estado de cada proceso en cada tick, quién usó la CPU y las interrupciones de cada tick.],
  [6], [Mapa de frames], [Cada frame de memoria física: rango de direcciones, dueño (SO o proceso), página y estado.],
  [7], [Tabla de PCB], [El bloque de control de cada proceso.],
  [8], [Log paso a paso], [Todos los eventos del sistema en orden, con filtro por componente.],
)
Todas las zonas se actualizan en cada tick, mientras la simulación corre.

// ---------------------------------------------------------------- 5
= Barra superior: controles de ejecución

#captura("barra.png", [Barra superior.])

#table(columns: (auto, 1fr, auto),
  table.header[Control][Qué hace][Atajo],
  [*Iniciar / Pausar*], [Corre la simulación tick a tick a la velocidad elegida, o la detiene.], [Espacio],
  [*Paso*], [Avanza exactamente un tick. Si estaba corriendo, primero la pausa.], [Flecha derecha],
  [*Reiniciar*], [Vuelve al tick 0 con la misma configuración.], [Ctrl + R],
  [*Velocidad*], [De 1 a 30 ticks por segundo. Se puede cambiar mientras corre.], [—],
)

El número grande *TICK* es el último tick procesado. Muestra `---` antes de empezar. El indicador de estado puede mostrar:

#table(columns: (auto, 1fr),
  table.header[Estado][Significado],
  [LISTA PARA INICIAR], [Recién cargada o reiniciada, todavía en el tick 0.],
  [EN EJECUCIÓN], [Avanzando sola a la velocidad elegida.],
  [PAUSADA], [Detenida a mitad; se puede seguir con Iniciar o con Paso.],
  [TERMINADA], [Todos los procesos terminaron (por fin normal, `KILL` o error).],
  [ESTANCADA], [Ya nada puede cambiar. Por ejemplo, un proceso quedó suspendido con `STOP` y no hay ningún `CONT` programado.],
  [LÍMITE DE TICKS ALCANZADO], [Se llegó a `max_ticks` del escenario (por defecto 10 000) sin terminar.],
)

Cuando la simulación termina, *Iniciar* y *Paso* se desactivan. Para volver a verla, usa *Reiniciar*.

#captura("simulacion_terminada.png", [Simulación terminada (`error_div_cero.json`): P2 terminó por división entre cero, marcado `(ERR)` en la tabla de PCB.])

// ---------------------------------------------------------------- 6
= Panel de configuración

#grid(columns: (4.6cm, 1fr), column-gutter: 14pt,
  captura("configuracion.png", [Panel de configuración.]),
  [
    #table(columns: (auto, 1fr),
      table.header[Opción][Valores y efecto],
      [*Escenario*], [Los archivos de `escenarios/`, o cualquier `.json` con *Abrir…*. Carga procesos, señales y configuración, y reinicia.],
      [*Algoritmo*], [FCFS, SJF o RR: política de planificación de la CPU. En SJF, a igual ráfaga restante gana el que entró antes a listos (columna *Prio.* del PCB).],
      [*Modo expropiativo (SRTF)*], [Solo con SJF. Si llega a LISTO un proceso con ráfaga restante _estrictamente menor_ que la del que está en CPU, este se expropia y vuelve a LISTO. Con FCFS y RR se desactiva. En el JSON es `"expropiativo": true`.],
      [*Quantum*], [Entero ≥ 1, solo RR. Ticks seguidos en la CPU antes del `TIMER`. Con FCFS y SJF se desactiva. Vacío = 2.],
      [*Carga pág.*], [Entero ≥ 1. Ticks que tarda en cargarse una página tras un fallo; mientras tanto el proceso está BLOQUEADO.],
      [*N*], [Entero ≥ 2. Número total de frames de la memoria física.],
      [*T*], [Entero ≥ 1. Tamaño de cada frame o página, en direcciones.],
      [*K (SO)*], [Entero ≥ 0 y menor que N. Frames reservados para el SO; los procesos usan N − K.],
      [*Reemplazo*], [FIFO (sale la página que entró primero) o LRU (sale la que se usó hace más tiempo).],
    )
  ],
)

*Al cambiar de escenario*, el formulario toma la configuración del archivo. *Para probar otra configuración*, cambia los valores y pulsa *APLICAR Y REINICIAR*: la simulación vuelve al tick 0 con los nuevos parámetros. Mientras no pulses el botón, los cambios no afectan la simulación en curso.

#grid(columns: (1fr, 4.2cm), column-gutter: 14pt,
  [
    Si un valor no es válido, aparece un mensaje debajo del botón (en ámbar) que explica qué falla, y la simulación sigue como estaba. En el ejemplo de la derecha se pidió K = 6 con N = 6: no quedaría ningún frame para los procesos.

    Más abajo está la sección *Procesos* (ver la sección siguiente) y, al final, la descripción del escenario y sus señales programadas.
  ],
  captura("error_configuracion.png", [Mensaje de error de configuración.]),
)

// ---------------------------------------------------------------- 7
= Agregar, quitar y guardar procesos

La sección *\/\/ PROCESOS* del panel de configuración permite cambiar los procesos del escenario sin editar el JSON. A la derecha del título se ve cuántos procesos tiene el escenario. *+ Agregar* abre este formulario:

#grid(columns: (7.4cm, 1fr), column-gutter: 14pt,
  captura("dialogo_agregar.png", [Formulario para agregar procesos.]),
  [
    #table(columns: (auto, 1fr),
      table.header[Campo][Qué es],
      [*PID*], [Número del primer proceso nuevo. Viene propuesto el siguiente libre; los demás siguen en orden.],
      [*Cantidad*], [Cuántos procesos iguales agregar de una vez (hasta 500). Sirve para probar con mucha carga.],
      [*Llegada*], [Tick en que llega el primero.],
      [*Separación*], [Ticks entre una llegada y la siguiente (0 = llegan juntos).],
      [*Ráfaga*], [Ticks de CPU de cada proceso.],
      [*Páginas*], [Páginas de memoria de cada proceso.],
      [*E/S*], [Opcional: tras cuántos ticks de CPU pide una E/S y cuánto dura. Los dos o ninguno.],
    )
  ],
)

- *Antes de empezar* (tick 0), los procesos se suman al escenario y la simulación queda lista para iniciar.
- *Con la simulación en marcha*, los procesos *entran en vivo, sin reiniciar*: la simulación se pausa, y al aceptar los procesos nuevos aparecen en la tabla de PCB y llegan cuando les toca. Por eso deben llegar en el tick actual o después; el formulario lo indica arriba. Funciona incluso si la simulación ya había terminado: vuelve a quedar pausada, con trabajo pendiente.
- Si un dato no es válido (PID repetido, llegada en el pasado, E/S incompleta…), el formulario muestra el motivo y no se cierra.

#captura("procesos_agregados.png", [Tres procesos agregados en vivo en el tick 6 (P4, P5 y P6).])

*− Quitar* elige un proceso de la lista y lo saca del escenario junto con sus señales. Como cambia todo lo que ya pasó, la simulación vuelve al tick 0. El escenario debe conservar al menos un proceso.

*Guardar…* guarda el escenario como archivo JSON, con los procesos actuales y la configuración que está corriendo. Así los cambios no se pierden y el archivo se puede volver a abrir con *Abrir…*. Mientras haya cambios sin guardar, la barra superior muestra `· modificado` junto al nombre del escenario. *Reiniciar* y *Aplicar y reiniciar* conservan los procesos agregados. El modo expropiativo (SRTF) también se guarda (`"expropiativo": true` en la configuración del archivo).

// ---------------------------------------------------------------- 7b
= CPU y colas

#captura("cpu.png", [Panel de la CPU.], ancho: 60%)

- *Recuadro grande:* proceso que usó la CPU en el último tick, o `—` si la CPU estuvo libre.
- *Quantum restante:* ticks que le quedan al proceso antes del `TIMER` (solo RR). Con FCFS y SJF dice "sin quantum".
- *Detalle:* contador de programa (PC), ráfaga restante y página que usará en su próximo tick.
- *Cola de listos:* procesos en estado LISTO, *en el orden en que el scheduler los elegiría*. En SJF el orden va de menor a mayor ráfaga restante.
- *Bloqueados:* procesos esperando una E/S o la carga de una página.
- *Suspendidos:* procesos detenidos con la señal `STOP`.

Si hay más de 10 procesos en una cola, se muestran los 10 primeros y un `+N` con el resto.

// ---------------------------------------------------------------- 8
= Métricas

#captura("metricas.png", [Tarjetas de métricas.])

#table(columns: (auto, 1fr),
  table.header[Métrica][Cómo se calcula],
  [*Cambios contexto*], [Veces que el dispatcher cambió de un proceso a otro distinto. Debajo se ve el último cambio (saliente → entrante y tick). Con SRTF, además, cuántos fueron expropiaciones (`exprop.`).],
  [*Fallos de página*], [Accesos a páginas que no estaban en memoria. Debajo: cuántas páginas se desalojaron (reemplazos) y la política usada.],
  [*Uso de CPU*], [Ticks útiles / tiempo total. Debajo: ticks útiles, ticks perdidos (la CPU estaba ocupada pero el proceso tuvo un fallo de página) y ticks ociosos (CPU libre).],
  [*Rendimiento*], [Procesos completados normalmente / tiempo total.],
  [*Espera prom.*], [Promedio de ticks que cada proceso pasó en LISTO.],
  [*Retorno prom.*], [Promedio de fin − llegada de los procesos que ya terminaron.],
  [*Respuesta prom.*], [Promedio de primera vez en CPU − llegada.],
  [*Terminados*], [Procesos completados / total. Debajo: cuántos terminaron por `KILL` y cuántos por error (`DIV_ZERO`).],
)

Mientras la simulación corre, el tiempo total es el tick actual, así que las métricas son parciales. `—` significa que todavía no hay datos, por ejemplo cuando ningún proceso terminó y no hay retorno.

// ---------------------------------------------------------------- 9
= Línea de tiempo

#captura("linea_tiempo.png", [Línea de tiempo con el detalle del tick 8 (mouse encima).])

Cada columna es un tick, y la última columna es el tick actual (con su número en blanco).

- *Fila CPU:* proceso que usó la CPU en ese tick (`—` = libre). Con SRTF, un triángulo rojo en la esquina marca el tick en que un proceso más corto expropió la CPU; al pasar el mouse se lee cuál fue el desalojado.
- *Fila INT:* interrupciones atendidas en ese tick, abreviadas con el número del proceso. Por ejemplo, `PF1` es un fallo de página de P1.
- *Una fila por proceso:* el estado en cada tick, con un color y una letra para distinguirlos aunque no se vean bien los colores.

#grid(columns: (1fr, 1fr), column-gutter: 12pt,
  table(columns: (auto, 1fr),
    table.header[Abrev.][Interrupción],
    [`LL`], [Llegada de proceso],
    [`PF`], [Fallo de página],
    [`IOC`], [Fin de E/S (o de carga de página)],
    [`IOR`], [Solicitud de E/S],
    [`TMR`], [Fin de quantum (timer)],
    [`SIG`], [Señal (`KILL`, `STOP`, `CONT`)],
    [`DV0`], [División entre cero],
    [`FIN`], [Fin de proceso],
  ),
  table(columns: (auto, 1fr),
    table.header[Celda][Estado],
    [Rojo intenso, `E`], [EJECUCION],
    [Guinda, `L`], [LISTO],
    [Gris con borde, `B`], [BLOQUEADO],
    [Ámbar, `S`], [SUSPENDIDO],
    [Vacía], [NUEVO (todavía no llegó)],
    [Punto `·`], [TERMINADO],
  ),
)

*Cómo moverse:*
- *Pasar el mouse* sobre un tick muestra abajo el detalle completo: tick, quién tuvo la CPU y todas sus interrupciones con nombre completo y señal.
- *Rueda del mouse:* sube y baja entre procesos, cuando hay más de los que caben.
- *Shift + rueda* o la barra horizontal: vuelve a ticks anteriores. Mientras no vuelvas al final, la vista no salta al tick actual. Al llegar otra vez al final, vuelve a seguir la simulación.

// ---------------------------------------------------------------- 10
= Mapa de frames

#grid(columns: (6.2cm, 1fr), column-gutter: 14pt,
  captura("mapa_frames.png", [`memoria_justa.json` con N = 6 y LRU.]),
  [
    #table(columns: (auto, 1fr),
      table.header[Columna][Contenido],
      [*Frame*], [Número de frame (0 a N − 1).],
      [*Rango*], [Registro inicial y final: de frame × T a frame × T + T − 1.],
      [*Proceso*], [`SO` para los K frames reservados, el proceso dueño (`P1`, `P2`…) o `libre`.],
      [*Pág.*], [Página del proceso guardada en ese frame.],
      [*Estado*], [`reservado` para el SO, o el estado actual del proceso dueño.],
    )
  ],
)

Arriba a la derecha se ven N, T, K y la política de reemplazo. Cuando un proceso termina, sus frames vuelven a quedar libres. En la captura solo hay 4 frames para tres procesos de 3 páginas, así que hay reemplazos constantes.

// ---------------------------------------------------------------- 11
= Tabla de PCB

#captura("tabla_pcb.png", [Tabla de PCB.])

#table(columns: (auto, 1fr),
  table.header[Columna][Contenido],
  [*PID*], [Identificador del proceso.],
  [*Estado*], [Estado actual. El proceso en ejecución aparece resaltado.],
  [*Lleg.*], [Tick de llegada.],
  [*Ráfaga*], [Ticks de CPU que necesita en total.],
  [*Rest.*], [Ticks de CPU que le faltan.],
  [*Prio.*], [Orden en que entró por última vez a la cola de listos (0, 1, 2…; menor = entró antes). La asigna el scheduler y SJF la usa para desempatar. `—` = todavía no llegó.],
  [*PC*], [Contador de programa guardado en su último cambio de contexto.],
  [*Tabla de páginas*], [Páginas cargadas en memoria, en formato página→frame.],
  [*Espera*], [Ticks acumulados en LISTO.],
  [*1ª CPU*], [Tick en que usó la CPU por primera vez.],
  [*Fin*], [Tick en que terminó. `(KILL)` = terminado por señal y `(ERR)` = terminado por división entre cero.],
)

// ---------------------------------------------------------------- 12
= Log paso a paso

#captura("log.png", [Log paso a paso.])

Cada línea es un evento del log transaccional: número de evento, tick, componente que lo generó y descripción. Las líneas se agregan en vivo, la última queda resaltada y la vista baja sola mientras estés al final.

#table(columns: (auto, 1fr),
  table.header[Filtro][Qué muestra],
  [*TODO*], [Todos los eventos.],
  [*INT*], [Interrupciones encoladas y atendidas.],
  [*SCHED*], [Cambios de estado de los procesos y decisiones del scheduler.],
  [*DISPATCH*], [Cambios de contexto (PC del proceso saliente y del entrante).],
  [*MEMORIA*], [Frames asignados, liberados y reemplazos de página.],
  [*RELOJ*], [La foto de cada tick: quién está en la CPU y cómo están las colas.],
  [*KERNEL*], [Interrupciones ignoradas, por ejemplo un `TIMER` de un proceso que ya dejó la CPU.],
)

#captura("log_filtro_memoria.png", [Log filtrado por MEMORIA: asignaciones y reemplazos de páginas.])

// ---------------------------------------------------------------- 13
= Escenarios

Un escenario es un archivo JSON con los procesos, las señales programadas y la configuración inicial. Vienen incluidos:

#table(columns: (auto, 1fr, auto),
  table.header[Archivo][Qué muestra][Configuración inicial],
  [`basico.json`], [4 procesos de CPU pura. Sirve para comparar FCFS, SJF y RR sin E/S ni reemplazos.], [FCFS, N = 16, FIFO],
  [`es_y_senales.json`], [E/S, y las señales `STOP`, `CONT` y `KILL`.], [RR q = 3, N = 16, FIFO],
  [`memoria_justa.json`], [Tres procesos con referencias de página propias. Con pocos frames hay reemplazos.], [RR q = 3, N = 16, FIFO],
  [`belady.json`], [La anomalía de Belady con FIFO.], [FCFS, N = 5, FIFO],
  [`srtf_clasico.json`], [El caso clásico de SJF expropiativo (SRTF): expropiaciones en los ticks 4 y 7.], [SJF expropiativo, N = 16, FIFO],
  [`error_div_cero.json`], [Un proceso termina por división entre cero y los demás siguen.], [FCFS, N = 16, FIFO],
)

*Crear un escenario propio.* Solo `procesos` es obligatorio. Ejemplo mínimo:
```json
{
  "nombre": "Mi escenario",
  "configuracion": {"algoritmo": "RR", "quantum": 2},
  "procesos": [
    {"pid": 1, "llegada": 0, "rafaga": 6, "paginas": 2,
     "eventos_es": [{"tick_cpu": 3, "duracion": 2}]},
    {"pid": 2, "llegada": 1, "rafaga": 4, "paginas": 1, "error": {"tick_cpu": 2}}
  ],
  "senales": [{"tick": 5, "pid": 1, "senal": "STOP"},
              {"tick": 9, "pid": 1, "senal": "CONT"}]
}
```
Guárdalo en `escenarios/` para que aparezca en la lista, o ábrelo desde cualquier carpeta con *Abrir…*. También se puede partir de un escenario existente, sumarle procesos con *+ Agregar* y guardarlo con *Guardar…* (sección 7). Si el archivo tiene un error (clave desconocida, valor imposible, JSON mal formado), la interfaz muestra un mensaje que dice exactamente qué campo falla y sigue con el escenario anterior. El formato completo está en `docs/escenarios.md`.

// ---------------------------------------------------------------- 14
= Recorridos guiados

== A. Comparar algoritmos de planificación (`basico.json`)
+ Elige `basico.json`, deja FCFS y pulsa *Iniciar* hasta que termine. La espera promedio queda en *11.75*.
+ Elige *SJF*, *APLICAR Y REINICIAR* e *Iniciar*: la espera baja a *7.50*, porque los procesos cortos pasan primero.
+ Elige *RR* con quantum 2: la espera sube a *15.50* y los cambios de contexto suben de 11 a *19*. Con quantum 4 quedan 13.25 de espera y 13 cambios.

En la línea de tiempo se ve cómo RR intercala los procesos y FCFS los ejecuta uno detrás de otro.

== B. Reemplazo de páginas y anomalía de Belady (`belady.json`)
+ Con N = 5 y FIFO (3 frames de usuario), corre la simulación: *9 fallos* de página.
+ Cambia N a *6* (4 frames de usuario) y aplica: *10 fallos*. Con más memoria hay _más_ fallos: esa es la anomalía de Belady.
+ Cambia a *LRU* y repite con N = 5 y N = 6: *10 y 8 fallos*. LRU no tiene esta anomalía.

Sigue el filtro *MEMORIA* del log para ver qué página sale en cada reemplazo.

== C. E/S y señales (`es_y_senales.json`)
+ Avanza con *Paso* hasta el tick 8: P2 recibe `STOP` y pasa a SUSPENDIDO (celdas `S` ámbar).
+ En el tick 12, P3 recibe `KILL`: su fila termina y en la tabla de PCB aparece `(KILL)`.
+ En el tick 14, `CONT` reanuda a P2. Pasa el mouse sobre esos ticks para ver las señales en la fila INT.

== D. Presión de memoria (`memoria_justa.json`, RR q = 3)
#table(columns: (auto, 1fr, 1fr),
  table.header[N][FIFO: fallos / tiempo total][LRU: fallos / tiempo total],
  [16], [9 / 36], [9 / 36],
  [8], [21 / 48], [20 / 47],
  [6], [27 / 55], [27 / 55],
)
Con memoria suficiente, la política de reemplazo no importa. Con poca memoria, cada fallo bloquea al proceso y el tiempo total crece. Una página recién cargada queda protegida hasta que su proceso la usa, así que los procesos no se roban las páginas entre sí y la simulación siempre avanza (en el log aparece `SIN_FRAME` cuando un proceso tiene que esperar a que se libere un frame).

== E. SJF expropiativo (SRTF)

Elige `srtf_clasico.json`, que ya viene con SJF expropiativo marcado (el caso clásico de clase: P1 llega en 0 con ráfaga 7, P2 en 2 con ráfaga 4, P3 en 4 con ráfaga 1 y P4 en 5 con ráfaga 4).

+ Desmarca *Modo expropiativo (SRTF)*, pulsa *APLICAR Y REINICIAR* e *Iniciar*: con SJF normal la espera promedio es *6.25* y hay *6* cambios de contexto.
+ Vuelve a marcar la casilla, aplica e inicia. La espera baja a *4.25*, la respuesta promedio a *1.25* y los cambios de contexto suben a *9*, de los cuales *2* son expropiaciones.
+ En la línea de tiempo, las marcas de los ticks 4 y 7 son las expropiaciones: P3 (ráfaga 1) le quita la CPU a P1 y luego P3 se la quita a P2. P1 queda partido en varios bloques de ejecución; por eso con SRTF la espera y la respuesta de un proceso ya no coinciden.

#captura("linea_tiempo_srtf.png", [SRTF: expropiaciones marcadas en la esquina de la fila CPU (ticks 4 y 7).])

Las cifras incluyen los fallos de página iniciales (cada proceso carga su página al empezar), por eso difieren un poco del ejercicio de clase sin memoria (espera 3.0 y 5 cambios).

// ---------------------------------------------------------------- 15
= Uso por consola

Además de la interfaz, el simulador se puede usar desde la terminal:

#table(columns: (1.35fr, 1fr),
  table.header[Comando][Qué hace],
  [`python src/simular.py escenarios/basico.json`], [Corre un escenario completo y muestra la línea de tiempo, la tabla de procesos y las métricas.],
  [`python src/simular.py ... --algoritmo RR --quantum 3 --frames 8 --reemplazo LRU`], [Lo mismo, cambiando la configuración del archivo.],
  [`python src/simular.py ... --log`], [Muestra además el log paso a paso.],
  [`python src/simular.py ... --algoritmo SRTF`], [SJF expropiativo. Con `--no-expropiativo` vuelve a SJF normal.],
  [`python src/simular.py ... --exportar salida.json`], [Guarda las métricas en un archivo JSON.],
  [`python src/generar_matriz.py`], [Corre todas las combinaciones (algoritmo × quantum × memoria × reemplazo) y regenera `docs/combinaciones.md`.],
  [`python src/demo_reloj.py`], [Demo del núcleo por consola.],
  [`python -m unittest discover tests`], [Corre todas las pruebas.],
)

También se puede correr en *Google Colab* con el cuaderno `notebooks/Simulador_SO_Colab.ipynb` (solo por consola: Colab no puede abrir ventanas de Tkinter).

// ---------------------------------------------------------------- 16
= Problemas frecuentes

#table(columns: (auto, 1fr),
  table.header[Problema][Solución],
  [Aviso de que falta Tkinter], [En Windows y macOS, reinstala Python desde python.org dejando marcada la opción _tcl/tk_. En Linux, instala el paquete de Tk de tu distribución.],
  [`python` no se reconoce en Windows], [Usa `py` en lugar de `python`, o reinstala Python marcando _Add python.exe to PATH_.],
  [PowerShell no deja activar el entorno virtual], [Ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a activarlo.],
  [La ventana se ve borrosa en Windows], [La interfaz ya pide nitidez para pantallas escaladas. Si persiste, revisa la escala de pantalla en la configuración de Windows.],
  [Los paneles se ven apretados], [Maximiza la ventana o usa una resolución de al menos 1366 × 768. Las tablas y la línea de tiempo tienen barras de desplazamiento.],
  [El estado dice ESTANCADA], [Un proceso quedó suspendido con `STOP` sin un `CONT` posterior, así que nada más puede pasar. Agrega la señal `CONT` al escenario.],
  [El estado dice LÍMITE DE TICKS ALCANZADO], [La simulación no terminó en `max_ticks` (por defecto 10 000). Con los escenarios normales no debería pasar; si tu escenario es muy largo, sube `max_ticks` en su configuración.],
  [Va más lento que la velocidad elegida], [Con cientos de procesos, cada tick tarda más en dibujarse. Hasta unos 50 procesos va fluido a la velocidad máxima.],
)
