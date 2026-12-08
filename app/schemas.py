from typing import Dict
from pydantic import BaseModel, ConfigDict, Field


class PredictionInput(BaseModel):
    mean_radius: float = Field(..., gt=0, description="Mean of distances from center to points")
    mean_texture: float = Field(..., gt=0, description="Standard deviation of gray-scale values")
    mean_perimeter: float = Field(..., gt=0, description="Mean size of the core tumor perimeter")
    mean_area: float = Field(..., gt=0, description="Mean area of the tumor nucleus")
    mean_smoothness: float = Field(..., ge=0, description="Local variation in radius lengths")
    mean_compactness: float = Field(..., ge=0, description="Perimeter^2 / area - 1.0")
    mean_concavity: float = Field(..., ge=0, description="Severity of concave portions")
    mean_concave_points: float = Field(..., ge=0, description="Number of concave portions")
    mean_symmetry: float = Field(..., ge=0, description="Mean cellular symmetry")
    mean_fractal_dimension: float = Field(..., ge=0, description="Coastline approximation - 1")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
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
        }
    )


class PredictionOutput(BaseModel):
    prediction: str
    predicted_class: int
    confidence: float
    probabilities: Dict[str, float]
    model_version: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str
