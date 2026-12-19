"""Automated model test — performance gate (item 5 of the assignment).

The gate blocks deploying an under-performing model: swap
`model/modelo_mvp3.joblib` and run `pytest`; a model that misses the
requirements below turns the suite red and must not be served.

Thresholds (approved from the notebook's analysis): derived from the winning
model's holdout metrics (DecisionTree: accuracy 0.8172, f1_macro 0.6759,
f1_default 0.4620) with a 0.02 safety margin rounded down, so natural
variation across retrains/sklearn versions passes while a clearly worse
model fails. `f1_default` (F1 of the defaulter class) is the imbalance-robust
metric: 77.9% of clients repay, so plain accuracy would hide a model that
never flags defaults.

Deterministic: fixed seed (42) reproduces the notebook's stratified holdout;
the dataset CSV is committed; no network access.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

from app import ml_service
from app.config import Config
from app.routes import INTEGER_FEATURES

DATA_CSV = Path(__file__).resolve().parents[1] / "data" / "UCI_Credit_Card.csv"
TARGET = "default.payment.next.month"
RANDOM_STATE = 42


def _holdout() -> tuple[pd.DataFrame, pd.Series]:
    """Reproduce the notebook's 80/20 stratified holdout (seed 42)."""
    df = pd.read_csv(DATA_CSV)
    X = df.drop(columns=["ID", TARGET])
    y = df[TARGET]
    _, X_test, _, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE
    )
    return X_test, y_test


def test_model_loads() -> None:
    """The artifact loads and predicts a known sample with a valid contract."""
    ml_service.load_model(Config.MODEL_PATH)
    X_test, _ = _holdout()
    payload = {name: float(value) for name, value in X_test.iloc[0].items()}
    result = ml_service.predict(payload)
    assert result["predicted_class"] in {"0", "1"}
    assert 0.0 <= result["probability"] <= 1.0
    assert set(result["probabilities"]) == {"0", "1"}


def test_performance_thresholds() -> None:
    """Holdout metrics of the committed artifact meet every gate threshold."""
    ml_service.load_model(Config.MODEL_PATH)
    X_test, y_test = _holdout()
    probabilities = ml_service.predict_proba(X_test)
    classes = ml_service.model_classes()
    y_pred = [classes[index] for index in probabilities.argmax(axis=1)]
    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "f1_macro": f1_score(y_test, y_pred, average="macro"),
        "f1_default": f1_score(y_test, y_pred, pos_label=1),
    }
    for name, threshold in ml_service.THRESHOLDS.items():
        assert metrics[name] >= threshold, (
            f"{name}={metrics[name]:.4f} is below the gate threshold {threshold}"
        )


def test_feature_contract(client) -> None:
    """Wrong feature count/names/types are rejected cleanly with HTTP 400."""
    valid = {
        name: (2 if name in INTEGER_FEATURES else 1.0)
        for name in ml_service.expected_features()
    }
    wrong_count = {name: 1.0 for name in list(valid)[:-1]}
    wrong_names = {**valid, "ID": 1.0}
    non_numeric = {**valid, "AGE": "trinta"}
    for payload in (wrong_count, wrong_names, non_numeric):
        response = client.post("/api/predictions", json=payload)
        assert response.status_code == 400, f"expected 400 for {sorted(payload)[:3]}..."