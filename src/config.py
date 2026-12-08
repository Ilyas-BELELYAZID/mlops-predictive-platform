import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = Path(
    os.getenv("MODEL_PATH", str(BASE_DIR / "models" / "model.joblib"))
)
METRICS_PATH = Path(
    os.getenv("METRICS_PATH", str(BASE_DIR / "models" / "metrics.json"))
)
MODEL_VERSION = os.getenv("MODEL_VERSION", "1.0.0")

RAW_FEATURE_COLUMNS = [
    "mean radius",
    "mean texture",
    "mean perimeter",
    "mean area",
    "mean smoothness",
    "mean compactness",
    "mean concavity",
    "mean concave points",
    "mean symmetry",
    "mean fractal dimension",
]

FEATURE_COLUMNS = [col.replace(" ", "_") for col in RAW_FEATURE_COLUMNS]

CLASS_NAMES = {
    0: "malignant",
    1: "benign",
}

# CI/CD Quality Gate threshold
MIN_ACCURACY = float(os.getenv("MIN_ACCURACY", "0.85"))
