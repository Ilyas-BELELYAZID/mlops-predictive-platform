import pytest

from src.config import FEATURE_COLUMNS, MIN_ACCURACY
from src.train import load_dataset, train_and_evaluate


def test_load_dataset_schema():
    X, y = load_dataset()
    assert not X.empty
    assert len(X) == len(y)
    assert list(X.columns) == FEATURE_COLUMNS


def test_train_and_evaluate_creates_artifacts(tmp_path):
    model_file = tmp_path / "model.joblib"
    metrics_file = tmp_path / "metrics.json"

    metrics = train_and_evaluate(
        model_path=model_file,
        metrics_path=metrics_file,
        min_accuracy=MIN_ACCURACY,
        model_version="test-1.0.0",
    )

    assert model_file.exists()
    assert metrics_file.exists()
    assert metrics["accuracy"] >= MIN_ACCURACY
    assert 0.0 <= metrics["roc_auc"] <= 1.0
    assert metrics["model_version"] == "test-1.0.0"


def test_quality_gate_blocks_underperforming_model(tmp_path):
    with pytest.raises(ValueError, match="Quality gate failed"):
        train_and_evaluate(
            model_path=tmp_path / "model.joblib",
            metrics_path=tmp_path / "metrics.json",
            min_accuracy=0.9999,
        )
