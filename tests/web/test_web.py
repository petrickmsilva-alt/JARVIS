from __future__ import annotations

import os
import unittest
from unittest.mock import Mock, patch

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

    def test_provider_failure_does_not_leak_details(self):
        token = self.login()
        mock = Mock(); mock.available = True; mock.ask.return_value = None
        with patch("web.app.AIEngine", return_value=mock):
            response = self.client.post("/api/chat", json={"message": "oi"}, headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("test-password", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
