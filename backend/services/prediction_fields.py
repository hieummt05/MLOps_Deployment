"""Interpret model results; channel-specific defaults are explicit at call sites."""

from schemas.predictions import PredictionResult


EMOTIONS = ("joy", "sadness", "fear", "anger", "disgust", "surprise", "contempt", "no_emotion")


def emotion_of(result):
    """Never guess the dominant label of an old multi-label prediction."""
    labels = result.get("emotion_labels")
    emotion = result.get("emotion")
    if "emotion_labels" in result:
        if not isinstance(labels, list) or len(labels) != 1:
            return None
        if "emotion" in result and emotion != labels[0]:
            return None
        emotion = labels[0]
    return emotion if emotion in EMOTIONS else None


def legacy_polarity(emotion):
    # Only for existing ticket rules and historical KPI queries.
    if emotion in ("surprise", "no_emotion"):
        return "neutral"
    return "positive" if emotion == "joy" else "negative"


def prediction_fields(
    result: PredictionResult, *, missing_confidence=1.0, missing_version="Production"
):
    emotion = emotion_of(result)
    return (
        legacy_polarity(emotion) if emotion else result.get("sentiment", "neutral"),
        result.get("confidence", missing_confidence),
        result.get("model_info", {}).get("version", missing_version),
    )
