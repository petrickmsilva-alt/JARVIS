"""Smoke tests for the Windows desktop UI; no microphone or network required."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch


@unittest.skipUnless(sys.platform == "win32", "A interface de produção usa APIs Windows")
class HudInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from core.services.settings import Settings
        from interface.views.main_window import MainWindow
        self.temp = tempfile.TemporaryDirectory()
        settings = replace(Settings.from_environment(), database_path=Path(self.temp.name) / "test.db", ai_provider="off")
        self.settings_patch = patch("interface.views.main_window.Settings.from_environment", return_value=settings)
        self.tray_patch = patch.object(MainWindow, "_create_tray")
        self.prefs_patch = patch("interface.views.main_window.QSettings")
        self.startup_patch = patch.object(MainWindow, "_startup_script", return_value=Path(self.temp.name) / "absent.cmd")
        self.settings_patch.start(); self.tray_patch.start(); prefs = self.prefs_patch.start(); self.startup_patch.start()
        prefs.return_value.value.return_value = False
        self.window = MainWindow()
        self.window.tray = None

    def tearDown(self):
        self.window._quit_requested = True
        self.window.close()
        self.startup_patch.stop(); self.prefs_patch.stop(); self.tray_patch.stop(); self.settings_patch.stop()
        self.temp.cleanup()

    def test_hud_renders_and_keeps_controls(self):
        self.window.show()
        self.app.processEvents()
        self.assertFalse(self.window.centralWidget().background.isNull())
        self.assertFalse(self.window.voice_orb.grab().isNull())
        self.assertTrue(self.window.prompt_input.isVisible())
        self.assertTrue(self.window.dictation_button.isVisible())
        self.assertFalse(hasattr(self.window, "sessions"))
        self.assertTrue(self.window.voice_button.isVisible())
        self.assertTrue(self.window.send_button.isVisible())
        self.assertTrue(self.window.clock_label.text())

    def test_dictation_appends_to_draft_without_sending(self):
        self.window.prompt_input.setText("Meu rascunho")
        self.window._on_dictation_text("com pontuação e Goiás.")
        self.assertEqual(self.window.prompt_input.text(), "Meu rascunho com pontuação e Goiás.")
        self.assertEqual(self.window.memory.get_history(self.window.session_id), [])

    def test_message_body_is_plain_text(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QLabel
        from interface.views.main_window import MessageBubble
        bubble = MessageBubble("user", "<b>conteúdo literal</b>")
        body = bubble.findChild(QLabel, "message_body")
        self.assertEqual(body.textFormat(), Qt.TextFormat.PlainText)
        self.assertEqual(body.text(), "<b>conteúdo literal</b>")


if __name__ == "__main__":
    unittest.main()
