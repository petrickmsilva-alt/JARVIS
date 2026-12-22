from __future__ import annotations

import logging

from core.services.settings import Settings
from core.services.skills import SkillManager
from core.contracts.ai_provider import AIProvider


class AIEngine:
    """Fachada independente do provedor, com Skills e memória contextual."""

    def __init__(self, settings: Settings, logger: logging.Logger | None = None):
        self.settings = settings
        self.logger = logger or logging.getLogger("jarvis.ai")
        self.skills = SkillManager(logger=self.logger)
        self.provider: AIProvider | None = None
        if settings.ai_provider == "openai" and settings.openai_api_key:
            from ai.providers.openai_provider import OpenAIProvider
            self.provider = OpenAIProvider(
                settings.openai_api_key, settings.openai_model, settings.openai_timeout,
                settings.openai_transcription_model,
            )
        elif settings.ai_provider == "groq" and settings.groq_api_key:
            from ai.providers.groq_provider import GroqProvider
            self.provider = GroqProvider(
                settings.groq_api_key,
                settings.groq_model,
                settings.openai_timeout,
                settings.groq_transcription_model,
            )
        elif settings.ai_provider == "ollama":
            from ai.providers.ollama_provider import OllamaProvider
            self.provider = OllamaProvider(
                settings.ollama_url, settings.ollama_model, settings.ollama_timeout
            )

    @property
    def available(self) -> bool:
        return self.provider is not None

    def _system_prompt_for(self, prompt: str, memory_context: str = "", conversation_history=None) -> str:
        base = self.settings.ai_system_prompt
        skill_context = self.skills.build_context(prompt)
        # Mantém o conselho após a primeira resposta, inclusive quando a ideia
        # chega na mensagem seguinte. O usuário pode encerrar explicitamente.
        history = list(conversation_history or [])
        if history and history[-1].get("role") == "user" and history[-1].get("content") == prompt:
            history.pop()
        normalized = self.skills._normalize(prompt)
        stop = normalized in {"encerrar brainstorm", "sair do brainstorm", "parar brainstorm", "encerrar conselho"}
        stop_phrases = {"encerrar brainstorm", "sair do brainstorm", "parar brainstorm", "encerrar conselho"}
        previous = history[-2:] if len(history) >= 2 else history
        last_user_stopped = any(item.get("role") == "user" and self.skills._normalize(item.get("content", "")) in stop_phrases for item in previous)
        triggered = any(
            item.get("role") == "user" and any(
                marker in self.skills._normalize(item.get("content", ""))
                for marker in ("brainstorm", "advogado do diabo", "debate multiagente", "debate multi agente", "conselho de decisao")
            ) for item in previous
        )
        if last_user_stopped:
            triggered = False
        if not triggered and not last_user_stopped and history and history[-1].get("role") == "assistant":
            last = self.skills._normalize(history[-1].get("content", ""))
            triggered = all(part in last for part in ("o anjo", "o demonio", "o juiz"))
        if stop:
            skill_context = "\n\nEncerre o conselho de brainstorm e retome a conversa normal."
        # Pedidos naturais de análise de ideias também acionam o conselho,
        # sem depender de botão ou palavra-chave técnica.
        idea_markers = ("minha ideia", "tenho uma ideia", "tive uma ideia", "ideia de", "ideia para", "avaliar essa ideia", "avaliar esta ideia", "analisar minha ideia", "o que acha da ideia", "o que voce acha da ideia", "vale a pena investir")
        natural_idea = any(marker in normalized for marker in idea_markers)
        if (triggered or natural_idea) and not stop and "[SKILL ESPECIALIZADA: Brainstorm" not in skill_context:
            skill_context = self.skills.build_context("brainstorm") + skill_context
        sections = [base, "\n\nO conselho de decisão faz parte do próprio JARVIS. Quando o usuário apresentar uma ideia ou pedir avaliação de uma decisão, considere oportunidades, riscos e um veredito prático. Ao identificar claramente que deseja discutir uma ideia, use Anjo, Demônio e Juiz; caso contrário, responda normalmente, sem impor o conselho. Não execute ações externas por causa de uma ideia sem autorização apropriada."]
        if memory_context.strip():
            sections.append("\n\n" + memory_context.strip())
        if skill_context:
            sections.append(skill_context)
        return "".join(sections)

    def ask(
        self,
        prompt: str,
        conversation_history: list[dict[str, str]] | None = None,
        memory_context: str = "",
        *,
        raise_errors: bool = False,
    ) -> str | None:
        if not self.provider:
            return None
        try:
            return self.provider.generate(
                prompt,
                system_prompt=self._system_prompt_for(prompt, memory_context, conversation_history),
                conversation_history=conversation_history,
            )
        except Exception as exc:
            self.logger.warning(
                "Falha no provedor %s: %s",
                self.provider.name,
                type(exc).__name__,
            )
            if raise_errors:
                raise
            return None

    def act(
        self,
        prompt: str,
        conversation_history=None,
        runtime=None,
        memory_context: str = "",
    ) -> str | None:
        """Executa raciocínio com ferramentas locais quando o provedor oferece tool calling."""
        if not self.provider:
            return None
        method = getattr(self.provider, "generate_with_tools", None)
        system_prompt = self._system_prompt_for(prompt, memory_context, conversation_history)
        if not callable(method) or runtime is None:
            return self.ask(
                prompt,
                conversation_history=conversation_history,
                memory_context=memory_context,
            )
        try:
            return method(
                prompt,
                system_prompt=system_prompt,
                conversation_history=conversation_history,
                tools=runtime.tool_definitions(),
                tool_executor=runtime.execute_tool,
            )
        except Exception as exc:
            self.logger.warning("Falha no agente com ferramentas (%s).", type(exc).__name__)
            return None

    def transcribe_audio(self, wav_audio: bytes, *, filename: str | None = None, raise_errors: bool = False) -> str | None:
        if not self.provider or not hasattr(self.provider, "transcribe"):
            return None
        try:
            result = self.provider.transcribe(wav_audio, filename=filename) if filename else self.provider.transcribe(wav_audio)
            return result if isinstance(result, str) and result.strip() else None
        except Exception as exc:
            self.logger.warning("Falha na transcrição em nuvem (%s).", type(exc).__name__)
            if raise_errors:
                raise
            return None

    def close(self) -> None:
        if self.provider:
            self.provider.close()
