from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
import config


def _bounded_float(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(value, maximum))


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuração central imutável; segredos nunca são serializados ou logados."""
    assistant_name: str
    base_dir: Path
    database_path: Path
    log_path: Path
    ai_provider: str
    openai_api_key: str
    openai_model: str
    openai_transcription_model: str
    openai_timeout: float
    ollama_url: str
    ollama_model: str
    ollama_timeout: float
    ai_system_prompt: str
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_transcription_model: str = "whisper-large-v3-turbo"

    @classmethod
    def from_environment(cls) -> "Settings":
        provider = os.getenv("AI_PROVIDER", "groq").strip().lower()
        if provider not in {"openai", "groq", "ollama", "off"}:
            provider = "off"
        openai_key = os.getenv("OPENAI_API_KEY", config.OPENAI_API_KEY).strip()
        groq_key = os.getenv("GROQ_API_KEY", "").strip()
        allow_paid_ai = os.getenv("ALLOW_PAID_AI", "").strip().casefold() in {
            "1", "true", "yes", "sim"
        }
        # Segurança financeira: não usar a API paga da OpenAI sem autorização
        # explícita. Prioriza Groq Free se houver chave gratuita configurada.
        if provider == "openai" and openai_key and not allow_paid_ai:
            provider = "groq" if groq_key else "off"
        return cls(
            assistant_name=config.ASSISTANT_NAME,
            base_dir=config.BASE_DIR,
            database_path=config.DATABASE_PATH,
            log_path=config.LOG_PATH,
            ai_provider=provider,
            openai_api_key=os.getenv("OPENAI_API_KEY", config.OPENAI_API_KEY).strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            openai_transcription_model=os.getenv("OPENAI_TRANSCRIPTION_MODEL", "gpt-4o-mini-transcribe").strip() or "gpt-4o-mini-transcribe",
            openai_timeout=_bounded_float("OPENAI_TIMEOUT", 15.0, 3.0, 60.0),
            ollama_url=os.getenv("OLLAMA_URL", config.OLLAMA_URL).rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", config.OLLAMA_MODEL).strip() or "llama3.2",
            ollama_timeout=_bounded_float("OLLAMA_TIMEOUT", 60.0, 3.0, 180.0),
            ai_system_prompt=os.getenv(
                "AI_SYSTEM_PROMPT",
                "Você é JARVIS, assistente pessoal do Diretor, e conversa em português brasileiro natural. "
                "Interprete a intenção da fala, inclusive saudações e frases curtas; não responda literalmente de modo absurdo. "
                "Se alguém disser bom dia, responda à saudação de forma cordial. Use o histórico para manter contexto. "
                "Para instalar programas, pesquise primeiro com software_search e use somente o ID retornado em software_install; "
                "aguarde a confirmação explícita do Diretor. Não faça compras, não aceite termos de licença automaticamente "
                "e não recomende instalação de software pago. "
                "Seja claro, objetivo, educado e nunca afirme ter executado ações que não executou."
            ),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b",
            groq_transcription_model=os.getenv(
                "GROQ_TRANSCRIPTION_MODEL", "whisper-large-v3-turbo"
            ).strip() or "whisper-large-v3-turbo",
        )

    @property
    def ai_enabled(self) -> bool:
        if self.ai_provider == "openai":
            return bool(self.openai_api_key)
        if self.ai_provider == "groq":
            return bool(self.groq_api_key)
        return self.ai_provider == "ollama"
