from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class Evento:
    n: int
    tick: int
    componente: str
    mensaje: str
    evento: Optional[str] = None
    pid: Optional[int] = None
    antes: Optional[str] = None
    despues: Optional[str] = None
    datos: dict = field(default_factory=dict)

    def __str__(self):
        return f"[#{self.n:03d} t={self.tick:03d}] {self.componente:<10} {self.mensaje}"


class TransactionLog:
    def __init__(self, echo=True):
        self.entries = []
        self.echo = echo
        self._listeners = []

    def subscribe(self, callback: Callable[[Evento], None]):
        self._listeners.append(callback)

    def log(self, tick, component, message, evento=None, pid=None,
            antes=None, despues=None, **datos):
        e = Evento(len(self.entries) + 1, tick, component, message,
                   evento, pid, antes, despues, datos)
        self.entries.append(e)
        if self.echo:
            print(e)
        for callback in self._listeners:
            callback(e)
        return e
