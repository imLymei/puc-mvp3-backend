"""Model loading and prediction service.

The joblib artifact is loaded once (at startup, via the app factory); later
requests reuse the in-memory pipeline. All prediction flows through
`validate_features` + `predict`, keeping route handlers thin.
"""
from __future__ import annotations

import threading
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn

MODEL_NAME = "modelo_mvp3"
MODEL_VERSION = "1.0.0"

# Performance-gate thresholds (item 5): derived conservatively from the
# winning model's holdout metrics in the notebook (DecisionTree: accuracy
# 0.8172, f1_macro 0.6759, f1_default 0.4620), margin 0.02, rounded down.
# Rationale: backend/README.md and tests/test_model_performance.py.
THRESHOLDS = {"accuracy": 0.80, "f1_macro": 0.66, "f1_default": 0.44}

# Holdout metrics of the committed artifact (notebook, section 7).
TEST_METRICS = {"accuracy": 0.8172, "f1_macro": 0.6759, "f1_default": 0.4620}

_lock = threading.Lock()
_pipeline: Any = None
_expected_features: list[str] | None = None


def load_model(model_path: str) -> None:
    """Load the joblib artifact once; fail with a clear error if missing/corrupt."""
    global _pipeline, _expected_features
    if _pipeline is not None:
        return
    with _lock:
        if _pipeline is not None:
            return
        try:
            pipeline = joblib.load(model_path)
        except FileNotFoundError as exc:
            raise RuntimeError(
                f"model artifact not found at {model_path!r}: run the notebook "
                "and copy modelo_mvp3.joblib into backend/model/"
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                f"failed to load model artifact at {model_path!r}: {exc}"
            ) from exc
        _pipeline = pipeline
        _expected_features = _recover_feature_names(pipeline)


def _recover_feature_names(pipeline: Any) -> list[str] | None:
    """Recover the feature names the pipeline was trained with."""
    names = getattr(pipeline, "feature_names_in_", None)
    if names is None:
        preprocessor = pipeline.named_steps.get("preprocess")
        names = getattr(preprocessor, "feature_names_in_", None)
        if names is None and preprocessor is not None:
            transformers = getattr(preprocessor, "transformers_", None)
            if transformers:
                names = transformers[0][2]
    return [str(name) for name in names] if names is not None else None


def expected_features() -> list[str] | None:
    """Feature names the loaded model expects (None if unrecoverable)."""
    return list(_expected_features) if _expected_features else None


def validate_features(payload: Any) -> list[float]:
    """Validate a request payload against the model's feature contract.

    Returns the feature vector in training order. Raises `ValueError` with a
    useful message on missing/extra/non-numeric features — routes translate
    it into HTTP 400, never a 500 stack trace.
    """
    if not isinstance(payload, dict):
        raise ValueError(
            "request body must be a JSON object with the model features"
        )
    if _expected_features is None:
        raise RuntimeError("model feature contract unavailable (unexpected artifact)")
    expected = set(_expected_features)
    missing = [name for name in _expected_features if name not in payload]
    extra = sorted(key for key in payload if key not in expected)
    if missing or extra:
        details = []
        if missing:
            details.append(f"missing: {missing}")
        if extra:
            details.append(f"unexpected: {extra}")
        raise ValueError("feature contract mismatch (" + "; ".join(details) + ")")
    vector: list[float] = []
    for name in _expected_features:
        value = payload[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"feature {name!r} must be a number, got {type(value).__name__}"
            )
        number = float(value)
        if not np.isfinite(number):
            raise ValueError(f"feature {name!r} must be a finite number")
        vector.append(number)
    return vector


def predict(payload: dict[str, Any]) -> dict[str, Any]:
    """Predict one record: class + probabilities (for API/frontend display)."""
    if _pipeline is None:
        raise RuntimeError("model is not loaded")
    vector = validate_features(payload)
    frame = pd.DataFrame([vector], columns=_expected_features)
    probabilities = _pipeline.predict_proba(frame)[0]
    classes = list(_pipeline.classes_)
    best = int(np.argmax(probabilities))
    return {
        "predicted_class": str(classes[best]),
        "probability": round(float(probabilities[best]), 4),
        "probabilities": {
            str(cls): round(float(prob), 4)
            for cls, prob in zip(classes, probabilities)
        },
        "model_version": MODEL_VERSION,
        "sklearn_version": sklearn.__version__,
    }


def predict_proba(frame: pd.DataFrame) -> np.ndarray:
    """Predict_proba for a whole frame (used by the performance-gate tests)."""
    if _pipeline is None:
        raise RuntimeError("model is not loaded")
    return _pipeline.predict_proba(frame)


def model_classes() -> list[Any]:
    """Class labels the loaded model can emit."""
    if _pipeline is None:
        raise RuntimeError("model is not loaded")
    return list(_pipeline.classes_)


def model_info() -> dict[str, Any]:
    """Model metadata served at /api/model/info."""
    return {
        "name": MODEL_NAME,
        "version": MODEL_VERSION,
        "algorithm": "DecisionTreeClassifier in a Pipeline with StandardScaler",
        "sklearn_version": sklearn.__version__,
        "trained_on": (
            "Default of Credit Card Clients (UCI 350), "
            "holdout 80/20 stratified, seed 42"
        ),
        "n_features": len(_expected_features or []),
        "thresholds": dict(THRESHOLDS),
        "test_metrics": dict(TEST_METRICS),
    }