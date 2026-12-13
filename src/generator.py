"""Phase 3 seulement (serveur + API Anthropic). En phase 1, Claude Code écrit le JSON lui-même (voir CLAUDE.md).

Même logique que le blueprint : prompt système éditorial + ADN de marque, sortie JSON stricte, validée par le schéma,
puis contrôle qualité automatique et boucle de réécriture (2 essais max).
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from .quality import check
from .schema import Package

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent


class ContentGenerationError(Exception):
    pass


class NextCloseEngine:
    def __init__(self) -> None:
        from anthropic import Anthropic  # importé ici : inutile en phase 1

        if not os.getenv("ANTHROPIC_API_KEY"):
            raise ValueError("ANTHROPIC_API_KEY manquant (phase 3 uniquement).")
        self.client = Anthropic()
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        self.dna = yaml.safe_load((ROOT / "config" / "brand_dna.yaml").read_text(encoding="utf-8"))
        self.system = "\n\n".join((ROOT / "prompts" / f).read_text(encoding="utf-8") for f in ("editorial_system.md", "critic_loop.md"))
        self.example = (ROOT / "storage" / "packages" / "exemple.json").read_text(encoding="utf-8")

    def _ask(self, content: str) -> dict[str, Any]:
        r = self.client.messages.create(model=self.model, max_tokens=6000, system=self.system, messages=[{"role": "user", "content": content}])
        text = r.content[0].text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ContentGenerationError(f"JSON illisible : {e}\n{text[:500]}")

    def generate(self, raw_input: str, context_tag: str = "general") -> Package:
        batch_id = f"bch_{datetime.now():%Y_%m_%d_%H%M%S}"
        prompt = (
            f"ADN de marque (YAML) :\n{yaml.safe_dump(self.dna, allow_unicode=True)}\n\n"
            f"Exemple de format attendu (les chiffres de l'exemple sont fictifs, ne jamais les réutiliser) :\n{self.example}\n\n"
            f"batch_id à utiliser : {batch_id}\nContexte : {context_tag}\nNote terrain :\n\"\"\"{raw_input}\"\"\"\n\n"
            "Renvoie uniquement le JSON complet, critic_evaluation compris."
        )
        data = self._ask(prompt)
        for _ in range(2):
            pkg = Package.model_validate(data)
            errors = check(pkg)
            if not errors and pkg.critic_evaluation and pkg.critic_evaluation.score >= 16:
                return pkg
            data = self._ask(prompt + "\n\nVersion précédente :\n" + json.dumps(data, ensure_ascii=False) +
                             "\n\nCorrige ces problèmes et renvoie le JSON complet :\n- " + "\n- ".join(errors or ["note critique < 16/20"]))
        pkg = Package.model_validate(data)
        if check(pkg) and pkg.critic_evaluation:
            pkg.critic_evaluation.verdict = "HUMAN_REVIEW"
        return pkg
