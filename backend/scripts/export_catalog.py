"""Writes the 54-tool catalog (with input schemas) to src/data/catalog.json for the web app's static pages.

Run after changing app/catalog.py or any engine spec:  python backend/scripts/export_catalog.py
"""
import json
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

from app.catalog import CATEGORIES  # noqa: E402
from app.engine.registry import all_records  # noqa: E402

out = API_DIR.parent / "src" / "data" / "catalog.json"
out.parent.mkdir(parents=True, exist_ok=True)
records = all_records()
for r in records:
    r.pop("keywords", None)
    r.pop("executor", None)
out.write_text(json.dumps({"categories": CATEGORIES, "tools": records}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {len(records)} tools to {out.relative_to(API_DIR.parent)}")
