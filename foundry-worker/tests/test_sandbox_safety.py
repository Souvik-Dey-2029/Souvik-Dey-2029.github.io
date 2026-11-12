import os
import pytest
from fastapi.testclient import TestClient
from app.core.sandbox import ephemeral_workspace, get_active_workspaces_count
from app.core.config import settings

def test_path_traversal_contract_name_rejected(client: TestClient, auth_headers):
    for bad_name in ["../../etc/passwd", "Vault;cat", "Vault/Foo", "Bad Name", "name$with$special"]:
        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": bad_name,
                "contract_source": "contract C {}",
            }
        )
        assert resp.status_code == 422, f"Failed to reject invalid contract name: {bad_name}"

def test_empty_contract_source_rejected(client: TestClient, auth_headers):
    resp = client.post(
        "/api/v1/execute-replay",
        headers=auth_headers,
        json={
            "contract_name": "Vault",
            "contract_source": "   \n\t ",
        }
    )
    assert resp.status_code == 422

def test_oversized_contract_source_rejected(client: TestClient, auth_headers):
    huge_source = "contract Big { " + ("uint256 x = 1; " * 35000) + "}"
    resp = client.post(
        "/api/v1/execute-replay",
        headers=auth_headers,
        json={
            "contract_name": "Big",
            "contract_source": huge_source,
        }
    )
    assert resp.status_code == 422

def test_ephemeral_workspace_lifecycle():
    assert get_active_workspaces_count() == 0
    workspace_path = None
    with ephemeral_workspace(prefix="test_ws_") as tmpdir:
        workspace_path = tmpdir
        assert os.path.exists(tmpdir)
        assert os.path.isdir(tmpdir)
        assert os.path.exists(os.path.join(tmpdir, "src"))
        assert os.path.exists(os.path.join(tmpdir, "test"))
        assert get_active_workspaces_count() == 1

    assert get_active_workspaces_count() == 0
    assert not os.path.exists(workspace_path)

def test_workspace_concurrency_limit(monkeypatch):
    monkeypatch.setattr(settings, "MAX_CONCURRENT_WORKSPACES", 2)
    with ephemeral_workspace():
        with ephemeral_workspace():
            with pytest.raises(RuntimeError) as exc_info:
                with ephemeral_workspace():
                    pass
            assert "Concurrency limit reached" in str(exc_info.value)
    assert get_active_workspaces_count() == 0
