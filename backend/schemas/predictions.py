from typing import TypedDict


class ModelMetadata(TypedDict, total=False):
    version: str
    model_name: str
    inference_time_ms: float


class PredictionResult(TypedDict, total=False):
    sentiment: str
    confidence: float
    model_info: ModelMetadata
    error: str
    auto_routing: dict
