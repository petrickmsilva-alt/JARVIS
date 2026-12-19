import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ai.providers.openai_provider import OpenAIProvider
from automation.agent_runtime import AgentRuntime
from automation.open_agent_bridge import OpenAgentBridge
from automation.browser.chrome_cdp import ChromeCDP
from automation.policy import ApprovalRequired
from automation.windows.uia import WindowsUIAutomation


class FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        result = {"role": "assistant"}
        if self.content is not None:
            result["content"] = self.content
        if self.tool_calls:
            result["tool_calls"] = [{
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            } for call in self.tool_calls]
        return result


class AgentToolCallingTests(unittest.TestCase):
    def test_provider_executes_model_tool_call_and_returns_final_answer(self):
        call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="open_application",
                arguments=json.dumps({"application": "calculadora"}),
            ),
        )
        first = SimpleNamespace(choices=[SimpleNamespace(message=FakeMessage(tool_calls=[call]))])
        second = SimpleNamespace(choices=[SimpleNamespace(message=FakeMessage(content="Calculadora aberta."))])
        completions = SimpleNamespace(create=Mock(side_effect=[first, second]))
        provider = OpenAIProvider.__new__(OpenAIProvider)
        provider._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
        provider._model = "test-model"
        executor = Mock(return_value={"status": "ok", "result": "Abrindo Calculadora."})

        answer = provider.generate_with_tools(
            "Abra a calculadora",
            tools=[{"type": "function", "function": {"name": "open_application"}}],
            tool_executor=executor,
        )

        self.assertEqual(answer, "Calculadora aberta.")
        executor.assert_called_once_with("open_application", {"application": "calculadora"})
        self.assertEqual(completions.create.call_count, 2)

    def test_agent_stops_after_approval_is_required(self):
        call = SimpleNamespace(
            id="call-approval",
            function=SimpleNamespace(name="filesystem_delete", arguments='{"path":"C:/temp/a.txt"}'),
        )
        first = SimpleNamespace(choices=[SimpleNamespace(message=FakeMessage(tool_calls=[call]))])
        second = SimpleNamespace(choices=[SimpleNamespace(message=FakeMessage(content="Aguardo sua confirmação."))])
        completions = SimpleNamespace(create=Mock(side_effect=[first, second]))
        provider = OpenAIProvider.__new__(OpenAIProvider)
        provider._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
        provider._model = "test-model"
        executor = Mock(return_value={"status": "approval_required", "message": "Confirme a exclusão."})

        answer = provider.generate_with_tools("Exclua o arquivo", tools=[], tool_executor=executor)

        self.assertEqual(answer, "Aguardo sua confirmação.")
        self.assertEqual(completions.create.call_count, 2)
        self.assertEqual(completions.create.call_args.kwargs["tool_choice"], "auto")


class AgentRuntimeSafetyTests(unittest.TestCase):
    def setUp(self):
        self.runtime = AgentRuntime()

    def test_secret_files_are_blocked(self):
        for name in (".env", ".env.local", "my_passwords.txt", "api_key.json"):
            with self.subTest(name=name):
                with self.assertRaises(PermissionError):
                    self.runtime._path(str(Path(tempfile.gettempdir()) / name))

    def test_critical_windows_directories_are_not_writable(self):
        with self.assertRaises(PermissionError):
            self.runtime._assert_writable(Path("C:/Windows/System32/test.txt"))

    def test_file_write_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "note.txt"
            result = self.runtime.execute_tool(
                "filesystem_write_text", {"path": str(target), "content": "preservado"}
            )
            self.assertEqual(result["status"], "approval_required")
            self.assertFalse(target.exists())
            self.runtime.confirm_pending()
            self.assertEqual(target.read_text(encoding="utf-8"), "preservado")

    def test_file_delete_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "delete-me.txt"
            target.write_text("x", encoding="utf-8")
            result = self.runtime.execute_tool("filesystem_delete", {"path": str(target)})
            self.assertEqual(result["status"], "approval_required")
            self.assertTrue(target.exists())
            self.runtime.cancel_pending()
            self.assertTrue(target.exists())

    def test_sensitive_browser_click_is_held_for_confirmation(self):
        self.runtime.browser.is_running = Mock(return_value=True)
        self.runtime.browser.click = Mock(side_effect=ApprovalRequired("Confirme pagamento."))
        result = self.runtime.execute_tool("browser_click", {"selector": "#pay"})
        self.assertEqual(result["status"], "approval_required")
        self.runtime.browser.click = Mock(return_value="Pagamento confirmado.")
        self.runtime.confirm_pending()
        self.runtime.browser.click.assert_called_once_with("#pay", confirmed=True)

    def test_enter_key_requires_confirmation(self):
        self.runtime.desktop.press_keys = Mock(return_value="Enter enviado.")
        result = self.runtime.execute_tool("computer_press_keys", {"combination": "enter"})
        self.assertEqual(result["status"], "approval_required")
        self.runtime.confirm_pending()
        self.runtime.desktop.press_keys.assert_called_once_with("enter")

    def test_sensitive_ui_controls_are_detected(self):
        self.assertTrue(WindowsUIAutomation._sensitive("Botão Finalizar compra"))
        self.assertTrue(WindowsUIAutomation._sensitive("Campo de senha"))
        self.assertFalse(WindowsUIAutomation._sensitive("Pesquisar"))

    def test_running_browser_navigates_to_requested_url(self):
        browser = ChromeCDP()
        browser.is_running = Mock(return_value=True)
        browser.navigate = Mock(return_value="Navegação iniciada.")
        browser.start("https://example.com")
        browser.navigate.assert_called_once_with("https://example.com")


