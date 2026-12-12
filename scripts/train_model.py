"""CLI script to train and evaluate FloodGuard AI ML models."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database.session import Base, SessionLocal, engine
from app.ml.pipeline import train_and_evaluate_models


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        results = train_and_evaluate_models(db)
        for r in results:
            print(
                f"{r['model_name']:20s} | Recall={r['recall']:.4f} | Precision={r['precision']:.4f} "
                f"| F1={r['f1_score']:.4f} | ROC-AUC={r['roc_auc']:.4f} | PR-AUC={r['pr_auc']:.4f} "
                f"| Brier={r['brier_score']:.4f} | Active={r['is_active']}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
