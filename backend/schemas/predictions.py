from typing import Literal, TypedDict


class ModelMetadata(TypedDict, total=False):
    version: str
    model_name: str
    inference_time_ms: float


class TwoTierRouting(TypedDict):
    attempted_tiers: list[str]
    final_tier: str


class PredictionResult(TypedDict, total=False):
    sentiment: str
    confidence: float
    model_info: ModelMetadata
    error: str
    auto_routing: dict
    emotion: str
    emotion_labels: list[str]
    routing: TwoTierRouting
    status: Literal["ok", "degraded"]
