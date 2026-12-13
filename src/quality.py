"""Contrôle qualité automatique (0 token) avant la critique /20 : forme, mots interdits, longueurs."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from .schema import Package

ROOT = Path(__file__).resolve().parent.parent
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
MAX_WORDS_SENTENCE = 15
MAX_WORDS_IG_SLIDE = 20


def _banned() -> list[str]:
    dna = yaml.safe_load((ROOT / "config" / "brand_dna.yaml").read_text(encoding="utf-8"))
    out = []
    for item in dna["style_rules"]["banned_vocabulary"]:
        out += [x.strip().lower() for x in item.split("/") if x.strip()]
    return out


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?:])\s+|\n+", text)
    return [p.strip(" •-") for p in parts if p.strip(" •-")]


def _seconds(ts: str) -> int:
    end = ts.split("-")[-1].strip()
    m, s = end.split(":")
    return int(m) * 60 + int(s)


def check(pkg: Package) -> list[str]:
    errors: list[str] = []
    a = pkg.content_package.assets
    texts: dict[str, str] = {
        "linkedin_post": "\n".join([a.linkedin_post.hook, a.linkedin_post.body, a.linkedin_post.call_to_action]),
        "linkedin_carousel": "\n".join(f"{s.headline}\n{s.subheadline}" for s in a.linkedin_carousel.slides),
        "instagram_carousel": "\n".join(s.text for s in a.instagram_carousel.slides),
        "instagram_reel": "\n".join([a.instagram_reel.hook_3s] + [l.audio for l in a.instagram_reel.script]),
        "instagram_stories": "\n".join(s.content for s in a.instagram_stories),
    }
    banned = _banned()
    for name, t in texts.items():
        low = t.lower()
        if "!" in t:
            errors.append(f"{name} : point d'exclamation interdit")
        if EMOJI.search(t):
            errors.append(f"{name} : emoji interdit")
        for b in banned:
            if re.search(rf"\b{re.escape(b)}", low):
                errors.append(f"{name} : mot interdit « {b} »")
        if name != "linkedin_carousel":
            for s in _sentences(t):
                n = len(s.split())
                if n > MAX_WORDS_SENTENCE:
                    errors.append(f"{name} : phrase de {n} mots (max {MAX_WORDS_SENTENCE}) « {s[:60]}… »")
    for s in a.instagram_carousel.slides:
        n = len(s.text.split())
        if n > MAX_WORDS_IG_SLIDE:
            errors.append(f"instagram_carousel slide {s.slide} : {n} mots (max {MAX_WORDS_IG_SLIDE})")
    if a.linkedin_carousel.total_slides != len(a.linkedin_carousel.slides):
        errors.append("linkedin_carousel : total_slides ne correspond pas au nombre de slides")
    try:
        if a.instagram_reel.script and _seconds(a.instagram_reel.script[-1].timestamp) > 45:
            errors.append("instagram_reel : plus de 45 secondes")
    except ValueError:
        errors.append("instagram_reel : timestamp illisible (format 00:00-00:04)")
    if a.instagram_stories[-1].type != "interactive_poll" or not a.instagram_stories[-1].options:
        errors.append("instagram_stories : la 4e story doit être un sondage avec options")
    return errors
