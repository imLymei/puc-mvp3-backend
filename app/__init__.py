"""Application factory: config, CORS, Swagger, database and model wiring."""
from __future__ import annotations

import logging

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from . import database, ml_service
from .config import Config
from .routes import api

logger = logging.getLogger(__name__)


def create_app(config: type[Config] = Config) -> Flask:
    """Build the Flask app; load model and schema eagerly (fail fast)."""
    app = Flask(__name__)
    app.config.from_object(config)

    CORS(app, origins=app.config["CORS_ORIGINS"])
    api.init_app(app)

    database.init_db(app.config["DATABASE_PATH"])
    ml_service.load_model(app.config["MODEL_PATH"])

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        """Never leak internals: log the traceback, return a generic 500."""
        if isinstance(error, HTTPException):
            return error
        logger.exception("unhandled error on request")
        return jsonify(message="internal server error"), 500

    return app