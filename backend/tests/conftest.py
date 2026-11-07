import os
import sys
import pytest
from app.core.config import settings

@pytest.fixture(autouse=True)
def configure_test_environment(monkeypatch):
    """
    Ensures tests run in development mode with dev auth bypass enabled
    and virtual environment tools in PATH for Slither and solc.
    """
    monkeypatch.setattr(settings, "DEV_AUTH_BYPASS", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    venv_dir = os.path.join(backend_dir, "venv")
    scripts_dir = os.path.join(venv_dir, "Scripts")

    if os.path.exists(venv_dir):
        monkeypatch.setenv("VIRTUAL_ENV", venv_dir)
        curr_path = os.environ.get("PATH", "")
        if scripts_dir not in curr_path:
            monkeypatch.setenv("PATH", f"{scripts_dir}{os.pathsep}{curr_path}")
