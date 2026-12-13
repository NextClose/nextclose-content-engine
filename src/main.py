"""Point d'entrée.

  python -m src.main check   <package.json>   contrôle automatique (schéma, mots interdits, longueurs)
  python -m src.main render  <package.json>   carrousels PNG + PDF LinkedIn
  python -m src.main publish <package.json> --linkedin [--instagram URL1,URL2,...] --confirm
  python -m src.main generate <note.txt>      phase 3 seulement (API Anthropic)

En phase 3, `uvicorn src.main:app` expose les mêmes actions en HTTP (bot Telegram, cron).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .quality import check
from .schema import Package


def load(path: str) -> Package:
    return Package.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def cmd_check(path: str) -> int:
    try:
        pkg = load(path)
    except Exception as e:  # erreur de schéma
        print(f"SCHÉMA INVALIDE\n{e}")
        return 1
    errors = check(pkg)
    for e in errors:
        print("•", e)
    ce = pkg.critic_evaluation
    print(f"\n{len(errors)} erreur(s). Critique : {ce.score}/20 {ce.verdict}" if ce else f"\n{len(errors)} erreur(s). Critique /20 pas encore remplie.")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="nextclose-content")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "render", "generate"):
        sub.add_parser(name).add_argument("path")
    pub = sub.add_parser("publish")
    pub.add_argument("path")
    pub.add_argument("--linkedin", action="store_true")
    pub.add_argument("--instagram", help="URL publiques des slides, séparées par des virgules")
    pub.add_argument("--confirm", action="store_true", help="obligatoire : Kyllian a validé ce contenu")
    a = ap.parse_args(argv)

    if a.cmd == "check":
        return cmd_check(a.path)
    if a.cmd == "render":
        if cmd_check(a.path):
            print("Rendu annulé : corriger d'abord les erreurs.")
            return 1
        from .visual_renderer import render_package
        print(json.dumps(render_package(load(a.path)), ensure_ascii=False, indent=2))
        return 0
    if a.cmd == "generate":
        from .generator import NextCloseEngine
        from .ingest import load as ingest
        pkg = NextCloseEngine().generate(ingest(a.path))
        out = Path("storage/packages") / f"{pkg.batch_id}.json"
        out.write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
        print(out)
        return 0
    if a.cmd == "publish":
        if not a.confirm:
            print("Refusé : ajouter --confirm seulement après l'accord explicite de Kyllian.")
            return 1
        from .publisher import publish_instagram_carousel, publish_linkedin
        pkg = load(a.path)
        if pkg.critic_evaluation is None or pkg.critic_evaluation.verdict != "APPROVED" or check(pkg):
            print("Refusé : le package doit passer le contrôle et être APPROVED.")
            return 1
        if a.linkedin:
            print("LinkedIn :", publish_linkedin(pkg))
        if a.instagram:
            print("Instagram :", publish_instagram_carousel(pkg, [u.strip() for u in a.instagram.split(",") if u.strip()]))
        return 0
    return 1


try:  # API HTTP optionnelle (phase 3)
    from fastapi import FastAPI

    app = FastAPI(title="NextClose content engine")

    @app.post("/check")
    def http_check(package: dict) -> dict:
        pkg = Package.model_validate(package)
        return {"errors": check(pkg)}
except ImportError:  # pragma: no cover
    app = None


if __name__ == "__main__":
    sys.exit(main())