if __name__ == "__main__":
    unittest.main()


class ExpandedFilesystemAndDesktopTests(unittest.TestCase):
    def setUp(self):
        self.runtime = AgentRuntime()

    def test_copy_file_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.txt"
            destination = Path(folder) / "copy.txt"
            source.write_text("copy-data", encoding="utf-8")
            result = self.runtime.execute_tool(
                "filesystem_copy", {"source": str(source), "destination": str(destination)}
            )
            self.assertEqual(result["status"], "approval_required")
            self.assertFalse(destination.exists())
            self.runtime.confirm_pending()
            self.assertEqual(destination.read_text(encoding="utf-8"), "copy-data")

    def test_move_file_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.txt"
            destination = Path(folder) / "moved.txt"
            source.write_text("move-data", encoding="utf-8")
            result = self.runtime.execute_tool(
                "filesystem_move", {"source": str(source), "destination": str(destination)}
            )
            self.assertEqual(result["status"], "approval_required")
            self.assertTrue(source.exists())
            self.runtime.confirm_pending()
            self.assertFalse(source.exists())
            self.assertEqual(destination.read_text(encoding="utf-8"), "move-data")

    def test_filesystem_search_finds_filename_without_reading_secrets(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "project-report.txt").write_text("x", encoding="utf-8")
            (Path(folder) / ".env.local").write_text("secret", encoding="utf-8")
            result = self.runtime.execute_tool(
                "filesystem_search", {"root": folder, "query": "report"}
            )
            self.assertEqual(result["status"], "ok")
            self.assertEqual(len(result["result"]["matches"]), 1)
            self.assertIn("project-report.txt", result["result"]["matches"][0])

    def test_sensitive_control_click_is_confirmed_then_executed(self):
        self.runtime.uia.click_control = Mock(side_effect=ApprovalRequired("Confirme o botão excluir."))
        result = self.runtime.execute_tool(
            "computer_click_control",
            {"window_title": "Editor", "control_name": "Excluir arquivo"},
        )
        self.assertEqual(result["status"], "approval_required")
        self.runtime.uia.click_control = Mock(return_value="Controle acionado.")
        self.runtime.confirm_pending()
        self.runtime.uia.click_control.assert_called_once_with(
            "Editor", "Excluir arquivo", confirmed=True
        )

    def test_close_window_requires_explicit_approval_then_targets_named_window(self):
        self.runtime.desktop.list_windows = Mock(return_value=[{"title": "Sem título - Bloco de Notas"}])
        self.runtime.desktop.focus_window = Mock(return_value="Sem título - Bloco de Notas")
        self.runtime.desktop.press_keys = Mock(return_value="Teclas enviadas: alt+f4.")
        result = self.runtime.execute_tool("computer_close_window", {"title": "Bloco de Notas"})
        self.assertEqual(result["status"], "approval_required")
        self.runtime.desktop.press_keys.assert_not_called()
        self.runtime.desktop.list_windows = Mock(side_effect=[
            [{"title": "Sem título - Bloco de Notas"}], [],
        ])
        result = self.runtime.confirm_pending()
        self.assertIn("fechada", result)
        self.runtime.desktop.focus_window.assert_called_once_with("Sem título - Bloco de Notas")
        self.runtime.desktop.press_keys.assert_called_once_with("alt+f4")

    def test_close_window_does_not_choose_save_or_discard_dialog(self):
        self.runtime.desktop.list_windows = Mock(return_value=[{"title": "Sem título - Bloco de Notas"}])
        self.runtime.desktop.focus_window = Mock(return_value="Sem título - Bloco de Notas")
        self.runtime.desktop.press_keys = Mock(return_value="Teclas enviadas: alt+f4.")
        result = self.runtime.execute_tool("computer_close_window", {"title": "Bloco de Notas"})
        self.assertEqual(result["status"], "approval_required")
        self.runtime.confirm_pending()
        self.runtime.desktop.press_keys.assert_called_once_with("alt+f4")

    def test_focus_window_tool_routes_to_desktop_controller(self):
        self.runtime.desktop.focus_window = Mock(return_value="Chrome")
        result = self.runtime.execute_tool("computer_focus_window", {"title": "Chrome"})
        self.assertEqual(result["status"], "ok")
        self.runtime.desktop.focus_window.assert_called_once_with("Chrome")


