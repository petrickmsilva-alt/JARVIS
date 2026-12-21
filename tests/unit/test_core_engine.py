from __future__ import annotations

import logging
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from core.memory import Memory
from core.services.settings import Settings
from core.services.lifecycle import LifecycleManager
from core.services.logging_setup import SecretRedactionFilter
from ai.engine import AIEngine


class MemorySessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "jarvis-test.sqlite"

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_independent_sessions(self):
        memory = Memory(self.db)
        first = memory.create_session()
        second = memory.create_session()
        memory.save("user", "Mensagem da primeira", first)
        memory.save("assistant", "Resposta da primeira", first)
        memory.save("user", "Mensagem da segunda", second)
        self.assertEqual(
            [x["content"] for x in memory.get_history(first)],
            ["Mensagem da primeira", "Resposta da primeira"],
        )
        self.assertEqual(
            [x["content"] for x in memory.get_history(second)],
            ["Mensagem da segunda"],
        )
        self.assertEqual(len(memory.list_sessions()), 2)
        memory.close()

    def test_preserves_legacy_conversations_without_session(self):
        with sqlite3.connect(self.db) as conn:
            conn.execute("""
                CREATE TABLE conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute(
                "INSERT INTO conversations(role, content) VALUES (?, ?)",
                ("user", "Registro anterior preservado"),
            )
        conn.close()
        memory = Memory(self.db)
        self.assertEqual(
            memory.get_legacy_history(),
            [{"role": "user", "content": "Registro anterior preservado"}],
        )
        self.assertEqual(memory.get_history(memory.create_session()), [])
        memory.close()
        memory.close()

    def test_schema_initialization_is_idempotent(self):
        first = Memory(self.db)
        session = first.create_session("Sess?o persistente")
        first.save("user", "mensagem preservada", session)
        first.close()
        second = Memory(self.db)
        self.assertEqual(
            second.get_history(session),
            [{"role": "user", "content": "mensagem preservada"}],
        )
        self.assertEqual(second.list_sessions()[0]["title"], "Sess?o persistente")
        second.close()

    def test_session_title_normalizes_newlines(self):
        memory = Memory(self.db)
        session = memory.create_session()
        memory.save("user", "primeira linha\nsegunda linha", session)
        self.assertEqual(memory.list_sessions()[0]["title"], "primeira linha segunda linha")
        memory.close()

    def test_rejects_unknown_session_and_invalid_role(self):
        memory = Memory(self.db)
        with self.assertRaises(ValueError):
            memory.save("user", "texto", "sessao-inexistente")
        with self.assertRaises(ValueError):
            memory.save("admin", "texto")
        memory.close()

    def test_history_limit_returns_most_recent_in_order(self):
        memory = Memory(self.db)
        session = memory.create_session()
        for index in range(5):
            memory.save("user", f"mensagem-{index}", session)
        self.assertEqual(
            [x["content"] for x in memory.get_history(session, limit=2)],
            ["mensagem-3", "mensagem-4"],
        )
        memory.close()


class CoreEngineTests(unittest.TestCase):
    def test_settings_defaults_to_openai_but_offline_without_key(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "openai", "OPENAI_API_KEY": ""}, clear=False):
            settings = Settings.from_environment()
        self.assertEqual(settings.ai_provider, "openai")
        self.assertFalse(settings.ai_enabled)

    def test_paid_openai_is_blocked_without_explicit_cost_authorization(self):
        with patch.dict(os.environ, {
            "AI_PROVIDER": "openai",
            "OPENAI_API_KEY": "existing-key-not-used",
            "GROQ_API_KEY": "",
            "ALLOW_PAID_AI": "",
        }, clear=False):
            settings = Settings.from_environment()
        self.assertEqual(settings.ai_provider, "off")
        self.assertFalse(settings.ai_enabled)

    def test_openai_can_only_be_selected_when_paid_usage_is_explicitly_allowed(self):
        with patch.dict(os.environ, {
            "AI_PROVIDER": "openai",
            "OPENAI_API_KEY": "existing-key-not-used",
            "ALLOW_PAID_AI": "1",
        }, clear=False):
            settings = Settings.from_environment()
        self.assertEqual(settings.ai_provider, "openai")
        self.assertTrue(settings.ai_enabled)

    def test_groq_free_provider_settings_are_loaded_without_touching_openai_key(self):
        with patch.dict(os.environ, {
            "AI_PROVIDER": "groq",
            "GROQ_API_KEY": "groq-test-key",
            "OPENAI_API_KEY": "",
        }, clear=False):
            settings = Settings.from_environment()
        self.assertEqual(settings.ai_provider, "groq")
        self.assertTrue(settings.ai_enabled)
        self.assertEqual(settings.groq_model, "openai/gpt-oss-120b")
        self.assertEqual(settings.groq_transcription_model, "whisper-large-v3-turbo")

    def test_groq_provider_uses_openai_compatible_endpoint(self):
        from ai.providers.groq_provider import GroqProvider
        fake_client = Mock()
        fake_client.chat.completions.create.return_value.choices = [
            Mock(message=Mock(content="resposta gratuita simulada", tool_calls=[]))
        ]
        with patch("ai.providers.openai_provider.OpenAI", return_value=fake_client) as client:
            provider = GroqProvider("groq-test-key")
            result = provider.generate("Olá", system_prompt="Responda em português.")
            provider.close()
        self.assertEqual(result, "resposta gratuita simulada")
        self.assertEqual(
            client.call_args.kwargs["base_url"],
            "https://api.groq.com/openai/v1",
        )

    def test_invalid_provider_fails_closed(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "unknown"}, clear=False):
            self.assertEqual(Settings.from_environment().ai_provider, "off")

    def test_invalid_timeout_uses_safe_default(self):
        with patch.dict(os.environ, {"OPENAI_TIMEOUT": "not-a-number"}, clear=False):
            self.assertEqual(Settings.from_environment().openai_timeout, 15.0)

    def test_timeout_is_bounded(self):
        with patch.dict(os.environ, {"OPENAI_TIMEOUT": "9999"}, clear=False):
            self.assertEqual(Settings.from_environment().openai_timeout, 60.0)

    def test_engine_without_credentials_does_not_create_provider(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "openai", "OPENAI_API_KEY": ""}, clear=False):
            engine = AIEngine(Settings.from_environment())
        self.assertFalse(engine.available)
        self.assertIsNone(engine.ask("teste"))
        engine.close()

    def test_engine_can_opt_in_to_propagate_provider_failure(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        fake = Mock()
        fake.name = "mock"
        fake.generate.side_effect = RuntimeError("erro simulado")
        engine.provider = fake
        self.assertIsNone(engine.ask("teste"))
        with self.assertRaises(RuntimeError):
            engine.ask("teste", raise_errors=True)

    def test_openai_provider_transcribes_audio_with_configured_model(self):
        from ai.providers.openai_provider import OpenAIProvider
        fake_client = Mock()
        fake_client.audio.transcriptions.create.return_value = Mock(text="bom dia jarvis")
        with patch("ai.providers.openai_provider.OpenAI", return_value=fake_client):
            provider = OpenAIProvider("test-key", "chat-model", 3, "transcribe-model")
            result = provider.transcribe(b"wav-data")
            provider.close()
        self.assertEqual(result, "bom dia jarvis")
        call = fake_client.audio.transcriptions.create.call_args.kwargs
        self.assertEqual(call["model"], "transcribe-model")
        self.assertEqual(call["language"], "pt")
        self.assertEqual(call["file"].name, "jarvis-utterance.wav")

    def test_engine_transcription_uses_provider_capability_when_available(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        fake = Mock()
        fake.transcribe.return_value = "bom dia jarvis"
        engine.provider = fake
        self.assertEqual(engine.transcribe_audio(b"wav-data"), "bom dia jarvis")
        fake.transcribe.assert_called_once_with(b"wav-data")
        engine.close()

    def test_engine_passes_context_to_provider(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        fake = Mock()
        fake.name = "mock"
        fake.generate.return_value = "resposta contextual"
        engine.provider = fake
        history = [{"role": "user", "content": "Meu nome é Diretor"}]
        self.assertEqual(engine.ask("Qual meu cargo?", history), "resposta contextual")
        fake.generate.assert_called_once()
        self.assertEqual(
            fake.generate.call_args.kwargs["conversation_history"], history
        )
        engine.close()

    def test_engine_includes_saved_memory_context_in_system_prompt(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        fake = Mock()
        fake.name = "mock"
        fake.generate.return_value = "resposta com memória"
        engine.provider = fake
        result = engine.ask(
            "Qual é a minha marca?",
            memory_context="[MEMÓRIAS SALVAS PELO USUÁRIO] Brobond Wear",
        )
        self.assertEqual(result, "resposta com memória")
        self.assertIn(
            "Brobond Wear",
            fake.generate.call_args.kwargs["system_prompt"],
        )
        engine.close()

    def test_openai_provider_builds_messages_from_session_history(self):
        from ai.providers.openai_provider import OpenAIProvider
        fake_client = Mock()
        fake_client.chat.completions.create.return_value.choices = [
            Mock(message=Mock(content="resposta simulada"))
        ]
        with patch("ai.providers.openai_provider.OpenAI", return_value=fake_client):
            provider = OpenAIProvider("test-key", "test-model", 3)
            result = provider.generate(
                "pergunta atual",
                system_prompt="Voc? ? JARVIS",
                conversation_history=[
                    {"role": "user", "content": "Meu nome ? Diretor"},
                    {"role": "assistant", "content": "Ol?, Diretor"},
                    {"role": "user", "content": "Qual meu tratamento?"},
                ],
            )
            provider.close()
        self.assertEqual(result, "resposta simulada")
        messages = fake_client.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(
            [message["role"] for message in messages],
            ["system", "user", "assistant", "user"],
        )
        self.assertEqual(messages[-1]["content"], "Qual meu tratamento?")

    def test_lifecycle_closes_in_reverse_order_and_only_once(self):
        calls = []
        manager = LifecycleManager(logging.getLogger("test.lifecycle"))
        manager.register("first", lambda: calls.append("first"))
        manager.register("second", lambda: calls.append("second"))
        manager.close()
        manager.close()
        self.assertEqual(calls, ["second", "first"])

    def test_lifecycle_rejects_registration_after_close(self):
        manager = LifecycleManager(logging.getLogger("test.lifecycle"))
        manager.close()
        with self.assertRaises(RuntimeError):
            manager.register("late", lambda: None)

    def test_ollama_provider_builds_messages_from_session_history(self):
        from ai.providers.ollama_provider import OllamaProvider
        fake_session = Mock()
        fake_response = Mock()
        fake_response.json.return_value = {
            "message": {"content": "resposta local simulada"}
        }
        fake_session.post.return_value = fake_response
        with patch("ai.providers.ollama_provider.requests.Session", return_value=fake_session):
            provider = OllamaProvider("http://127.0.0.1:11434", "model-test", 3)
            result = provider.generate(
                "pergunta atual",
                system_prompt="Voc? ? JARVIS",
                conversation_history=[
                    {"role": "user", "content": "Contexto anterior"},
                    {"role": "assistant", "content": "Entendido"},
                    {"role": "user", "content": "Pergunta atual"},
                ],
            )
            provider.close()
        self.assertEqual(result, "resposta local simulada")
        payload = fake_session.post.call_args.kwargs["json"]
        self.assertEqual(
            [message["role"] for message in payload["messages"]],
            ["system", "user", "assistant", "user"],
        )
        fake_response.raise_for_status.assert_called_once()

    def test_secret_filter_redacts_api_key(self):
        record = logging.LogRecord(
            "test", logging.INFO, "", 1, "api_key=%s",
            ("sk-12345678901234567890",), None
        )
        SecretRedactionFilter().filter(record)
        self.assertNotIn("sk-12345678901234567890", record.getMessage())
        self.assertIn("[REDACTED]", record.getMessage())


if __name__ == "__main__":
    unittest.main()
