"""Probability calibration helpers for the classic sentiment models.

The serving API only relies on the sklearn ``predict``/``predict_proba``
contract.  Wrapping the fitted text pipeline here keeps calibrated confidence
portable through MLflow without requiring special inference-side code.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Tuple

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import LogisticRegression


EPSILON = 1e-12


def _as_probabilities(probabilities: Any) -> np.ndarray:
    values = np.asarray(probabilities, dtype=float)
    if values.ndim != 2:
        raise ValueError("probabilities must be a two-dimensional array")
    values = np.clip(values, EPSILON, 1.0)
    return values / values.sum(axis=1, keepdims=True)


def _target_indices(y_true: Iterable[Any], classes: Iterable[Any]) -> np.ndarray:
    class_to_index = {label: index for index, label in enumerate(classes)}
    try:
        return np.asarray([class_to_index[label] for label in y_true], dtype=int)
    except KeyError as exc:
        raise ValueError(f"target contains an unknown class: {exc.args[0]!r}") from exc


def temperature_scale(probabilities: Any, temperature: float) -> np.ndarray:
    """Apply multiclass temperature scaling without changing the argmax."""
    if temperature <= 0:
        raise ValueError("temperature must be positive")
    values = _as_probabilities(probabilities)
    logits = np.log(values) / float(temperature)
    logits -= logits.max(axis=1, keepdims=True)
    exp_logits = np.exp(logits)
    return exp_logits / exp_logits.sum(axis=1, keepdims=True)


def multiclass_nll(
    y_true: Iterable[Any], probabilities: Any, classes: Iterable[Any]
) -> float:
    values = _as_probabilities(probabilities)
    target = _target_indices(y_true, classes)
    return float(-np.log(values[np.arange(len(target)), target]).mean())


def fit_temperature(
    probabilities: Any, y_true: Iterable[Any], classes: Iterable[Any]
) -> float:
    """Find a scalar temperature that minimizes calibration-set NLL.

    A deterministic log-spaced search avoids introducing another runtime
    dependency; T=1 is always included, so this procedure cannot select a
    temperature with worse calibration-set NLL than the unscaled model.
    """
    values = _as_probabilities(probabilities)
    candidates = np.unique(
        np.concatenate(([1.0], np.exp(np.linspace(np.log(0.25), np.log(8.0), 321))))
    )
    losses = np.asarray(
        [multiclass_nll(y_true, temperature_scale(values, t), classes) for t in candidates]
    )
    best_index = int(np.argmin(losses))

    lower = candidates[max(0, best_index - 1)]
    upper = candidates[min(len(candidates) - 1, best_index + 1)]
    if upper > lower:
        refined = np.linspace(lower, upper, 161)
        refined_losses = np.asarray(
            [multiclass_nll(y_true, temperature_scale(values, t), classes) for t in refined]
        )
        return float(refined[int(np.argmin(refined_losses))])
    return float(candidates[best_index])


def fit_log_probability_calibrator(
    probabilities: Any,
    y_true: Iterable[Any],
    *,
    regularization: float = 1.0,
) -> LogisticRegression:
    """Fit multiclass log-probability (Dirichlet-style) calibration."""
    values = _as_probabilities(probabilities)
    calibrator = LogisticRegression(
        C=float(regularization),
        solver="lbfgs",
        max_iter=2000,
        random_state=42,
    )
    calibrator.fit(np.log(values), np.asarray(y_true))
    return calibrator


class ProbabilityCalibratedClassifier(ClassifierMixin, BaseEstimator):
    """Wrap a fitted probabilistic classifier with post-hoc calibration."""

    def __init__(
        self,
        estimator: Any,
        method: str = "identity",
        temperature: float = 1.0,
        calibrator: Any = None,
    ) -> None:
        self.estimator = estimator
        self.method = method
        self.temperature = temperature
        self.calibrator = calibrator

    @property
    def classes_(self) -> np.ndarray:
        return np.asarray(self.estimator.classes_)

    def __sklearn_is_fitted__(self) -> bool:
        return hasattr(self.estimator, "classes_")

    def predict_proba(self, X: Any) -> np.ndarray:
        raw = _as_probabilities(self.estimator.predict_proba(X))
        if self.method == "identity":
            return raw
        if self.method == "temperature":
            return temperature_scale(raw, self.temperature)
        if self.method == "dirichlet":
            if self.calibrator is None:
                raise ValueError("dirichlet calibration requires a fitted calibrator")
            calibrated = self.calibrator.predict_proba(np.log(raw))
            # Keep the columns in the wrapped estimator's class order.
            ordered = np.zeros((len(raw), len(self.classes_)), dtype=float)
            positions = {label: index for index, label in enumerate(self.classes_)}
            for source_index, label in enumerate(self.calibrator.classes_):
                ordered[:, positions[label]] = calibrated[:, source_index]
            return _as_probabilities(ordered)
        raise ValueError(f"unsupported calibration method: {self.method!r}")

    def predict(self, X: Any) -> np.ndarray:
        probabilities = self.predict_proba(X)
        return self.classes_[np.argmax(probabilities, axis=1)]


def expected_calibration_error(
    y_true: Iterable[Any],
    probabilities: Any,
    classes: Iterable[Any],
    *,
    n_bins: int = 15,
) -> float:
    values = _as_probabilities(probabilities)
    class_values = np.asarray(list(classes))
    target = np.asarray(list(y_true))
    confidence = values.max(axis=1)
    predictions = class_values[np.argmax(values, axis=1)]
    correct = predictions == target
    result = 0.0
    boundaries = np.linspace(0.0, 1.0, n_bins + 1)
    for index in range(n_bins):
        if index == 0:
            mask = (confidence >= boundaries[index]) & (confidence <= boundaries[index + 1])
        else:
            mask = (confidence > boundaries[index]) & (confidence <= boundaries[index + 1])
        if mask.any():
            result += float(mask.mean()) * abs(
                float(correct[mask].mean()) - float(confidence[mask].mean())
            )
    return float(result)


def multiclass_brier_score(
    y_true: Iterable[Any], probabilities: Any, classes: Iterable[Any]
) -> float:
    values = _as_probabilities(probabilities)
    target = _target_indices(y_true, classes)
    one_hot = np.zeros_like(values)
    one_hot[np.arange(len(target)), target] = 1.0
    return float(np.mean(np.sum((values - one_hot) ** 2, axis=1)))


def probability_report(
    y_true: Iterable[Any],
    probabilities: Any,
    classes: Iterable[Any],
    *,
    threshold: float = 0.80,
    n_bins: int = 15,
) -> Dict[str, float]:
    values = _as_probabilities(probabilities)
    class_values = np.asarray(list(classes))
    target = np.asarray(list(y_true))
    confidence = values.max(axis=1)
    predictions = class_values[np.argmax(values, axis=1)]
    correct = predictions == target
    accepted = confidence >= threshold
    accepted_accuracy = float(correct[accepted].mean()) if accepted.any() else float("nan")
    high_confidence_errors = int((accepted & ~correct).sum())
    return {
        "accuracy": float(correct.mean()),
        "mean_confidence": float(confidence.mean()),
        "nll": multiclass_nll(target, values, class_values),
        "ece": expected_calibration_error(
            target, values, class_values, n_bins=n_bins
        ),
        "brier": multiclass_brier_score(target, values, class_values),
        "high_confidence_errors": float(high_confidence_errors),
        "high_confidence_error_rate": float(high_confidence_errors / len(target)),
        "accepted_coverage": float(accepted.mean()),
        "accepted_accuracy": accepted_accuracy,
    }


def select_risk_threshold(
    y_true: Iterable[Any],
    probabilities: Any,
    classes: Iterable[Any],
    *,
    target_accuracy: float = 0.97,
    minimum_accepted: int = 30,
) -> Tuple[float, float, float]:
    """Select maximum coverage whose accepted accuracy reaches the target."""
    values = _as_probabilities(probabilities)
    class_values = np.asarray(list(classes))
    target = np.asarray(list(y_true))
    confidence = values.max(axis=1)
    correct = class_values[np.argmax(values, axis=1)] == target

    best: Tuple[float, float, float] | None = None
    thresholds = np.unique(
        np.concatenate((np.linspace(0.50, 0.999, 500), confidence))
    )
    for threshold in thresholds:
        accepted = confidence >= threshold
        count = int(accepted.sum())
        if count < minimum_accepted:
            continue
        accepted_accuracy = float(correct[accepted].mean())
        coverage = float(accepted.mean())
        if accepted_accuracy >= target_accuracy and (
            best is None or coverage > best[1]
        ):
            best = (float(threshold), coverage, accepted_accuracy)

    if best is None:
        return 1.0, 0.0, float("nan")
    return best

