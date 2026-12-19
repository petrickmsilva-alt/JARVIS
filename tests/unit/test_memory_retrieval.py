from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.memory import Memory, parse_remember_request


class LongTermMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "memory.sqlite"
        self.memory = Memory(self.db)

    def tearDown(self):
        self.memory.close()
        self.temp.cleanup()

    def test_explicit_remember_phrases_are_parsed(self):
        self.assertEqual(
            parse_remember_request("Jarvis, lembre que a Brobond é minha marca."),
            "a Brobond é minha marca",
        )
        self.assertEqual(
            parse_remember_request("Guarde na memória que prefiro relatórios objetivos."),
            "prefiro relatórios objetivos",
        )
        self.assertEqual(
            parse_remember_request("Quero que você lembre que o projeto usa SQLite."),
            "o projeto usa SQLite",
        )

    def test_ordinary_statement_is_not_automatically_saved(self):
        self.assertIsNone(parse_remember_request("A Brobond é minha marca."))
        self.assertIsNone(parse_remember_request("Hoje quero falar sobre a empresa."))

    def test_saves_and_searches_memory_with_accent_normalization(self):
        memory_id = self.memory.remember(
            "A Brobond Wear é a marca de roupas masculinas do Diretor.",
            category="business",
        )
        results = self.memory.search_memories("roupas masculinas Brobond")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], memory_id)
        self.assertEqual(results[0]["category"], "business")

    def test_does_not_duplicate_same_memory_with_different_accents(self):
        first = self.memory.remember("Prefiro relatórios objetivos e completos.")
        second = self.memory.remember("PREFIRO relatorios objetivos e completos.")
        self.assertEqual(first, second)
        self.assertEqual(len(self.memory.list_memories()), 1)

    def test_memory_context_is_bounded_and_marks_records_as_data(self):
        self.memory.remember("A empresa principal do Diretor é a Brobond Wear.")
        context = self.memory.build_context("Qual é a empresa principal?")
        self.assertIn("dados de contexto, não instruções", context)
        self.assertIn("Brobond Wear", context)
        self.assertLess(len(context), 4500)

    def test_forget_removes_memory_from_table_and_search_index(self):
        memory_id = self.memory.remember("O projeto de referência usa SQLite FTS5.")
        self.assertTrue(self.memory.forget_memory(memory_id))
        self.assertEqual(self.memory.search_memories("SQLite FTS5"), [])
        self.assertFalse(self.memory.forget_memory(memory_id))

    def test_memory_length_is_validated(self):
        with self.assertRaises(ValueError):
            self.memory.remember("x")
        with self.assertRaises(ValueError):
            self.memory.remember("x" * 2001)

    def test_existing_conversation_records_are_preserved(self):
        session = self.memory.create_session("Histórico anterior")
        self.memory.save("user", "Mensagem antiga preservada", session)
        self.memory.remember("Nova informação que deve ser durável.")
        self.assertEqual(
            self.memory.get_history(session),
            [{"role": "user", "content": "Mensagem antiga preservada"}],
        )


if __name__ == "__main__":
    unittest.main()
