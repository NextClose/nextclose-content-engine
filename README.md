# nextclose-content-engine

Agent IA de contenu organique NextClose pour LinkedIn et Instagram. Il transforme une note terrain en un post LinkedIn, un carrousel LinkedIn (PDF), un carrousel Instagram, un script de reel et 4 stories, contrôlés et notés sur 20.
Construit d'après le blueprint de Kyllian (`docs/blueprint-agent-contenu.pdf`).

| Brique du blueprint | Où |
|---|---|
| Module 1 : ADN de marque et garde-fous | `config/brand_dna.yaml`, `prompts/editorial_system.md` |
| Module 2 : ingestion terrain | `src/ingest.py` |
| Module 3 : usine multi-formats | Claude Code (phase 1) ou `src/generator.py` (phase 3, API) |
| Module 4 : contrôle, critique /20, rendu, distribution | `src/quality.py`, `prompts/critic_loop.md`, `src/visual_renderer.py`, `src/publisher.py` |

## Phase 1 : Claude Code + Claude Pro (aucun coût d'API)

Une seule fois :

```bash
git clone https://github.com/NextClose/nextclose-content-engine && cd nextclose-content-engine
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
```

Ensuite, pour chaque note terrain :

```bash
claude "Voici ma note terrain : <colle ta note ou le chemin d'une transcription Fathom>"
```

Claude suit `CLAUDE.md` : il écrit le package, lance le contrôle automatique, se note sur 20, réécrit si besoin, génère les visuels dans `storage/output_assets/`, puis te montre tout. **Rien n'est publié sans ton accord.**

Commandes utiles :

```bash
python -m src.main check  storage/packages/<fichier>.json   # contrôle (mots interdits, longueurs, schéma)
python -m src.main render storage/packages/<fichier>.json   # PNG + PDF
```

`storage/packages/exemple.json` est l'exemple du blueprint. Ses chiffres sont fictifs : il sert de modèle de format, jamais de contenu à publier.

## Phase 3 : serveur + API (plus tard)

`docker compose up -d` sur un petit VPS, avec `ANTHROPIC_API_KEY` dans `.env`. `python -m src.main generate note.txt` produit le package sans Claude Code. Le bot Telegram et la publication programmée se branchent sur `src/main.py` (API HTTP). Le registre Supabase est décrit dans `supabase/schema.sql`.

Publication : `python -m src.main publish <fichier> --linkedin --confirm`. Elle est refusée sans `--confirm` et sans verdict APPROVED. Les appels LinkedIn et Instagram suivent les API officielles mais n'ont pas encore été testés en réel.

## Tests

```bash
python tests/test_quality.py
```
