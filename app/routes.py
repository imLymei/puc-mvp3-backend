"""API routes — flask-restx blueprint with interactive Swagger UI at /docs."""
from __future__ import annotations

import json
from typing import Any

from flask_restx import Api, Resource, fields

from . import database, ml_service

api = Api(
    title="MVP 3 — API de classificação de inadimplência",
    version="1.0.0",
    description=(
        "Serves the classification model exported by the training notebook "
        "(Default of Credit Card Clients, UCI 350). Each prediction is "
        "persisted in SQLite."
    ),
    doc="/docs",
)

# Features declared as Integer in the API contract (tests build valid payloads).
INTEGER_FEATURES = frozenset({
    "SEX", "EDUCATION", "MARRIAGE", "AGE",
    "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
})

FEATURE_MODEL = api.model(
    "Features",
    {
        "LIMIT_BAL": fields.Float(required=True, description="limite de crédito (NT$)"),
        "SEX": fields.Integer(required=True, description="sexo (1=feminino, 2=masculino)"),
        "EDUCATION": fields.Integer(required=True, description="escolaridade (0-6)"),
        "MARRIAGE": fields.Integer(required=True, description="estado civil (0-3)"),
        "AGE": fields.Integer(required=True, description="idade em anos"),
        "PAY_0": fields.Integer(required=True, description="status de pagamento, setembro"),
        "PAY_2": fields.Integer(required=True, description="status de pagamento, agosto"),
        "PAY_3": fields.Integer(required=True, description="status de pagamento, julho"),
        "PAY_4": fields.Integer(required=True, description="status de pagamento, junho"),
        "PAY_5": fields.Integer(required=True, description="status de pagamento, maio"),
        "PAY_6": fields.Integer(required=True, description="status de pagamento, abril"),
        "BILL_AMT1": fields.Float(required=True, description="valor da fatura, setembro"),
        "BILL_AMT2": fields.Float(required=True, description="valor da fatura, agosto"),
        "BILL_AMT3": fields.Float(required=True, description="valor da fatura, julho"),
        "BILL_AMT4": fields.Float(required=True, description="valor da fatura, junho"),
        "BILL_AMT5": fields.Float(required=True, description="valor da fatura, maio"),
        "BILL_AMT6": fields.Float(required=True, description="valor da fatura, abril"),
        "PAY_AMT1": fields.Float(required=True, description="valor pago, setembro"),
        "PAY_AMT2": fields.Float(required=True, description="valor pago, agosto"),
        "PAY_AMT3": fields.Float(required=True, description="valor pago, julho"),
        "PAY_AMT4": fields.Float(required=True, description="valor pago, junho"),
        "PAY_AMT5": fields.Float(required=True, description="valor pago, maio"),
        "PAY_AMT6": fields.Float(required=True, description="valor pago, abril"),
    },
)

PREDICTION_MODEL = api.model(
    "Prediction",
    {
        "id": fields.Integer(readonly=True, description="identificador do registro"),
        "created_at": fields.String(readonly=True, description="timestamp UTC (ISO 8601)"),
        "predicted_class": fields.String(description='"0" adimplente / "1" inadimplente'),
        "probability": fields.Float(description="probabilidade da classe prevista"),
        "model_version": fields.String(description="versão do artefato do modelo"),
        "input": fields.Raw(description="features enviadas na requisição"),
    },
)


def _with_input(row: dict[str, Any]) -> dict[str, Any]:
    """Expose the persisted input JSON as a nested object named `input`."""
    row = dict(row)
    row["input"] = json.loads(row.pop("input_json"))
    return row


@api.route("/api/predictions")
class PredictionCollection(Resource):
    @api.expect(FEATURE_MODEL, validate=True)
    @api.response(201, "Prediction created", PREDICTION_MODEL)
    @api.response(400, "Invalid features (contract mismatch or non-numeric value)")
    def post(self):
        """Predict next-month default and persist the record."""
        payload: dict[str, Any] = api.payload
        try:
            result = ml_service.predict(payload)
        except ValueError as exc:
            return {"message": str(exc)}, 400
        record = database.insert_prediction(
            payload,
            result["predicted_class"],
            result["probability"],
            result["model_version"],
        )
        record["input"] = payload
        return record, 201

    @api.response(200, "Prediction history (newest first)")
    def get(self):
        """List persisted predictions."""
        return [_with_input(row) for row in database.list_predictions()]


@api.route("/api/predictions/<int:prediction_id>")
class PredictionItem(Resource):
    @api.response(200, "Prediction detail", PREDICTION_MODEL)
    @api.response(404, "Prediction not found")
    def get(self, prediction_id: int):
        """Fetch a single prediction by id."""
        record = database.get_prediction(prediction_id)
        if record is None:
            return {"message": f"prediction {prediction_id} not found"}, 404
        return _with_input(record)

    @api.response(200, "Prediction deleted")
    @api.response(404, "Prediction not found")
    def delete(self, prediction_id: int):
        """Delete a prediction by id."""
        if not database.delete_prediction(prediction_id):
            return {"message": f"prediction {prediction_id} not found"}, 404
        return {"deleted": prediction_id}, 200


@api.route("/api/model/info")
class ModelInfo(Resource):
    @api.response(200, "Model metadata")
    def get(self):
        """Model name, version, sklearn version, thresholds and test metrics."""
        return ml_service.model_info()