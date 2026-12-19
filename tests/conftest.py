"""Fixtures: app in test mode with an isolated SQLite database."""
from __future__ import annotations

import pytest

from app import create_app
from app.config import Config


@pytest.fixture()
def app(tmp_path):
    class TestConfig(Config):
        DATABASE_PATH = str(tmp_path / "test-predictions.db")

    application = create_app(TestConfig)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()