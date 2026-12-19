from __future__ import annotations
from typing import Protocol, runtime_checkable

@runtime_checkable
class LifecycleComponent(Protocol):
    def start(self) -> None: ...
    def stop(self) -> None: ...
