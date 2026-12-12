"""CLI script to inspect saved ML model evaluation metrics."""
import json
from pathlib import Path

summary_path = Path(__file__).resolve().parents[1] / "models" / "trained" / "evaluation_summary.json"
if not summary_path.exists():
    print("No evaluation_summary.json found. Run scripts/train_model.py first.")
else:
    with open(summary_path, "r", encoding="utf-8") as f:
        print(json.dumps(json.load(f), indent=2))
