"""Fixtures de test.

Base SQLite temporaire par défaut, ou PostgreSQL si PAPERASSE_DATABASE_URL est défini (CI).
"""

import os

import pytest
from fastapi.testclient import TestClient

from paperasse import models  # noqa: F401
from paperasse.config import get_settings
from paperasse.db import Base, get_engine


@pytest.fixture(autouse=True)
def base_de_donnees(tmp_path, monkeypatch):
    if "PAPERASSE_DATABASE_URL" not in os.environ:
        monkeypatch.setenv("PAPERASSE_DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    get_settings.cache_clear()
    get_engine.cache_clear()
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_engine.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def client():
    from paperasse.api.main import app

    with TestClient(app) as c:
        yield c
