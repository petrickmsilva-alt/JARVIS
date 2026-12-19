import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from automation.windows.desktop import DesktopAutomationError, WindowsDesktop


class DynamicApplicationLauncherTests(unittest.TestCase):
    def test_launches_exact_start_menu_shortcut(self):
        with tempfile.TemporaryDirectory() as appdata, tempfile.TemporaryDirectory() as programdata:
            root = Path(appdata) / "Microsoft/Windows/Start Menu/Programs"
            root.mkdir(parents=True)
            shortcut = root / "Visual Studio Code.lnk"
            shortcut.touch()
            with patch.dict(os.environ, {"APPDATA": appdata, "PROGRAMDATA": programdata}), patch.object(os, "startfile", create=True) as startfile:
                result = WindowsDesktop().open_application("visual studio code")
            self.assertEqual(result, "Aplicativo iniciado: Visual Studio Code.")
            startfile.assert_called_once_with(str(shortcut))

    def test_ambiguous_shortcuts_are_not_launched(self):
        with tempfile.TemporaryDirectory() as appdata, tempfile.TemporaryDirectory() as programdata:
            root = Path(appdata) / "Microsoft/Windows/Start Menu/Programs"
            root.mkdir(parents=True)
            (root / "Visual Studio Code.lnk").touch()
            (root / "Visual Studio Installer.lnk").touch()
            with patch.dict(os.environ, {"APPDATA": appdata, "PROGRAMDATA": programdata}), patch.object(os, "startfile", create=True) as startfile:
                with self.assertRaises(DesktopAutomationError):
                    WindowsDesktop().open_application("visual studio")
            startfile.assert_not_called()

    def test_app_name_normalization_ignores_accents_and_punctuation(self):
        self.assertEqual(WindowsDesktop._normalize_app_name("  Áudio & Vídeo  "), "audio video")


if __name__ == "__main__":
    unittest.main()
