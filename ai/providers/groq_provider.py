from __future__ import annotations

from ai.providers.openai_provider import OpenAIProvider


class GroqProvider(OpenAIProvider):
    """Provedor OpenAI-compatible do Groq, usando somente o plano gratuito configurado pelo usuário."""

    name = "groq"
    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-120b",
        timeout: float = 15.0,
        transcription_model: str = "whisper-large-v3-turbo",
    ):
        super().__init__(
            api_key=api_key,
            model=model,
            timeout=timeout,
            transcription_model=transcription_model,
            base_url=self.BASE_URL,
        )
