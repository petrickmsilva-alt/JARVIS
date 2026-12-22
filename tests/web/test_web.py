from __future__ import annotations

import os
import unittest
from unittest.mock import Mock, patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import io
import threading

os.environ.setdefault("JARVIS_SESSION_SECRET", "test-only-session-secret-32-chars-long")
os.environ.setdefault("JARVIS_WEB_PASSWORD", "test-password-12345")
from web.app import create_app


class WebTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SESSION_COOKIE_SECURE": False,
                               "SECRET_KEY": "x" * 40, "WEB_PASSWORD": "safe-test-password"})
        self.client = self.app.test_client()

    def csrf(self):
        self.client.get("/login")
        with self.client.session_transaction() as sess:
            return sess["csrf"]

    def login(self):
        token = self.csrf()
        result = self.client.post("/login", data={"csrf": token, "password": "safe-test-password"})
        self.assertEqual(result.status_code, 302)
        self.client.get("/")
        with self.client.session_transaction() as sess:
            return sess["csrf"]

    def test_transcription_security_validation_and_success(self):
        def upload(headers=None, data=b"audio", content_type="audio/webm"):
            return self.client.post("/api/transcribe", data={"audio": (io.BytesIO(data), "anything", content_type)}, headers=headers or {})
        self.assertEqual(upload().status_code, 401)
        token = self.login()
        self.assertEqual(upload().status_code, 403)
        headers = {"X-CSRF-Token": token}
        self.assertEqual(upload(headers, content_type="text/plain").status_code, 400)
        self.assertEqual(upload(headers, data=b"").status_code, 400)
        self.assertEqual(upload(headers, data=b"x" * (2 * 1024 * 1024 + 1)).status_code, 413)
        engine = Mock(); engine.transcribe_audio.return_value = "Olá Jarvis"
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": "fake-key"}), patch("web.app.AIEngine", return_value=engine):
            result = upload(headers)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["text"], "Olá Jarvis")
        engine.transcribe_audio.assert_called_once_with(b"audio", filename="fala.webm", raise_errors=True)
        engine.close.assert_called_once()

    def test_transcription_failure_does_not_expose_exception(self):
        token = self.login()
        engine = Mock(); engine.transcribe_audio.side_effect = RuntimeError("secret provider details")
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": "fake-key"}), patch("web.app.AIEngine", return_value=engine):
            result = self.client.post("/api/transcribe", data={"audio": (io.BytesIO(b"audio"), "x", "audio/webm")}, headers={"X-CSRF-Token": token})
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("secret", result.get_data(as_text=True))
        engine.close.assert_called_once()

    def test_holographic_ui_keeps_voice_and_settings_controls(self):
        self.login()
        response = self.client.get("/")
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        for control in ("mic-state", "continuous-voice", "state", "messages", "prompt", "send", "new-chat", "mobile-new-chat", "logout", "recognition-mode", "speech-toggle", "voice-select", "test-voice", "dictate", "talk", "provider-status", "refresh-status"):
            self.assertEqual(page.count(f'id="{control}"'), 1, control)
        self.assertIn('<details class="settings">', page)
        self.assertIn('hologram.css', page)

    def test_missing_or_short_security_settings_fail_closed(self):
        with self.assertRaises(RuntimeError):
            create_app({"SECRET_KEY": "short", "WEB_PASSWORD": "safe-test-password"})
        with self.assertRaises(RuntimeError):
            create_app({"SECRET_KEY": "x" * 40, "WEB_PASSWORD": "weak"})

    def test_login_required_csrf_and_wrong_password(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertEqual(self.client.post("/api/chat", json={}).status_code, 401)
        self.assertEqual(self.client.post("/login", data={"password": "safe-test-password"}).status_code, 403)
        token = self.csrf()
        result = self.client.post("/login", data={"csrf": token, "password": "wrong"})
        self.assertEqual(result.status_code, 200)
        self.assertIn("Senha incorreta", result.get_data(as_text=True))
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_chat_history_and_brainstorm_are_sent_without_tools(self):
        token = self.login()
        mock = Mock(); mock.available = True; mock.ask.return_value = "Análise concluída."
        with patch("web.app.AIEngine", return_value=mock) as constructor:
            response = self.client.post("/api/chat", json={"message": "Minha ideia é abrir uma loja", "history": []}, headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["answer"], "Análise concluída.")
        self.assertEqual(mock.ask.call_args.kwargs["conversation_history"][-1]["content"], "Minha ideia é abrir uma loja")
        self.assertIn("não tem acesso ao computador", constructor.call_args.args[0].ai_system_prompt)
        mock.act.assert_not_called(); mock.close.assert_called_once()
        self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])

    def test_brainstorm_uses_real_skill_without_windows_tools(self):
        from ai.engine import AIEngine
        from core.services.settings import Settings
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}):
            engine = AIEngine(Settings.from_environment())
        provider = Mock(); provider.name = "fake"; provider.generate.return_value = "debate"
        engine.provider = provider
        token = self.login()
        with patch("web.app.AIEngine", return_value=engine):
            result = self.client.post("/api/chat", json={"message": "Minha ideia é abrir uma loja", "history": []}, headers={"X-CSRF-Token": token})
        self.assertEqual(result.status_code, 200)
        self.assertIn("O DEMÔNIO", provider.generate.call_args.kwargs["system_prompt"])
        provider.generate_with_tools.assert_not_called()

    def test_csrf_invalid_history_limits_and_logout(self):
        token = self.login()
        self.assertEqual(self.client.post("/api/chat", json={"message": "oi"}).status_code, 403)
        headers = {"X-CSRF-Token": token}
        self.assertEqual(self.client.post("/api/chat", json={"message": "oi", "history": [{"role": "system", "content": "x"}]}, headers=headers).status_code, 400)
        self.assertEqual(self.client.post("/api/chat", json={"message": "x" * 4001}, headers=headers).status_code, 400)
        self.assertEqual(self.client.post("/api/logout", json={}, headers=headers).status_code, 200)
        self.assertEqual(self.client.post("/api/chat", json={"message": "oi"}, headers=headers).status_code, 401)

    def test_status_requires_login_and_never_returns_key(self):
        self.assertEqual(self.client.get("/api/status").status_code, 401)
        self.login()
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": ""}):
            result = self.client.get("/api/status")
            self.assertFalse(result.json["configured"])
            self.assertIn("GROQ_API_KEY", result.json["message"])
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": "test-secret-do-not-show"}):
            result = self.client.get("/api/status")
            self.assertTrue(result.json["configured"])
            self.assertIn("não verificada", result.json["message"])
            self.assertNotIn("test-secret-do-not-show", result.get_data(as_text=True))

    def test_chat_with_no_provider_explains_configuration(self):
        token = self.login()
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": ""}):
            response = self.client.post("/api/chat", json={"message": "Olá", "history": []}, headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["code"], "provider_not_configured")
        self.assertIn("GROQ_API_KEY", response.json["error"])

    def test_oversized_api_request_returns_json(self):
        token = self.login()
        response = self.client.post("/api/chat", data=b"x" * (81 * 1024), content_type="application/json", headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json["code"], "request_too_large")

    def test_classification_does_not_expose_exception_details(self):
        import httpx
        import openai
        from web.app import _provider_error
        request = httpx.Request("POST", "https://example.invalid")
        for exception, expected in (
            (openai.APITimeoutError(request=request), "provider_timeout"),
            (openai.APIConnectionError(request=request), "provider_connection"),
            (RuntimeError("secret should not appear"), "provider_error"),
        ):
            code, message = _provider_error(exception)
            self.assertEqual(code, expected)
            self.assertNotIn("secret", message)
            self.assertNotIn("example.invalid", message)

    def test_web_timeout_default_and_explicit_override(self):
        from web.app import _web_settings
        with patch.dict(os.environ, {"OPENAI_TIMEOUT": "", "AI_PROVIDER": "off"}):
            self.assertEqual(_web_settings().openai_timeout, 45.0)
        with patch.dict(os.environ, {"OPENAI_TIMEOUT": "22", "AI_PROVIDER": "off"}):
            self.assertEqual(_web_settings().openai_timeout, 22.0)

    def test_provider_failure_does_not_leak_details(self):
        token = self.login()
        mock = Mock(); mock.available = True; mock.ask.return_value = None
        with patch("web.app.AIEngine", return_value=mock):
            response = self.client.post("/api/chat", json={"message": "oi"}, headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("test-password", response.get_data(as_text=True))

class FakeGroqHandler(BaseHTTPRequestHandler):
    status_code = 200
    requests = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.__class__.requests.append((self.path, json.loads(body)))
        if self.status_code == 200:
            result = {"id": "test", "object": "chat.completion", "created": 1, "model": "test-model", "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "Olá! Como posso ajudar?"}}]}
        else:
            result = {"error": {"message": "private-test-key should not appear", "type": "error"}}
        encoded = json.dumps(result).encode()
        self.send_response(self.status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, *_args):
        pass


class WebProviderIntegrationTests(WebTests):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGroqHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        super().setUp()
        FakeGroqHandler.status_code = 200
        FakeGroqHandler.requests = []

    def _request_to_fake_provider(self, status=200):
        from ai.providers.groq_provider import GroqProvider
        FakeGroqHandler.status_code = status
        token = self.login()
        url = f"http://127.0.0.1:{self.server.server_port}/openai/v1"
        with patch.dict(os.environ, {"AI_PROVIDER": "groq", "GROQ_API_KEY": "private-test-key", "GROQ_MODEL": "test-model"}), patch.object(GroqProvider, "BASE_URL", url):
            return self.client.post("/api/chat", json={"message": "Olá", "history": []}, headers={"X-CSRF-Token": token})

    def test_real_client_to_simulated_groq_success(self):
        response = self._request_to_fake_provider()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["answer"], "Olá! Como posso ajudar?")
        self.assertEqual(FakeGroqHandler.requests[0][0], "/openai/v1/chat/completions")
        self.assertEqual(FakeGroqHandler.requests[0][1]["messages"][-1]["content"], "Olá")

    def test_real_client_classifies_auth_and_limit_errors_without_leaks(self):
        response = self._request_to_fake_provider(401)
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json["code"], "provider_auth")
        self.assertNotIn("private-test-key", response.get_data(as_text=True))
        response = self._request_to_fake_provider(429)
        self.assertEqual(response.json["code"], "provider_limit")
        self.assertNotIn("private-test-key", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
