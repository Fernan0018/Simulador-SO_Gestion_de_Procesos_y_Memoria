"""Gestor de memoria paginada con mapa de frames y reemplazo FIFO / LRU.

Bloqueo de páginas en tránsito (lock bit): la página que se asigna en un fallo
queda protegida (frente a los demás procesos) hasta que su dueño la usa por
primera vez. Así no se la puede
reemplazar mientras se carga o mientras el proceso espera en la cola de listos
para usarla; sin esto, con pocos frames y varios procesos, cada uno le quitaba
la página al anterior antes de que la usara y la simulación no terminaba nunca
(thrashing sin salida). Si todos los frames de usuario están protegidos, el
proceso que falla espera (bloqueado el tiempo de una carga) y vuelve a intentar.
La protección no cuenta si el dueño está SUSPENDIDO (un STOP sin CONT no debe
retener frames para siempre) ni si el dueño lleva más de `plazo_bloqueo()` ticks
sin usarla: así un proceso largo que SJF/SRTF nunca elige no bloquea a los demás
(inversión de prioridad). El plazo alcanza de sobra para que, en el régimen de
thrashing, cada dueño use su página antes de que venza.
"""
from typing import Optional

from kernel.interrupts import IntType
from memory.reemplazo import PoliticaReemplazo


