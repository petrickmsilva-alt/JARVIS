from __future__ import annotations

import logging
import re
import threading
import time
import unicodedata
from datetime import datetime

from PySide6.QtCore import QThread, Signal

from automation.agent_runtime import AgentRuntime

from core.memory import Memory, parse_remember_request
from ai.engine import AIEngine
from core.services.logging_setup import configure_logging
from core.services.settings import Settings
from core.services.windows_automation import WindowsAutomation
from voice.listener import VoiceListener
from voice.speaker import JarvisSpeaker


def _normalize_command(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", (value or "").casefold().strip())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    normalized = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in normalized)
    return " ".join(normalized.split())


def _approval_intent(value: str) -> str | None:
    """Reconhece confirmações curtas naturais sem aprovar frases ambíguas."""
    normalized = _normalize_command(value)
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


class VoiceWorker(QThread):
    state_changed = Signal(str)
    interaction = Signal(str, str)
    failed = Signal(str)
    audio_level = Signal(float)
    audio_spectrum = Signal(object)

    def __init__(self, history: list[dict[str, str]] | None = None, parent=None):
        super().__init__(parent)
        self.stop_event = threading.Event()
        self.history = list(history or [])
        self.engine: AIEngine | None = None
        self.memory: Memory | None = None
        self.agent_runtime = AgentRuntime()
        self.listener: VoiceListener | None = None
        self.logger = logging.getLogger("jarvis.voice")

    def stop(self) -> None:
        self.stop_event.set()

    def _handle_command(self, command: str) -> str:
        text = (command or "").strip()
        normalized = _normalize_command(text)
        if not text:
            return "Não consegui entender o que o senhor disse."

        approval = _approval_intent(text)
        pending = self.agent_runtime.pending_action
        self.logger.info(
            "Comando de voz recebido; texto=%r; aprovação=%s; ação_pendente=%s.",
            text[:120], approval, pending[0] if pending else None,
        )
        if pending:
            if approval == "confirm":
                try:
                    result = self.agent_runtime.confirm_pending()
                    self.logger.info("Ação autorizada executada; ferramenta=%s; resultado=%s.", pending[0], str(result)[:240])
                    answer = "Autorização confirmada. " + result
                except Exception as exc:
                    self.logger.exception("Falha ao executar ação autorizada; ferramenta=%s.", pending[0])
                    answer = f"A autorização foi recebida, mas a execução falhou ({type(exc).__name__})."
                return self._finish_command(text, answer)
            if approval == "cancel":
                return self._finish_command(text, self.agent_runtime.cancel_pending())
            # Não descarta uma ação pendente por uma transcrição inconclusiva.
            # A autorização permanece aguardando uma confirmação explícita.
            return self._finish_command(
                text,
                "Ainda aguardo sua decisão. Diga ‘JARVIS, confirmo’ para autorizar ou ‘JARVIS, cancela’ para cancelar.",
            )
        elif approval == "confirm":
            return self._finish_command(text, "Não há nenhuma ação aguardando confirmação.")
        elif approval == "cancel":
            return self._finish_command(text, "Não há nenhuma ação pendente para cancelar.")

        if normalized in {
            "listar memorias", "listar memorias salvas", "quais memorias voce tem",
            "quais memorias estao salvas", "o que voce lembra de mim",
        }:
            if self.memory is None:
                answer = "A memória de longo prazo ainda não está disponível nesta sessão."
            else:
                records = self.memory.list_memories(10)
                answer = (
                    "Ainda não há memórias de longo prazo salvas."
                    if not records else
                    "Estas são as memórias salvas:\n" + "\n".join(
                        f"{index}. [{item['category']}] {item['content'][:180]}"
                        for index, item in enumerate(records, 1)
                    )
                )
            return self._finish_command(text, answer)

        remember_content = parse_remember_request(text)
        if remember_content is not None:
            try:
                if self.memory is None:
                    raise RuntimeError("Memória persistente indisponível")
                self.memory.remember(remember_content)
                return self._finish_command(
                    text,
                    "Entendido, Diretor. Registrei essa informação na memória de longo prazo do JARVIS.",
                )
            except Exception as exc:
                self.logger.exception("Falha ao salvar memória solicitada (%s).", type(exc).__name__)
                return self._finish_command(
                    text, "Não consegui salvar essa informação na memória. Nenhum registro foi confirmado."
                )

        if normalized in {"sair", "encerrar voz", "parar escuta"}:
            self.stop()
            answer = "Encerrando o reconhecimento de voz."
        elif normalized in {"oi", "ola", "bom dia", "boa tarde", "boa noite", "tudo bem"}:
            greetings = {
                "bom dia": "Bom dia, Diretor. Estou à disposição. O que vamos fazer hoje?",
                "boa tarde": "Boa tarde, Diretor. Como posso ajudar?",
                "boa noite": "Boa noite, Diretor. Estou ouvindo.",
                "tudo bem": "Tudo funcionando corretamente, Diretor. E pronto para ajudar.",
            }
            answer = greetings.get(normalized, "Olá, Diretor. Estou ouvindo. Como posso ajudar?")
        elif normalized in {"hora", "que horas sao"}:
            answer = "Agora são " + datetime.now().strftime("%H:%M") + "."
        elif normalized in {"data", "que dia e hoje"}:
            answer = "Hoje é " + datetime.now().strftime("%d/%m/%Y") + "."
        elif normalized in {"nova conversa", "iniciar nova conversa", "nova sessao"}:
            self.history.clear()
            answer = "Contexto de voz reiniciado. Vamos começar uma nova conversa."
        elif normalized in {"ajuda", "comandos"}:
            answer = (
                "Posso conversar, responder perguntas, manter o contexto desta sessão, "
                "informar hora e data, executar comandos locais autorizados e delegar pesquisas "
                "na web ao Browser Use ou tarefas visuais ao UI-TARS, sempre após sua confirmação."
            )
        else:
            automation_answer = WindowsAutomation().execute(text)
            if automation_answer is not None:
                answer = automation_answer
            else:
                self.state_changed.emit("PLANEJANDO E EXECUTANDO")
                started = time.perf_counter()
                context_snapshot = list(self.history)
                answer = (
                    self.engine.act(
                        text,
                        conversation_history=context_snapshot,
                        runtime=self.agent_runtime,
                        memory_context=(self.memory.build_context(text) if self.memory else ""),
                    )
                    if self.engine else None
                )
                elapsed = time.perf_counter() - started
                self.logger.info(
                    "Consulta de voz à IA concluída em %.2fs; resposta=%s.",
                    elapsed,
                    bool(answer),
                )
                if answer:
                    if self.agent_runtime.pending_action:
                        name, arguments = self.agent_runtime.pending_action
                        self.logger.info(
                            "Ação pendente criada pela IA; ferramenta=%s; argumentos=%s.",
                            name, str(arguments)[:240],
                        )
                        self.state_changed.emit("AGUARDANDO CONFIRMAÇÃO DO DIRETOR")
                    else:
                        self.state_changed.emit(f"TAREFA CONCLUÍDA EM {elapsed:.1f}s")
                else:
                    self.state_changed.emit("IA SEM RESPOSTA — VERIFIQUE A CONEXÃO")
                    answer = (
                        "Não consegui obter uma resposta da inteligência artificial. "
                        "Verifique a conexão e a disponibilidade do provedor."
                    )

        return self._finish_command(text, answer)

    def _finish_command(self, text: str, answer: str) -> str:
        self.history.extend([
            {"role": "user", "content": text},
            {"role": "assistant", "content": answer},
        ])
        self.interaction.emit(text, answer)
        return answer

    def run(self) -> None:
        try:
            self.state_changed.emit("INICIALIZANDO SERVIÇO DE VOZ")
            settings = Settings.from_environment()
            self.logger = configure_logging(settings.log_path)
            self.memory = Memory(settings.database_path)
            self.engine = AIEngine(settings, self.logger)
            self.agent_runtime.configure_subagents(settings, self.logger)
            self.logger.info(
                "VoiceWorker iniciado; provedor=%s; disponível=%s.",
                settings.ai_provider,
                self.engine.available,
            )
            speaker = JarvisSpeaker()
            self.listener = VoiceListener(
                speaker=speaker,
                on_command=self._handle_command,
                should_stop=self.stop_event.is_set,
                stop_event=self.stop_event,
                on_status=self.state_changed.emit,
                on_audio_level=self.audio_level.emit,
                on_audio_spectrum=self.audio_spectrum.emit,
                transcribe_audio=self.engine.transcribe_audio if self.engine.available else None,
                has_pending_approval=lambda: self.agent_runtime.pending_action is not None,
            )
            if self.stop_event.is_set():
                return
            # O botão "Ativar voz" é uma autorização explícita para abrir
            # uma sessão de conversa contínua. Não exigir wake word após o clique.
            self.listener.conversation_mode = True
            self.logger.info(
                "Modo de conversa contínua ativado pela interface; wake word dispensada nesta sessão."
            )
            self.state_changed.emit("CONVERSA ATIVA — PODE FALAR")
            self.listener.run()
            self.state_changed.emit("VOZ DESATIVADA")
        except Exception as exc:
            self.logger.exception("Falha no worker de voz (%s).", type(exc).__name__)
            self.failed.emit(
                f"Falha no sistema de voz ({type(exc).__name__}). "
                "Confira microfone, permissões e dispositivo de entrada."
            )
        finally:
            self.stop_event.set()
            if self.engine:
                self.engine.close()
                self.engine = None
            if self.memory:
                self.memory.close()
                self.memory = None
