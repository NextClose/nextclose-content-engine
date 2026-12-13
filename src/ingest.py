"""Module 2 : ingestion de la matière terrain (note texte, transcription Fathom, export CRM).

python -m src.ingest <fichier>  -> affiche le texte nettoyé, prêt à être donné à l'agent.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_CHARS = 12000  # une transcription d'appel entière n'est pas utile : on garde l'essentiel


def clean(text: str) -> str:
    text = re.sub(r"\r", "", text)
    text = re.sub(r"^\s*\d{1,2}:\d{2}(:\d{2})?\s*", "", text, flags=re.M)  # horodatages en début de ligne
    text = re.sub(r"\b(euh+|hum+|bah|ben|du coup)\b[, ]*", "", text, flags=re.I)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load(path: str) -> str:
    raw = Path(path).read_text(encoding="utf-8", errors="ignore")
    out = clean(raw)
    if len(out) > MAX_CHARS:
        out = out[:MAX_CHARS] + "\n[… transcription coupée : demander à Kyllian le passage clé si besoin]"
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage : python -m src.ingest <fichier>")
    print(load(sys.argv[1]))
