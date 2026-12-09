# Manual de instalación — Simulador de SO: Gestión de Procesos y Memoria

Este manual explica cómo dejar el simulador funcionando desde cero en **Windows, Linux y macOS**, tanto con Git como sin Git, con conexión o sin ella. Al terminar, el lector debe poder abrir la interfaz en vivo, correr un escenario por consola y ejecutar la suite de pruebas.

> Manual de uso (pantallas, opciones y recorridos): [`manual_de_uso.md`](manual_de_uso.md) · [PDF](manual/manual_de_uso.pdf).

**Contenido**

1. [Qué se instala realmente](#1-qué-se-instala-realmente)
2. [Requisitos](#2-requisitos)
3. [Comprobaciones previas](#3-comprobaciones-previas)
4. [Instalación en Windows 10/11](#4-instalación-en-windows-1011)
5. [Instalación en Linux](#5-instalación-en-linux)
6. [Instalación en macOS](#6-instalación-en-macos)
7. [Instalación sin Git (ZIP)](#7-instalación-sin-git-zip)
8. [Instalación sin internet](#8-instalación-sin-internet)
9. [Instalación en Google Colab](#9-instalación-en-google-colab)
10. [Verificación de la instalación](#10-verificación-de-la-instalación)
11. [Actualizar y desinstalar](#11-actualizar-y-desinstalar)
12. [Problemas frecuentes](#12-problemas-frecuentes)
13. [Referencia rápida de comandos](#13-referencia-rápida-de-comandos)
14. [Lista de comprobación final](#14-lista-de-comprobación-final)

---

## 1. Qué se instala realmente

El simulador es **Python puro**: no usa bibliotecas externas, bases de datos ni servicios. La carpeta `requirements.txt` está vacía a propósito. Lo único que se instala en la máquina es:

| Componente | ¿Obligatorio? | Para qué |
|---|---|---|
| Python 3.10 o superior | Sí | Ejecutar el simulador |
| Tkinter | Solo para la interfaz | Dibujar la ventana en vivo |
| Git | No | Clonar y actualizar el proyecto (también se puede bajar en ZIP) |

El proyecto versionado pesa **alrededor de 2,6 MB** y se compone de código, documentación, escenarios JSON y capturas. No se escribe nada en el registro del sistema ni se instalan servicios: todo vive dentro de la carpeta del proyecto y del entorno virtual `.venv`.

## 2. Requisitos

### 2.1 Hardware

| Recurso | Mínimo | Recomendado |
|---|---|---|
| RAM | 2 GB libres | 4 GB o más |
| Disco | 50 MB libres | 200 MB (entorno virtual y caché) |
| Pantalla | 1100 × 720 px | 1920 × 1080 px |
| CPU | Cualquiera de 64 bits | — |

La interfaz funciona desde 1100 × 720 píxeles, pero se aprovecha mejor en pantalla completa.

### 2.2 Software

- **Python 3.10 o superior.** El proyecto se probó con Python 3.14.6.
- **Tkinter**, incluido en el instalador oficial de python.org para Windows y macOS. En Linux suele venir en un paquete aparte.
- **Git** (opcional), solo para clonar y actualizar.
- Sistema operativo de 64 bits: Windows 10/11, macOS 12 o superior, o una distribución Linux con entorno gráfico.

> No hace falta instalar `pip`, `virtualenv`, `numpy`, `pandas` ni nada similar. `pip` viene con Python y el entorno virtual es una buena práctica, no un requisito del programa.

### 2.3 Matriz de compatibilidad

| Sistema | Estado | Notas |
|---|---|---|
| Windows 10/11 | Compatible | Instalador de python.org; Tkinter incluido |
| macOS 12+ | Compatible | python.org o Homebrew; Tkinter puede requerir `python-tk` |
| Ubuntu / Debian | Compatible | Paquetes `python3`, `python3-venv`, `python3-tk` |
| Fedora | Compatible | Paquete `python3-tkinter` |
| Arch / Manjaro | Compatible | Paquetes `python` y `tk` |
| WSL 2 | Parcial | Consola sí; interfaz solo con WSLg o servidor X |
| Servidor sin pantalla | Parcial | Consola, escenarios y matriz; interfaz no |
| Google Colab | Parcial | Consola y cuaderno; interfaz Tkinter no |

## 3. Comprobaciones previas

Abre una terminal (PowerShell en Windows, Terminal en macOS/Linux) y ejecuta:

```
python --version
```

Debe responder `Python 3.10.x` o superior. En Linux y macOS el comando suele ser `python3`:

```
python3 --version
```

Comprueba que Tkinter esté disponible:

```
python -c "import tkinter; print('Tk', tkinter.TkVersion)"
```

Debe imprimir algo como `Tk 8.6`. Si falla con `ModuleNotFoundError`, revisa la sección de [problemas frecuentes](#12-problemas-frecuentes) antes de continuar.

Comprueba Git (solo si vas a clonar):

```
git --version
```

Si algún comando no existe, instala lo que falta en la sección de tu sistema operativo.

## 4. Instalación en Windows 10/11

### 4.1 Instalar Python

1. Entra a <https://www.python.org/downloads/windows/> y descarga el instalador de la última versión estable de 64 bits.
2. Ejecuta el instalador y marca **Add python.exe to PATH** antes de pulsar *Install Now*.
3. Deja activadas las casillas **tcl/tk and IDLE** y **pip** (vienen marcadas por defecto).
4. Al terminar, cierra y vuelve a abrir PowerShell.

Verifica:

```
python --version
py -3 --version
python -c "import tkinter; print('Tk', tkinter.TkVersion)"
```

> Si `python` abre la Microsoft Store en lugar de mostrar la versión, desactiva los alias de ejecución de aplicaciones en *Configuración › Aplicaciones › Alias de ejecución de aplicaciones* y usa el instalador de python.org.

### 4.2 Instalar Git (opcional)

Descarga Git for Windows desde <https://git-scm.com/download/win>, instálalo con las opciones por defecto y verifica con `git --version`. Git Bash es opcional: todos los comandos de este manual funcionan en PowerShell.

### 4.3 Descargar el proyecto

```
git clone https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria.git
cd Simulador-SO_Gestion_de_Procesos_y_Memoria
```

### 4.4 Crear el entorno virtual

```
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea el script de activación, habilita la política solo para esa sesión:

```
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

En el símbolo del sistema (`cmd.exe`) la activación es:

```
.venv\Scripts\activate.bat
```

Sabrás que el entorno está activo porque el prompt empieza con `(.venv)`.

### 4.5 Instalar dependencias

```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

El archivo está vacío: el segundo comando termina con `Successfully installed` o sin nada que instalar. Es correcto.

### 4.6 Ejecutar las pruebas

```
python -m unittest discover tests
```

Debe terminar con `OK`. Si tu equipo no tiene pantalla (por ejemplo, una sesión remota sin escritorio), algunas pruebas de interfaz se omiten y el resultado puede ser `OK (skipped=...)`.

### 4.7 Abrir la interfaz

```
python src/interfaz.py
```

Se abre con el escenario `es_y_senales.json`. Para abrir otro:

```
python src/interfaz.py escenarios/memoria_justa.json
```

### 4.8 Crear un acceso directo (opcional)

Crea un archivo `Abrir simulador.bat` en el escritorio con este contenido, ajustando la ruta:

```
@echo off
cd /d "C:\ruta\a\Simulador-SO_Gestion_de_Procesos_y_Memoria"
.venv\Scripts\python.exe src\interfaz.py
```

El acceso directo no necesita activar el entorno: llama directamente al Python del `.venv`.

## 5. Instalación en Linux

### 5.1 Instalar los paquetes del sistema

| Distribución | Comando |
|---|---|
| Debian / Ubuntu | `sudo apt update && sudo apt install python3 python3-venv python3-tk git` |
| Fedora | `sudo dnf install python3 python3-tkinter git` |
| Arch / Manjaro | `sudo pacman -S python tk git` |
| openSUSE | `sudo zypper install python3 python3-tk git` |

Tkinter es el paquete `python3-tk` (Debian/Ubuntu) o `python3-tkinter` (Fedora); sin él la interfaz no abre, aunque la consola sigue funcionando.

### 5.2 Descargar y preparar el proyecto

```
git clone https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria.git
cd Simulador-SO_Gestion_de_Procesos_y_Memoria
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5.3 Verificar y abrir

```
python -m unittest discover tests
python src/interfaz.py
```

Si aparece `No module named tkinter` después de instalar el paquete, comprueba que el Python del entorno virtual sea el mismo para el que instalaste Tk:

```
python -c "import sys; print(sys.executable)"
```

### 5.4 Equipos sin entorno gráfico

En un servidor, contenedor, SSH sin reenvío o WSL sin WSLg, la ventana no puede abrirse. Usa la consola:

```
python src/simular.py escenarios/basico.json
python src/generar_matriz.py
```

Para usar la interfaz de forma remota necesitas un servidor X (X11 forwarding) o WSLg en Windows 11. Si no lo tienes, usa Google Colab para la parte de consola.

## 6. Instalación en macOS

### 6.1 Instalar Python

**Opción A — python.org (recomendada).** Descarga el instalador de <https://www.python.org/downloads/macos/> y ejecútalo. Incluye Tkinter.

**Opción B — Homebrew.**

```
brew install python
brew install python-tk
```

`python-tk` puede estar versionado (por ejemplo, `python-tk@3.13`). Consulta las versiones disponibles con `brew search python-tk` e instala la que corresponda a tu Python.

Verifica:

```
python3 --version
python3 -c "import tkinter; print('Tk', tkinter.TkVersion)"
```

> El `python3` que trae macOS por defecto puede ser 3.9 y no sirve para este proyecto. Si `python3 --version` muestra 3.9, instala una versión nueva con python.org o Homebrew.

### 6.2 Instalar Git

Git suele venir con las Command Line Tools de Xcode. Si no está:

```
xcode-select --install
```

o

```
brew install git
```

### 6.3 Descargar y preparar el proyecto

```
git clone https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria.git
cd Simulador-SO_Gestion_de_Procesos_y_Memoria
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6.4 Verificar y abrir

```
python -m unittest discover tests
python src/interfaz.py
```

Si macOS muestra un aviso de seguridad la primera vez, ábrelo desde *Ajustes del Sistema › Privacidad y seguridad*.

## 7. Instalación sin Git (ZIP)

No necesitas Git para usar el simulador.

1. Entra a <https://github.com/Fernan0018/Simulador-SO_Gestion_de_Procesos_y_Memoria>.
2. Pulsa **Code › Download ZIP**.
3. Descomprime el archivo. La carpeta se llamará `Simulador-SO_Gestion_de_Procesos_y_Memoria-main`.
4. Abre una terminal dentro de esa carpeta.
5. Crea el entorno virtual y ejecuta las pruebas como en tu sistema operativo.

```
python -m venv .venv
```

Windows:

```
.venv\Scripts\Activate.ps1
```

Linux / macOS:

```
source .venv/bin/activate
```

```
pip install -r requirements.txt
python -m unittest discover tests
python src/interfaz.py
```

> El ZIP no incluye el historial de Git. Para actualizar más adelante hay que descargar un ZIP nuevo; con Git basta `git pull`.

## 8. Instalación sin internet

El simulador no descarga nada en tiempo de ejecución. Para instalarlo en un equipo sin conexión:

1. En un equipo con internet, descarga el ZIP del repositorio (o clona y comprime la carpeta, sin `.venv`).
2. Copia el ZIP al equipo destino por USB o red interna.
3. Descomprímelo y abre una terminal dentro de la carpeta.
4. Verifica que Python 3.10+ y Tkinter estén instalados; si no, instálalos con un instalador offline.
5. Ejecuta las pruebas y la interfaz como siempre.

No hace falta `pip install` ni el entorno virtual: al no haber dependencias externas, el Python del sistema es suficiente. El entorno virtual solo aísla el proyecto y evita conflictos con otras herramientas.

## 9. Instalación en Google Colab

La interfaz Tkinter **no funciona en Colab** porque no hay servidor gráfico. El cuaderno `notebooks/Simulador_SO_Colab.ipynb` permite ejecutar escenarios, ver métricas, línea de tiempo y la matriz de combinaciones.

1. Descarga el proyecto como ZIP (**Code › Download ZIP**).
2. Entra a <https://colab.research.google.com> y sube el ZIP en el panel de archivos.
3. Descomprímelo y entra a la carpeta:

   ```python
   !unzip -q Simulador-SO_Gestion_de_Procesos_y_Memoria-main.zip
   %cd Simulador-SO_Gestion_de_Procesos_y_Memoria-main
   ```

4. Abre `notebooks/Simulador_SO_Colab.ipynb` y ejecuta las celdas en orden.

El cuaderno no requiere instalar paquetes: usa la biblioteca estándar igual que el resto del proyecto.

## 10. Verificación de la instalación

Haz esta comprobación completa una sola vez, después de instalar. Todos los comandos se ejecutan **desde la carpeta del proyecto** y con el entorno virtual activado.

### 10.1 Suite de pruebas

```
python -m unittest discover tests
```

Resultado esperado: `Ran 190 tests` y `OK`. En equipos sin pantalla pueden omitirse las pruebas de interfaz; el resto debe pasar.

### 10.2 Demo del núcleo

```
python src/demo_reloj.py
```

Debe mostrar los ticks del escenario y terminar con:

```
Simulación: TERMINADO (tick final 21)
Cambios de contexto: 7
```

y una tabla con P1, P2 y P3 en estado `TERMINADO`.

### 10.3 Escenario por consola

```
python src/simular.py escenarios/basico.json
```

Debe terminar con estas cifras:

```
Tiempo total               : 34 ticks
Uso de CPU                 : 76.5% (26 útiles, 8 perdidos por fallos, 0 ociosos)
Cambios de contexto        : 11
Fallos de página           : 8 (reemplazos: 0)
```

### 10.4 Interfaz en vivo

```
python src/interfaz.py
```

Debe abrir una ventana maximizada con el escenario `es_y_senales.json`, la CPU, las colas, las métricas, la línea de tiempo, el mapa de frames, la tabla de PCB y el log. Pulsa **Iniciar** y comprueba que el tick avanza.

### 10.5 Matriz de combinaciones (opcional)

```
python src/generar_matriz.py
```

Regenera `docs/combinaciones.md`. Tarda unos segundos y no debe lanzar errores.

Si las cinco comprobaciones funcionan, la instalación está completa. El uso detallado de cada pantalla está en el [manual de uso](manual_de_uso.md).

## 11. Actualizar y desinstalar

### 11.1 Actualizar con Git

```
git pull origin main
```

Si hay cambios locales que estorban:

```
git status
git stash
git pull origin main
git stash pop
```

Las dependencias no cambian entre versiones (no hay), así que no hace falta reinstalar el entorno.

### 11.2 Actualizar desde ZIP

Descarga el ZIP nuevo y reemplaza la carpeta. Conserva tus escenarios propios si los guardaste dentro de `escenarios/`.

### 11.3 Desinstalar

1. Desactiva el entorno virtual con `deactivate`.
2. Borra la carpeta del proyecto. El `.venv` está dentro y se elimina con ella.
3. Si quieres, desinstala Python o Git; el simulador no dejó nada más en el sistema.

## 12. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `python: command not found` / `python no se reconoce` | Python no está en el PATH | Reinstala marcando *Add python.exe to PATH* o usa `py -3` en Windows |
| `python` abre la Microsoft Store | Alias de ejecución de Windows | Desactiva el alias en *Configuración › Aplicaciones* o instala desde python.org |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Política de ejecución de PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `No module named tkinter` | Tkinter no está instalado | Linux: `python3-tk` / `python3-tkinter`; macOS: `brew install python-tk`; Windows: reinstala Python con *tcl/tk* |
| `No module named pip` | `pip` no está en el entorno | `python -m ensurepip --upgrade` |
| `python3-venv is not available` (Debian/Ubuntu) | Falta el paquete del entorno virtual | `sudo apt install python3-venv` |
| `ModuleNotFoundError: No module named 'kernel'` | Se ejecutó un script desde dentro de `src/` o con otro directorio actual | Ejecuta `python src/simular.py ...` desde la raíz del proyecto |
| `FileNotFoundError: escenarios/...` | El directorio actual no es la raíz | `cd` a la carpeta que contiene `escenarios/` |
| La ventana no abre y aparece `TclError: no display name` | Sesión sin entorno gráfico | Usa consola, X11 forwarding, WSLg o Colab |
| Los acentos se ven mal o `UnicodeEncodeError` | Consola con codificación antigua | Windows: `chcp 65001`; define `PYTHONIOENCODING=utf-8` |
| `git: command not found` | Git no instalado | Instálalo o usa el ZIP |
| Las pruebas fallan solo en interfaz | Equipo sin pantalla | Es esperado; el resto de la suite debe pasar |
| La matriz tarda mucho | Se están probando todas las combinaciones | Es normal; espera a que termine o corre un escenario suelto |
| `Permission denied` al crear `.venv` | Carpeta protegida o sincronizada | Mueve el proyecto a una carpeta de usuario, por ejemplo `C:\Users\tu-usuario\` |

## 13. Referencia rápida de comandos

| Acción | Comando |
|---|---|
| Ver la versión de Python | `python --version` |
| Comprobar Tkinter | `python -c "import tkinter; print(tkinter.TkVersion)"` |
| Crear entorno virtual | `python -m venv .venv` |
| Activarlo (Windows) | `.venv\Scripts\Activate.ps1` |
| Activarlo (Linux/macOS) | `source .venv/bin/activate` |
| Instalar dependencias | `pip install -r requirements.txt` |
| Correr pruebas | `python -m unittest discover tests` |
| Abrir la interfaz | `python src/interfaz.py` |
| Correr un escenario | `python src/simular.py escenarios/basico.json` |
| Ver el log de un escenario | `python src/simular.py escenarios/basico.json --log` |
| Demo del núcleo | `python src/demo_reloj.py` |
| Regenerar la matriz | `python src/generar_matriz.py` |
| Actualizar con Git | `git pull origin main` |
| Desactivar el entorno | `deactivate` |

## 14. Lista de comprobación final

Marca cada punto antes de dar la instalación por terminada:

- [ ] `python --version` muestra 3.10 o superior.
- [ ] `python -c "import tkinter"` no lanza errores.
- [ ] El proyecto está en una carpeta local (no dentro de un ZIP).
- [ ] El entorno virtual `.venv` existe y se activa.
- [ ] `pip install -r requirements.txt` termina sin errores.
- [ ] `python -m unittest discover tests` termina en `OK`.
- [ ] `python src/demo_reloj.py` termina en el tick 21.
- [ ] `python src/simular.py escenarios/basico.json` reporta 34 ticks y 76,5 % de uso.
- [ ] `python src/interfaz.py` abre la ventana y el botón **Iniciar** avanza el tick.
- [ ] Sabes cómo actualizar (`git pull`) o volver a descargar el ZIP.

Con esto, el simulador queda instalado y verificado. Para aprender a usar cada pantalla, continúa con el [manual de uso](manual_de_uso.md).
