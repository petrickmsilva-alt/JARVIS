from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.services.skills import SkillManager
from core.services.settings import Settings
from ai.engine import AIEngine


class SkillManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def add_skill(self, slug: str, name: str, keywords: list[str], body: str):
        folder = self.root / slug
        folder.mkdir()
        encoded = ", ".join(repr(item) for item in keywords)
        (folder / "skill.toml").write_text(
            f'name = "{name}"\nkeywords = [{encoded}]\n',
            encoding="utf-8",
        )
        (folder / "SKILL.md").write_text(body, encoding="utf-8")

    def test_loads_only_matching_skill_on_demand(self):
        self.add_skill("erp", "Brobond ERP", ["brobond", "estoque"], "# Regras ERP")
        self.add_skill("research", "Pesquisa", ["pesquisa", "fontes"], "# Regras pesquisa")
        manager = SkillManager(self.root)
        context = manager.build_context("Preciso auditar o estoque da Brobond")
        self.assertIn("Regras ERP", context)
        self.assertNotIn("Regras pesquisa", context)

    def test_normalizes_accents_and_case(self):
        self.add_skill("research", "Pesquisa", ["evidencia"], "# Evidências")
        manager = SkillManager(self.root)
        self.assertIn("Evidências", manager.build_context("Quero uma análise de EVIDÊNCIA"))

    def test_returns_no_skill_for_unrelated_prompt(self):
        self.add_skill("erp", "Brobond ERP", ["brobond", "estoque"], "# Regras ERP")
        manager = SkillManager(self.root)
        self.assertEqual(manager.build_context("Qual é a previsão do tempo?"), "")

    def test_limits_number_of_skills(self):
        self.add_skill("a", "A", ["brobond", "estoque"], "# A")
        self.add_skill("b", "B", ["brobond", "estoque"], "# B")
        self.add_skill("c", "C", ["brobond", "estoque"], "# C")
        manager = SkillManager(self.root)
        self.assertLessEqual(len(manager.matching_skills("Brobond estoque")), 2)

    def test_ignores_oversized_skill_file(self):
        self.add_skill("large", "Grande", ["brobond"], "#" + ("x" * 9000))
        manager = SkillManager(self.root)
        self.assertEqual(manager.build_context("Brobond"), "")

    def test_brainstorm_skill_is_prioritized_and_injected(self):
        with patch.dict("os.environ", {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        provider = Mock()
        provider.generate.return_value = "debate"
        engine.provider = provider
        engine.ask("Brainstorm sobre vendas, estoque, ERP e Brobond: minha ideia")
        prompt = provider.generate.call_args.kwargs["system_prompt"]
        for text in ("Brainstorm — Conselho de Decisão", "O ANJO", "O DEMÔNIO", "O JUIZ"):
            self.assertIn(text, prompt)

    def test_brainstorm_synonyms_activate_skill(self):
        manager = SkillManager()
        for phrase in ("advogado do diabo", "debate multiagente", "conselho de decisão"):
            self.assertIn("O DEMÔNIO", manager.build_context(phrase))

    def test_ai_engine_injects_skill_into_provider_system_prompt(self):
        with patch.dict("os.environ", {"AI_PROVIDER": "off"}, clear=False):
            engine = AIEngine(Settings.from_environment())
        provider = Mock()
        provider.name = "mock"
        provider.generate.return_value = "resposta"
        engine.provider = provider
        result = engine.ask("Preciso auditar o Brobond ERP e o estoque")
        self.assertEqual(result, "resposta")
        system_prompt = provider.generate.call_args.kwargs["system_prompt"]
        self.assertIn("SKILL ESPECIALIZADA: Brobond ERP", system_prompt)
        provider.close = Mock()
        engine.close()


if __name__ == "__main__":
    unittest.main()
