from datetime import datetime

from core.services.settings import Settings
from core.services.logging_setup import configure_logging
from core.services.lifecycle import LifecycleManager
from core.memory import Memory
from ai.engine import AIEngine
from voice.speaker import JarvisSpeaker
from voice.listener import VoiceListener


class JarvisAssistant:

    def __init__(self):
        self.settings = Settings.from_environment()
        self.logger = configure_logging(self.settings.log_path)
        self.lifecycle = LifecycleManager(self.logger)
        self.memory = Memory(self.settings.database_path)
        self.lifecycle.register("memoria", self.memory.close)
        self.session_id = self.memory.create_session()

        self.ai = AIEngine(self.settings, self.logger)
        self.lifecycle.register("provedor de IA", self.ai.close)

        self.running = True
        self.speaker = JarvisSpeaker()
        self.listener = VoiceListener(
            speaker=self.speaker,
            on_command=self.handle_command,
            should_stop=lambda: not self.running
        )
        self.logger.info(
            "Core Engine inicializado. Provedor configurado: %s; disponível: %s; sessão ativa criada.",
            self.settings.ai_provider,
            self.ai.available,
        )

    def handle_command(self, command):
        original = (command or "").strip()
        if not original:
            return "Nao consegui entender o comando."

        normalized = original.casefold().strip()
        if normalized in {"nova conversa", "iniciar nova conversa", "nova sessão", "nova sessao"}:
            self.session_id = self.memory.create_session()
            return "Nova conversa iniciada. O contexto anterior foi mantido separado."

        self.memory.save("user", original, self.session_id)
        response = self._execute_command(original)
        self.memory.save("assistant", response, self.session_id)
        return response

    def _execute_command(self, command):
        normalized = command.casefold().strip()

        if normalized in ("sair", "encerrar", "desligar", "fechar"):
            self.running = False
            return "Encerrando os sistemas. Ate logo, senhor."

        if normalized in ("ajuda", "comandos", "o que voce pode fazer"):
            return (
                "Comandos disponiveis: ajuda, status, horas, data, nova conversa e sair. "
                "Tambem posso responder perguntas e manter o contexto desta conversa "
                "usando o provedor de inteligencia artificial configurado. "
                "Para um conselho de decisão, diga: brainstorm e apresente sua ideia."
            )

        if normalized in ("status", "situacao do sistema"):
            ai_status = "disponivel" if self.ai.available else "offline ou sem credenciais"
            return (
                "Core Engine inicializado. Reconhecimento de voz e memoria disponiveis. "
                f"Provedor de IA: {ai_status}. Sessões de conversa habilitadas."
            )

        if normalized in ("hora", "horas", "que horas sao", "que horas são"):
            current_time = datetime.now().strftime("%H:%M")
            return f"Agora sao {current_time}."

        if normalized in ("data", "qual a data", "que dia e hoje", "que dia é hoje"):
            current_date = datetime.now().strftime("%d/%m/%Y")
            return f"Hoje e {current_date}."

        if normalized in ("ola", "oi", "bom dia", "boa tarde", "boa noite"):
            return "Ola, senhor. Como posso ajudar?"

        history = self.memory.get_history(self.session_id, limit=20)
        ai_response = self.ai.ask(command, conversation_history=history)
        if ai_response:
            return ai_response

        return (
            "Nao consegui processar essa solicitacao pela inteligencia artificial. "
            "Verifique a configuracao do provedor e a conexao, ou use os comandos locais."
        )

    def start(self):
        try:
            self.speaker.speak(
                f"{self.settings.assistant_name} inicializado. "
                "Core Engine operacional. Aguardando palavra de ativacao."
            )
            self.listener.run()
        finally:
            self.running = False
            self.lifecycle.close()
            print("JARVIS encerrado.")