class Memoria:
    """Administra frames físicos, tablas de páginas y fallos de página."""

    def __init__(
        self,
        log,
        ic,
        procesos: Optional[dict] = None,
        num_frames: int = 16,
        tamano_frame: int = 4,
        frames_so: int = 2,
        algoritmo: str = "FIFO",
        costo_carga: int = 2,
    ):
        if frames_so < 0 or frames_so >= num_frames:
            raise ValueError("frames_so debe ser >= 0 y menor que num_frames.")
        if tamano_frame <= 0:
            raise ValueError("tamano_frame debe ser positivo.")

        self.log = log
        self.ic = ic
        self.procesos = procesos if procesos is not None else {}
        self.num_frames = num_frames
        self.tamano_frame = tamano_frame
        self.frames_so = frames_so
        self.algoritmo = algoritmo.strip().upper()
        self.costo_carga = max(1, costo_carga)

        # Frame físico i -> None (libre) o tuple (pid, pagina)
        self._frames: list[Optional[tuple[int, int]]] = [None] * num_frames
        self._politica = PoliticaReemplazo(self.algoritmo)
        self.fallos_pagina = 0
        # frame -> (pid, tick): páginas asignadas en un fallo que su dueño aún no usó.
        self._bloqueados: dict[int, tuple[int, int]] = {}

    def _buscar_frame_libre(self) -> Optional[int]:
        """Retorna el índice del primer frame de usuario disponible, o None si está llena."""
        for i in range(self.frames_so, self.num_frames):
            if self._frames[i] is None:
                return i
        return None

    def _sincronizar_tabla_pcb(self, pid: int, pagina: int, frame: Optional[int]) -> None:
        """Actualiza tabla_paginas en el PCB si el proceso existe en self.procesos."""
        pcb = self.procesos.get(pid)
        if pcb is None:
            return
        if pcb.tabla_paginas is None:
            pcb.tabla_paginas = {}
        if frame is None:
            pcb.tabla_paginas.pop(pagina, None)
        else:
            pcb.tabla_paginas[pagina] = frame

    def acceder(self, tick: int, pid: int, pagina: int) -> bool:
        """Consulta si (pid, pagina) está en RAM. Si no, asigna/reemplaza y levanta PAGE_FAULT."""
        # 1. Verificar hit en RAM
        for frame_idx in range(self.frames_so, self.num_frames):
            if self._frames[frame_idx] == (pid, pagina):
                self._politica.registrar_acceso(frame_idx)
                self._bloqueados.pop(frame_idx, None)     # ya la usó: se puede reemplazar
                return True

        # 2. Fallo de página (Page Fault)
        self.fallos_pagina += 1
        frame_destino = self._buscar_frame_libre()

        # 3. Si no hay frames libres, seleccionar víctima con FIFO / LRU
        if frame_destino is None:
            frame_destino = self._politica.elegir_victima(excluir=self._frames_protegidos(pid, tick))
            if frame_destino is None:
                # Todos los frames tienen páginas en tránsito: espera y reintenta.
                self.log.log(
                    tick,
                    "MEMORIA",
                    f"Sin frame para P{pid} (página {pagina}): todos tienen páginas en carga; "
                    f"espera y reintenta",
                    evento="SIN_FRAME",
                    pid=pid,
                    pagina=pagina,
                )
                self.ic.raise_int(tick, IntType.PAGE_FAULT, pid=pid, pagina=pagina)
                return False

            victima = self._frames[frame_destino]
            if victima is not None:
                pid_victima, pag_victima = victima
                self._sincronizar_tabla_pcb(pid_victima, pag_victima, None)
                self.log.log(
                    tick,
                    "MEMORIA",
                    f"Reemplazo ({self.algoritmo}) en frame {frame_destino}: sale P{pid_victima} pág {pag_victima}, entra P{pid} pág {pagina}",
                    evento="REEMPLAZO_PAGINA",
                    pid=pid,
                    frame=frame_destino,
                    pagina=pagina,
                    victima_pid=pid_victima,
                    victima_pagina=pag_victima,
                    algoritmo=self.algoritmo,
                )

        # 4. Asignar frame y actualizar estructuras
        self._frames[frame_destino] = (pid, pagina)
        self._bloqueados[frame_destino] = (pid, tick)
        self._politica.registrar_carga(frame_destino)
        self._sincronizar_tabla_pcb(pid, pagina, frame_destino)

        self.log.log(
            tick,
            "MEMORIA",
            f"Frame {frame_destino} asignado a P{pid} (página {pagina})",
            evento="FRAME_ASIGNADO",
            pid=pid,
            frame=frame_destino,
            pagina=pagina,
        )

        # 5. Levantar interrupción PAGE_FAULT con la firma exacta del contrato
        self.ic.raise_int(tick, IntType.PAGE_FAULT, pid=pid, pagina=pagina)
        return False

    def liberar(self, tick: int, pid: int) -> None:
        """Libera todos los frames pertenecientes a pid (idempotente)."""
        pcb = self.procesos.get(pid)
        if pcb is not None and isinstance(pcb.tabla_paginas, dict):
            pcb.tabla_paginas.clear()

        for frame_idx in range(self.frames_so, self.num_frames):
            ocupante = self._frames[frame_idx]
            if ocupante is not None and ocupante[0] == pid:
                _, pagina_liberada = ocupante
                self._frames[frame_idx] = None
                self._bloqueados.pop(frame_idx, None)
                self._politica.liberar_frame(frame_idx)
                self.log.log(
                    tick,
                    "MEMORIA",
                    f"Frame {frame_idx} liberado (pertenecía a P{pid}, página {pagina_liberada})",
                    evento="FRAME_LIBERADO",
                    pid=pid,
                    frame=frame_idx,
                    pagina=pagina_liberada,
                )

    def plazo_bloqueo(self) -> int:
        """Ticks que una página recién cargada queda protegida como máximo."""
        return self.costo_carga + 2 * len(self.procesos) + 2

    def _frames_protegidos(self, solicitante: int, tick: int) -> set:
        """Frames con páginas en tránsito de *otros* procesos que todavía pueden usarlas."""
        protegidos = set()
        plazo = self.plazo_bloqueo()
        for frame, (pid, desde) in self._bloqueados.items():
            if pid == solicitante or tick - desde > plazo:
                continue
            pcb = self.procesos.get(pid)
            estado = getattr(getattr(pcb, "estado", None), "value", None)
            if estado not in ("SUSPENDIDO", "TERMINADO"):
                protegidos.add(frame)
        return protegidos

    def mapa_frames(self) -> list[dict]:
        """Devuelve la representación tabular de todos los frames físicos."""
        filas = []
        for i in range(self.num_frames):
            inicio = i * self.tamano_frame
            fin = (i + 1) * self.tamano_frame - 1

            if i < self.frames_so:
                proceso = "SO"
                pagina = None
                estado = None
            elif self._frames[i] is None:
                proceso = "SO (libre)"
                pagina = None
                estado = None
            else:
                pid, pagina = self._frames[i]
                proceso = f"P{pid}"
                pcb = self.procesos.get(pid)
                estado = pcb.estado.value if pcb is not None else None

            filas.append(
                {
                    "frame": i,
                    "inicio": inicio,
                    "fin": fin,
                    "proceso": proceso,
                    "pagina": pagina,
                    "estado": estado,
                }
            )
        return filas