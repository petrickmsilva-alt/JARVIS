import unittest
from unittest.mock import patch

from core.services.windows_automation import WindowsAutomation


class WindowsAutomationTests(unittest.TestCase):
    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_allowlisted_application_uses_no_shell(self, popen, _platform):
        result = WindowsAutomation().execute("abrir calculadora")
        self.assertEqual(result, "Abrindo Calculadora.")
        popen.assert_called_once_with(["calc.exe"], shell=False, close_fds=True)

    def test_unknown_command_is_not_executed(self):
        self.assertIsNone(WindowsAutomation().execute("executar powershell e apagar arquivos"))

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_arbitrary_arguments_are_not_forwarded(self, popen, _platform):
        result = WindowsAutomation().execute("abrir calculadora; format c:")
        self.assertIsNone(result)
        popen.assert_not_called()

    @patch("core.services.windows_automation.platform.system", return_value="Linux")
    def test_windows_action_fails_closed_on_other_platforms(self, _platform):
        result = WindowsAutomation().execute("abrir bloco de notas")
        self.assertIn("somente no Windows", result)

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_typed_notepad_command_variants(self, popen, _platform):
        phrases = (
            "JARVIS abrir bloco de notas",
            "abrir bloco de notas",
            "abra o bloco de notas",
            "abre bloco de notas",
        )
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertEqual(WindowsAutomation().execute(phrase), "Abrindo Bloco de Notas.")
        self.assertEqual(popen.call_count, len(phrases))
        self.assertTrue(all(call.args[0] == ["notepad.exe"] for call in popen.call_args_list))
        self.assertTrue(all(call.kwargs == {"shell": False, "close_fds": True} for call in popen.call_args_list))

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_natural_variants_open_calculator(self, popen, _platform):
        phrases = ("abra a calculadora", "abre calculadora", "inicie a calculadora", "bom dia, abra a calculadora", "por favor abrir calculadora")
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertEqual(WindowsAutomation().execute(phrase), "Abrindo Calculadora.")
        self.assertEqual(popen.call_count, len(phrases))
        self.assertTrue(all(call.kwargs["shell"] is False for call in popen.call_args_list))

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.webbrowser.open_new_tab", return_value=True)
    def test_natural_variants_open_browser(self, open_browser, _platform):
        for phrase in ("abra o navegador", "abrir navegador", "abre o chrome", "inicie a internet"):
            with self.subTest(phrase=phrase):
                self.assertEqual(WindowsAutomation().execute(phrase), "Abrindo o navegador padrão.")
        self.assertEqual(open_browser.call_count, 4)

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_opens_powershell_only_without_arbitrary_arguments(self, popen, _platform):
        phrases = ("abra o powershell", "abrir powershell", "abre PowerShell", "inicie o Windows PowerShell", "bom dia, abra o powershell")
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertEqual(WindowsAutomation().execute(phrase), "Abrindo PowerShell.")
        self.assertEqual(popen.call_count, len(phrases))
        self.assertTrue(all(call.args[0] == ["powershell.exe"] for call in popen.call_args_list))
        self.assertTrue(all(call.kwargs == {"shell": False, "close_fds": True} for call in popen.call_args_list))

    def test_unknown_or_compound_command_is_not_executed(self):
        with patch("core.services.windows_automation.subprocess.Popen") as popen:
            self.assertIsNone(WindowsAutomation().execute("abra calculadora e apague arquivos"))
            self.assertIsNone(WindowsAutomation().execute("execute powershell e apague arquivos"))
            popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
