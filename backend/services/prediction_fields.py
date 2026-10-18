"""Interpret model results; channel-specific defaults are explicit at call sites."""

from schemas.predictions import PredictionResult


def prediction_fields(
    result: PredictionResult, *, missing_confidence=1.0, missing_version="Production"
):
    return (
        result.get("sentiment", "neutral"),
        result.get("confidence", missing_confidence),
        result.get("model_info", {}).get("version", missing_version),
    )
