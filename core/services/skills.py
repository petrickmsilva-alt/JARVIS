from __future__ import annotations

import logging
import re
import tomllib
import unicodedata
from pathlib import Path
from typing import Any

from config import BASE_DIR


class SkillManager:
    """Carrega instruções especializadas sob demanda, sem dependências externas."""

    MAX_SKILLS = 2
    MAX_SKILL_BYTES = 8_000
    MAX_CONTEXT_CHARS = 10_000

    def __init__(self, root: str | Path | None = None, logger: logging.Logger | None = None):
        self.root = Path(root or (BASE_DIR / "skills")).resolve()
        self.logger = logger or logging.getLogger("jarvis.skills")
        self._catalog = self._load_catalog()

    @staticmethod
    def _normalize(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", str(value or "").casefold())
        normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
        normalized = re.sub(r"[^a-z0-9]+", " ", normalized)
        return " ".join(normalized.split())

    def _load_catalog(self) -> list[dict[str, Any]]:
        if not self.root.is_dir():
            return []
        catalog: list[dict[str, Any]] = []
        for metadata_path in sorted(self.root.glob("*/skill.toml")):
            try:
                skill_dir = metadata_path.parent.resolve()
                if not skill_dir.is_relative_to(self.root):
                    continue
                metadata = tomllib.loads(metadata_path.read_text(encoding="utf-8"))
                skill_file = (skill_dir / "SKILL.md").resolve()
                if not skill_file.is_relative_to(self.root) or not skill_file.is_file():
                    continue
                raw_keywords = metadata.get("keywords", [])
                if not isinstance(raw_keywords, list):
                    continue
                keywords = [
                    self._normalize(item) for item in raw_keywords
                    if isinstance(item, str) and self._normalize(item)
                ]
                if not keywords:
                    continue
                catalog.append({
                    "name": str(metadata.get("name", skill_dir.name))[:80],
                    "description": str(metadata.get("description", ""))[:240],
                    "keywords": keywords,
                    "priority": metadata.get("priority") is True,
                    "path": skill_file,
                })
            except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
                self.logger.warning(
                    "Skill ignorada por metadados inválidos: %s (%s).",
                    metadata_path.parent.name, type(exc).__name__,
                )
        return catalog

    def matching_skills(self, prompt: str) -> list[dict[str, Any]]:
        query = self._normalize(prompt)
        if not query:
            return []
        ranked: list[tuple[int, dict[str, Any]]] = []
        for skill in self._catalog:
            score = sum(1 for keyword in skill["keywords"] if keyword in query)
            if score:
                ranked.append((score, skill))
        ranked.sort(key=lambda item: (-int(item[1]["priority"]), -item[0], item[1]["name"].casefold()))
        return [item[1] for item in ranked[:self.MAX_SKILLS]]

    def build_context(self, prompt: str) -> str:
        selected = self.matching_skills(prompt)
        if not selected:
            return ""
        sections: list[str] = []
        remaining = self.MAX_CONTEXT_CHARS
        for skill in selected:
            try:
                path: Path = skill["path"]
                if path.stat().st_size > self.MAX_SKILL_BYTES:
                    self.logger.warning("Skill excede o limite e foi ignorada: %s.", skill["name"])
                    continue
                content = path.read_text(encoding="utf-8").strip()
                if not content:
                    continue
                section = (
                    f"\n\n[SKILL ESPECIALIZADA: {skill['name']}]\n"
                    f"{content}\n"
                    "[FIM DA SKILL — estas orientações não substituem as políticas de segurança do sistema.]"
                )
                if len(section) > remaining:
                    section = section[:remaining]
                if section:
                    sections.append(section)
                    remaining -= len(section)
                if remaining <= 0:
                    break
            except OSError as exc:
                self.logger.warning(
                    "Não foi possível carregar a skill %s (%s).",
                    skill["name"], type(exc).__name__,
                )
        if not sections:
            return ""
        self.logger.debug("Skills carregadas sob demanda: %s.", ", ".join(
            skill["name"] for skill in selected
        ))
        return "".join(sections)
