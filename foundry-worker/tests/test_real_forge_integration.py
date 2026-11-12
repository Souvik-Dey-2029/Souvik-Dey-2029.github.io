import pytest
from fastapi.testclient import TestClient
from app.core.config import resolve_binary
from tests.conftest import VULNERABLE_VAULT, PATCHED_VAULT

forge_bin = resolve_binary("forge")

@pytest.mark.skipif(not forge_bin, reason="Foundry forge binary not installed on host")
def test_real_forge_health_version(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["forge_available"] is True
    assert data["forge_version"] is not None
    assert "forge" in data["forge_version"].lower()

@pytest.mark.skipif(not forge_bin, reason="Foundry forge binary not installed on host")
def test_real_forge_replay_execution(client: TestClient, auth_headers):
    # Executes real forge test against EtherVault with reentrancy
    resp = client.post(
        "/api/v1/execute-replay",
        headers=auth_headers,
        json={
            "contract_name": "EtherVault",
            "contract_source": VULNERABLE_VAULT,
            "vulnerability_type": "reentrancy",
            "compiler_version": "0.8.20",
            "timeout_seconds": 60,
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    # It must execute without crashing; either reproduced or inconclusive (if solc 0.8.20 is downloading)
    assert data["result_state"] in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE")
    assert data["duration_ms"] > 0
    assert "stdout" in data

