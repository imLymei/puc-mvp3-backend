"""Smoke tests for every API route (status codes incl. 400/404 and Swagger)."""
from __future__ import annotations

from typing import Any

from app import ml_service
from app.routes import INTEGER_FEATURES


def _valid_payload() -> dict[str, Any]:
    """Contract-valid payload: ints where the API declares Integer fields."""
    return {
        name: (2 if name in INTEGER_FEATURES else 1.0)
        for name in ml_service.expected_features()
    }


def test_post_prediction_persists_and_reads_back(client) -> None:
    created = client.post("/api/predictions", json=_valid_payload())
    assert created.status_code == 201
    body = created.get_json()
    assert body["predicted_class"] in {"0", "1"}
    assert 0.0 <= body["probability"] <= 1.0
    record_id = body["id"]

    listed = client.get("/api/predictions").get_json()
    assert any(row["id"] == record_id for row in listed)

    fetched = client.get(f"/api/predictions/{record_id}")
    assert fetched.status_code == 200
    assert fetched.get_json()["id"] == record_id

    deleted = client.delete(f"/api/predictions/{record_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/predictions/{record_id}").status_code == 404


def test_list_starts_empty(client) -> None:
    assert client.get("/api/predictions").get_json() == []


def test_missing_prediction_returns_404(client) -> None:
    assert client.get("/api/predictions/999999").status_code == 404
    assert client.delete("/api/predictions/999999").status_code == 404


def test_invalid_body_returns_400(client) -> None:
    response = client.post("/api/predictions", json={"LIMIT_BAL": 50000})
    assert response.status_code == 400


def test_model_info_exposes_metadata(client) -> None:
    info = client.get("/api/model/info").get_json()
    assert info["name"] == "modelo_mvp3"
    assert info["thresholds"] == ml_service.THRESHOLDS


def test_swagger_ui_served(client) -> None:
    response = client.get("/docs")
    assert response.status_code == 200
    assert b"swagger" in response.data.lower()