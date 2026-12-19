from __future__ import annotations

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ai.engine import AIEngine
from core.memory import Memory
from core.services.settings import Settings
from voice.speaker import JarvisSpeaker, _prosody


class ImprovementTests(unittest.TestCase):
    def test_brainstorm_continues_for_followup_and_can_stop(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}):
            engine = AIEngine(Settings.from_environment())
        history = [{"role": "user", "content": "Quero um brainstorm"},
                   {"role": "assistant", "content": "Qual é sua ideia?"}]
        self.assertIn("O DEMÔNIO", engine._system_prompt_for("Minha ideia é vender livros", conversation_history=history))
        self.assertNotIn("O DEMÔNIO", engine._system_prompt_for("encerrar brainstorm", conversation_history=history))
        stopped = [{"role": "user", "content": "encerrar brainstorm"},
                   {"role": "assistant", "content": "Conselho encerrado."}]
        self.assertNotIn("O DEMÔNIO", engine._system_prompt_for("Qual é a previsão?", conversation_history=stopped))

    def test_natural_idea_activates_council_without_keyword(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "off"}):
            engine = AIEngine(Settings.from_environment())
        for prompt in ("Minha ideia é abrir uma loja", "Tenho uma ideia para reduzir custos"):
            self.assertIn("O DEMÔNIO", engine._system_prompt_for(prompt))
        self.assertNotIn("O DEMÔNIO", engine._system_prompt_for("Que horas são?"))

    def test_memory_deletion_is_scoped(self):
        with tempfile.TemporaryDirectory() as temp:
            memory = Memory(Path(temp) / "memory.db")
            a, b = memory.create_session(), memory.create_session()
            memory.save("user", "primeira", a); memory.save("user", "segunda", b)
            memory.remember("algo importante")
            memory.clear_session_history(a)
            self.assertEqual(memory.get_history(a), [])
            self.assertEqual(memory.get_history(b)[0]["content"], "segunda")
            self.assertTrue(memory.list_memories())
            memory.clear_saved_memories()
            self.assertEqual(memory.list_memories(), [])
            self.assertEqual(memory.search_memories("algo importante"), [])
            memory.close()

    def test_voice_selection_and_prosody(self):
        speaker = JarvisSpeaker()
        speaker.voices = [SimpleNamespace(name="Maria", id="pt-BR-Maria", gender="Female", languages="pt-BR"),
                          SimpleNamespace(name="Antonio", id="pt-BR-Antonio", gender="Male", languages="pt-BR")]
        with patch.dict(os.environ, {"EDGE_TTS_VOICE": "pt-BR-AntonioNeural", "EDGE_TTS_PITCH": "-15", "EDGE_TTS_RATE": "999"}):
            self.assertEqual(speaker._select_voice().name, "Antonio")
            self.assertEqual(_prosody("EDGE_TTS_PITCH", 0, "Hz"), "-15Hz")
            self.assertEqual(_prosody("EDGE_TTS_RATE", 0, "%"), "+50%")
        with patch.dict(os.environ, {"EDGE_TTS_VOICE": "pt-BR-FranciscaNeural"}):
            self.assertEqual(speaker._select_voice().name, "Maria")

    def test_installer_does_not_overwrite_project_files(self):
        script = (Path(__file__).resolve().parents[2] / "install.ps1").read_text(encoding="utf-8")
        self.assertNotIn("Set-Content", script)
        self.assertIn('if (-not (Test-Path $envFile))', script)
        self.assertIn("$PSScriptRoot", script)


if __name__ == "__main__":
    unittest.main()
