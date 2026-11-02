import os
import pytest
from app.core.config import settings

@pytest.fixture(autouse=True)
def configure_test_environment(monkeypatch):
    """
    Ensures tests run in development mode with dev auth bypass enabled.
    """
    monkeypatch.setattr(settings, "DEV_AUTH_BYPASS", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

