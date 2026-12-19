from __future__ import annotations
import logging
from typing import Callable

class LifecycleManager:
    """Gerencia callbacks de encerramento em ordem inversa à inicialização."""
    def __init__(self, logger: logging.Logger | None = None):
        self._cleanup: list[tuple[str, Callable[[], None]]] = []
        self._closed = False
        self._logger = logger or logging.getLogger("jarvis.lifecycle")

    def register(self, name: str, cleanup: Callable[[], None]) -> None:
        if self._closed:
            raise RuntimeError("Ciclo de vida já encerrado.")
        self._cleanup.append((name, cleanup))

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        while self._cleanup:
            name, cleanup = self._cleanup.pop()
            try:
                cleanup()
            except Exception:
                self._logger.exception("Falha ao encerrar componente: %s", name)
