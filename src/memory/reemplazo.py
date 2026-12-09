from collections import OrderedDict
from typing import Iterable, Optional


class PoliticaReemplazo:
    def __init__(self, algoritmo: str = "FIFO"):
        algo = algoritmo.strip().upper()
        if algo not in ("FIFO", "LRU"):
            raise ValueError(f"Algoritmo de reemplazo no soportado: {algoritmo!r}. Use 'FIFO' o 'LRU'.")
        self.algoritmo = algo
        self._orden: OrderedDict[int, None] = OrderedDict()

    def registrar_carga(self, frame: int) -> None:
        self._orden.pop(frame, None)
        self._orden[frame] = None

    def registrar_acceso(self, frame: int) -> None:
        if self.algoritmo == "LRU" and frame in self._orden:
            self._orden.move_to_end(frame, last=True)

    def liberar_frame(self, frame: int) -> None:
        self._orden.pop(frame, None)

    def elegir_victima(self, excluir: Iterable[int] = ()) -> Optional[int]:
        excluir = set(excluir)
        return next((f for f in self._orden if f not in excluir), None)
