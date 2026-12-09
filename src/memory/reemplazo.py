"""Políticas de reemplazo de páginas (FIFO y LRU)."""
from collections import OrderedDict
from typing import Iterable, Optional


class PoliticaReemplazo:
    """Administra el orden de uso/carga de los frames ocupados por procesos."""

    def __init__(self, algoritmo: str = "FIFO"):
        algo = algoritmo.strip().upper()
        if algo not in ("FIFO", "LRU"):
            raise ValueError(f"Algoritmo de reemplazo no soportado: {algoritmo!r}. Use 'FIFO' o 'LRU'.")
        self.algoritmo = algo
        # Mantiene frame -> None en orden de carga (FIFO) o de último acceso (LRU)
        self._orden: OrderedDict[int, None] = OrderedDict()

    def registrar_carga(self, frame: int) -> None:
        """Registra que un frame acaba de recibir una página nueva."""
        self._orden.pop(frame, None)
        self._orden[frame] = None

    def registrar_acceso(self, frame: int) -> None:
        """Actualiza el orden al acceder a una página ya cargada (solo afecta a LRU)."""
        if self.algoritmo == "LRU" and frame in self._orden:
            self._orden.move_to_end(frame, last=True)

    def liberar_frame(self, frame: int) -> None:
        """Elimina un frame del seguimiento cuando se libera."""
        self._orden.pop(frame, None)

    def elegir_victima(self, excluir: Iterable[int] = ()) -> Optional[int]:
        """Devuelve el número de frame víctima según FIFO o LRU (sin quitarlo aún).

        `excluir`: frames que no se pueden reemplazar (páginas bloqueadas mientras se
        cargan). Devuelve None si no queda ningún candidato.
        """
        excluir = set(excluir)
        # El primero del OrderedDict es siempre el más antiguo (FIFO) o el menos usado (LRU)
        return next((f for f in self._orden if f not in excluir), None)