class SoftwareInstallationTests(unittest.TestCase):
    def setUp(self):
        self.runtime = AgentRuntime()

    def test_software_search_parses_winget_ids_without_shell(self):
        table = (
            "Name                               Id                        Version         Match\n"
            "------------------------------------------------------------------------------------------\n"
            "7-Zip                              7zip.7zip                 26.06           Moniker: 7zip\n"
            "NanaZip                            M2Team.NanaZip            7.0.1882.0      Tag: 7zip\n"
        )
        completed = subprocess.CompletedProcess([], 0, stdout=table, stderr="")
        with (
            patch("automation.agent_runtime.shutil.which", return_value="winget.exe"),
            patch("automation.agent_runtime.subprocess.run", return_value=completed) as run,
        ):
            result = self.runtime.execute_tool("software_search", {"query": "7zip"})

        self.assertEqual(result["status"], "ok")
        packages = result["result"]["packages"]
        self.assertEqual(packages[0]["id"], "7zip.7zip")
        self.assertEqual(packages[1]["id"], "M2Team.NanaZip")
        self.assertFalse(run.call_args.kwargs["shell"])
        self.assertIn("--source", run.call_args.args[0])
        self.assertIn("winget", run.call_args.args[0])

    def test_software_install_requires_confirmation_and_does_not_accept_package_terms(self):
        self.runtime._winget_packages["7zip.7zip"] = {
            "name": "7-Zip", "id": "7zip.7zip", "version": "26.06", "match": "",
        }
        details = subprocess.CompletedProcess(
            [], 0,
            stdout="Found 7-Zip [7zip.7zip]\nVersion: 26.06\nPublisher: Igor Pavlov\nLicense: LGPL-2.1-or-later",
            stderr="",
        )
        installed = subprocess.CompletedProcess([], 0, stdout="Successfully installed", stderr="")
        with (
            patch("automation.agent_runtime.shutil.which", return_value="winget.exe"),
            patch("automation.agent_runtime.subprocess.run", side_effect=[details, installed]) as run,
        ):
            result = self.runtime.execute_tool(
                "software_install", {"package_id": "7zip.7zip"}
            )
            self.assertEqual(result["status"], "approval_required")
            self.assertIn("7-Zip", result["message"])
            self.assertIn("License", result["message"])
            self.assertEqual(run.call_count, 1)

            completed_text = self.runtime.confirm_pending()

        self.assertIn("instalação", completed_text)
        self.assertEqual(run.call_count, 2)
        install_args = run.call_args.args[0]
        self.assertEqual(install_args[1], "install")
        self.assertIn("--exact", install_args)
        self.assertIn("7zip.7zip", install_args)
        self.assertNotIn("--accept-package-agreements", install_args)
        self.assertFalse(run.call_args.kwargs["shell"])

    def test_software_install_rejects_package_id_not_returned_by_search(self):
        with patch("automation.agent_runtime.subprocess.run") as run:
            result = self.runtime.execute_tool(
                "software_install", {"package_id": "Unknown.Package"}
            )
        self.assertEqual(result["status"], "error")
        self.assertIn("Pesquise primeiro", result["message"])
        run.assert_not_called()

