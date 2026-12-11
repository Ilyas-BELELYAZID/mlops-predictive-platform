import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

import joblib
import pandas as pd
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import (
    FEATURE_COLUMNS,
    METRICS_PATH,
    MIN_ACCURACY,
    MODEL_PATH,
    MODEL_VERSION,
    RAW_FEATURE_COLUMNS,
)


def load_dataset() -> Tuple[pd.DataFrame, pd.Series]:
    """Load the breast cancer dataset and select standardized mean features."""
    data = load_breast_cancer(as_frame=True)
    X = data.data[RAW_FEATURE_COLUMNS].copy()
    X.columns = FEATURE_COLUMNS
    y = data.target
    return X, y


def build_pipeline(random_state: int = 42) -> Pipeline:
    """Create the preprocessing and classification pipeline."""
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=100,
                    max_depth=8,
                    random_state=random_state,
                ),
            ),
        ]
    )


def train_and_evaluate(
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
    min_accuracy: float = MIN_ACCURACY,
    model_version: str = MODEL_VERSION,
) -> dict:
    """Train model, enforce quality gate, and persist artifacts."""
    X, y = load_dataset()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = build_pipeline(random_state=42)
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]

    accuracy = float(accuracy_score(y_test, y_pred))
    f1 = float(f1_score(y_test, y_pred))
    roc_auc = float(roc_auc_score(y_test, y_proba))

    if accuracy < min_accuracy:
        raise ValueError(
            f"Quality gate failed: accuracy {accuracy:.4f} "
            f"is below threshold {min_accuracy:.4f}"
        )

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(pipeline, model_path)

    metrics = {
        "model_version": model_version,
        "accuracy": round(accuracy, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "min_accuracy_threshold": min_accuracy,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "features": FEATURE_COLUMNS,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train and validate the predictive model."
    )
    parser.add_argument(
        "--min-accuracy",
        type=float,
        default=MIN_ACCURACY,
        help="Minimum accuracy required to pass the CI quality gate.",
    )
    args = parser.parse_args()

    metrics = train_and_evaluate(min_accuracy=args.min_accuracy)
    print(f"Training succeeded. Metrics: {json.dumps(metrics, indent=2)}")


if __name__ == "__main__":
    main()
