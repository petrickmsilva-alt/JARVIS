from __future__ import annotations
from typing import Protocol, runtime_checkable

@runtime_checkable
class AIProvider(Protocol):
    """Contrato comum dos provedores de linguagem."""
    name: str
    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> str: ...
    def close(self) -> None: ...