class SecretRedactionTests(unittest.TestCase):
    def test_redacts_api_keys_tokens_and_password_assignments(self):
        from automation.redaction import redact_sensitive_text
        sample = (
            "OPENAI_API_KEY=sk-abcdefghijklmnopqrstuvwxyz123456\n"
            "access_token: very-secret-token-value\n"
            "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.signature.payload"
        )
        result = redact_sensitive_text(sample)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz123456", result)
        self.assertNotIn("very-secret-token-value", result)
        self.assertNotIn("eyJhbGciOiJIUzI1NiJ9.signature.payload", result)
        self.assertIn("[REDACTED]", result)

    def test_redacts_private_key_blocks(self):
        from automation.redaction import redact_sensitive_text
        sample = "-----BEGIN RSA PRIVATE KEY-----\nprivate-material\n-----END RSA PRIVATE KEY-----"
        result = redact_sensitive_text(sample)
        self.assertNotIn("private-material", result)
        self.assertIn("[REDACTED_PRIVATE_KEY]", result)


class OpenAgentIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.runtime = AgentRuntime()
        self.runtime.open_agent = Mock()
        self.runtime.open_agent.available.return_value = True
        self.runtime.browser.start = Mock()

    def test_web_subagent_is_registered_and_uses_browser_use(self):
        names = {
            item["function"]["name"]
            for item in self.runtime.tool_definitions()
        }
        self.assertIn("agent_web_task", names)
        result = self.runtime.execute_tool(
            "agent_web_task", {"task": "Pesquise documentação oficial do Python."}
        )
        self.assertEqual(result["status"], "approval_required")
        self.runtime.open_agent.run_task.assert_not_called()
        self.runtime.confirm_pending()
        self.runtime.open_agent.run_task.assert_called_once_with(
            "Pesquise documentação oficial do Python.", computer=False, approved=True
        )
        self.runtime.browser.start.assert_called_once_with()

    def test_ui_tars_requires_explicit_approval_before_desktop_control(self):
        result = self.runtime.execute_tool(
            "agent_computer_task", {"task": "Abra o Bloco de Notas."}
        )
        self.assertEqual(result["status"], "approval_required")
        self.runtime.open_agent.run_task.assert_not_called()
        self.runtime.confirm_pending()
        self.runtime.open_agent.run_task.assert_called_once_with(
            "Abra o Bloco de Notas.", computer=True, approved=True
        )
        self.runtime.browser.start.assert_not_called()

    def test_ui_tars_cancellation_does_not_launch_subagent(self):
        result = self.runtime.execute_tool(
            "agent_computer_task", {"task": "Clique em um botão."}
        )
        self.assertEqual(result["status"], "approval_required")
        self.runtime.cancel_pending()
        self.runtime.open_agent.run_task.assert_not_called()

    def test_subagents_are_disabled_without_supported_provider_credentials(self):
        self.runtime.configure_subagents(
            SimpleNamespace(ai_provider="ollama", openai_api_key="", openai_model="local")
        )
        self.assertIsNone(self.runtime.open_agent)

    def test_groq_free_configures_openagent_without_exposing_openai_key(self):
        self.runtime.configure_subagents(SimpleNamespace(
            ai_provider="groq",
            groq_api_key="groq-test-key",
            groq_model="openai/gpt-oss-120b",
            openai_api_key="must-not-be-used",
            openai_model="gpt-4o-mini",
        ))
        self.assertEqual(self.runtime.open_agent.api_key, "groq-test-key")
        self.assertEqual(self.runtime.open_agent.model, "openai/gpt-oss-120b")
        self.assertEqual(
            self.runtime.open_agent.base_url,
            "https://api.groq.com/openai/v1",
        )

    def test_open_agent_bridge_passes_groq_endpoint_and_key_to_child(self):
        bridge = OpenAgentBridge(
            api_key="groq-test-key",
            model="openai/gpt-oss-120b",
            base_url="https://api.groq.com/openai/v1",
        )
        bridge.available = Mock(return_value=True)
        completed = subprocess.CompletedProcess([], 0, stdout="tarefa concluída", stderr="")
        with patch("automation.open_agent_bridge.subprocess.run", return_value=completed) as run:
            result = bridge.run_task("Pesquise documentação pública.", approved=True)
        self.assertEqual(result, "tarefa concluída")
        child_env = run.call_args.kwargs["env"]
        self.assertEqual(child_env["OPENAI_BASE_URL"], "https://api.groq.com/openai/v1")
        self.assertEqual(child_env["OPENAI_API_KEY"], "groq-test-key")
        self.assertEqual(child_env["OPENAI_MODEL"], "openai/gpt-oss-120b")

    def test_open_agent_bridge_refuses_unapproved_delegation(self):
        bridge = OpenAgentBridge(api_key="not-a-real-key", model="test-model")
        with self.assertRaises(PermissionError):
            bridge.run_task("Do not execute", computer=False)

