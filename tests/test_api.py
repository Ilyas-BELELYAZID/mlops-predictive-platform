import pytest
from fastapi.testclient import TestClient

from app.main import app
from src.config import METRICS_PATH, MODEL_PATH
from src.train import train_and_evaluate

VALID_PAYLOAD = {
    "mean_radius": 16.13,
    "mean_texture": 20.68,
    "mean_perimeter": 108.10,
    "mean_area": 798.8,
    "mean_smoothness": 0.1170,
    "mean_compactness": 0.2022,
    "mean_concavity": 0.1722,
    "mean_concave_points": 0.1028,
    "mean_symmetry": 0.2164,
    "mean_fractal_dimension": 0.07356,
}


@pytest.fixture(scope="module")
def client():
    if not MODEL_PATH.exists() or not METRICS_PATH.exists():
        train_and_evaluate()

    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["docs_url"] == "/docs"


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["model_loaded"] is True


def test_model_info_endpoint(client):
    response = client.get("/model-info")
    assert response.status_code == 200
    body = response.json()
    assert "accuracy" in body
    assert "features" in body


def test_predict_valid_input(client):
    response = client.post("/predict", json=VALID_PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] in {"malignant", "benign"}
    assert body["predicted_class"] in {0, 1}
    assert 0.0 <= body["confidence"] <= 1.0
    assert pytest.approx(sum(body["probabilities"].values()), abs=1e-3) == 1.0


def test_predict_rejects_negative_radius(client):
    bad_payload = VALID_PAYLOAD.copy()
    bad_payload["mean_radius"] = -5.0
    response = client.post("/predict", json=bad_payload)
    assert response.status_code == 422


def test_predict_rejects_missing_field(client):
    incomplete_payload = VALID_PAYLOAD.copy()
    del incomplete_payload["mean_area"]
    response = client.post("/predict", json=incomplete_payload)
    assert response.status_code == 422
