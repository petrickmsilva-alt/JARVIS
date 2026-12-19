from __future__ import annotations

import unicodedata


def normalize_command(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", (value or "").casefold().strip())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    normalized = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in normalized)
    return " ".join(normalized.split())


def approval_intent(value: str) -> str | None:
    """Reconhece confirmações curtas naturais sem aprovar frases ambíguas."""
    normalized = normalize_command(value)
    words = normalized.split()
    if len(words) >= 2 and len(words) % 2 == 0:
        midpoint = len(words) // 2
        if words[:midpoint] == words[midpoint:]:
            normalized = " ".join(words[:midpoint])
    while True:
        reduced = normalized
        for prefix in ("sim ", "eu ", "por favor "):
            if reduced.startswith(prefix):
                reduced = reduced[len(prefix):].strip()
                break
        if reduced == normalized:
            break
        normalized = reduced

    confirmations = {
        "confirmo", "confirmar", "aceito", "aceitar", "autorizo", "autorizar",
        "pode", "pode sim", "pode executar", "pode prosseguir", "prossiga",
        "estou de acordo", "esta autorizado", "esta autorizada",
        "pode fechar", "pode fechar sim", "pode encerrar", "pode encerrar sim",
    }
    cancellations = {
        "cancela", "cancelar", "cancelo", "nao autorizo", "nao aceito",
        "nao confirme", "pare", "parar", "desisto",
    }
    if normalized in confirmations:
        return "confirm"
    if normalized in cancellations:
        return "cancel"
    return None

