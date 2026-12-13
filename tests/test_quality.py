"""python tests/test_quality.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.quality import check  # noqa: E402
from src.schema import Package  # noqa: E402

base = json.loads((Path(__file__).resolve().parent.parent / "storage/packages/exemple.json").read_text(encoding="utf-8"))
assert check(Package.model_validate(base)) == []
bad = json.loads(json.dumps(base))
bad["content_package"]["assets"]["linkedin_post"]["hook"] = "Découvrez comment booster vos ventes ! 🚀"
errs = check(Package.model_validate(bad))
assert any("exclamation" in e for e in errs) and any("emoji" in e for e in errs) and any("booster" in e for e in errs)
print("OK")
