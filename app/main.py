import json
import logging
from contextlib import asynccontextmanager

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, status

from app.schemas import HealthResponse, PredictionInput, PredictionOutput
from src.config import (
    CLASS_NAMES,
    FEATURE_COLUMNS,
    METRICS_PATH,
    MODEL_PATH,
    MODEL_VERSION,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mlops-api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model and metrics once on startup; release resources on shutdown."""
    app.state.model = None
    app.state.metrics = {}

    if MODEL_PATH.exists():
        app.state.model = joblib.load(MODEL_PATH)
        logger.info("Loaded model artifact from %s", MODEL_PATH)
    else:
        logger.warning("Model artifact not found at %s", MODEL_PATH)

    if METRICS_PATH.exists():
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            app.state.metrics = json.load(f)
        logger.info("Loaded model metrics from %s", METRICS_PATH)

    yield

    app.state.model = None
    app.state.metrics = {}
    logger.info("Application shutdown complete.")


app = FastAPI(
    title="End-to-End MLOps Predictive API",
    description=(
        "Microservice serving a continuously deployed predictive model "
        "orchestrated via Jenkins, Docker, and Kubernetes."
    ),
    version=MODEL_VERSION,
    lifespan=lifespan,
)


@app.get("/", tags=["General"])
def root() -> dict:
    return {
        "service": "MLOps Predictive Model API",
        "version": MODEL_VERSION,
        "docs_url": "/docs",
    }


@app.get("/health", response_model=HealthResponse, tags=["Operations"])
def health_check() -> HealthResponse:
    """Kubernetes liveness and readiness probe endpoint."""
    model_loaded = app.state.model is not None
    if not model_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model artifact is not loaded.",
        )

    return HealthResponse(
        status="healthy",
        model_loaded=True,
        model_version=app.state.metrics.get("model_version", MODEL_VERSION),
    )


@app.get("/model-info", tags=["Operations"])
def model_info() -> dict:
    """Expose training metrics and metadata for observability."""
    if not app.state.metrics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model metrics not available.",
        )
    return app.state.metrics


@app.post("/predict", response_model=PredictionOutput, tags=["Inference"])
def predict(payload: PredictionInput) -> PredictionOutput:
    """Run real-time model inference on validated JSON input."""
    model = app.state.model
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready for inference.",
        )

    input_dict = payload.model_dump()
    input_df = pd.DataFrame([input_dict], columns=FEATURE_COLUMNS)

    pred_class = int(model.predict(input_df)[0])
    proba = model.predict_proba(input_df)[0]

    probabilities = {
        CLASS_NAMES[int(cls)]: round(float(prob), 4)
        for cls, prob in zip(model.classes_, proba)
    }

    return PredictionOutput(
        prediction=CLASS_NAMES[pred_class],
        predicted_class=pred_class,
        confidence=round(float(max(proba)), 4),
        probabilities=probabilities,
        model_version=app.state.metrics.get("model_version", MODEL_VERSION),
    )
