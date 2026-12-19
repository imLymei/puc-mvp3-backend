"""Application configuration."""
from __future__ import annotations

import os
from pathlib import Path

# backend/ directory (this file lives in backend/app/).
BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base configuration, overridable through environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

    # SQLite database file (prediction history).
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", str(BASE_DIR / "predictions.db")
    )

    # joblib artifact exported by the training notebook.
    MODEL_PATH = os.environ.get(
        "MODEL_PATH", str(BASE_DIR / "model" / "modelo_mvp3.joblib")
    )

    # Origins allowed by CORS (comma-separated list).
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:3000"
        ).split(",")
        if origin.strip()
    ]