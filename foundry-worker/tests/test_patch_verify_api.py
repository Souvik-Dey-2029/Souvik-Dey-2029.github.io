from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from tests.conftest import VULNERABLE_VAULT, PATCHED_VAULT

def test_patch_verify_identity_guard(client: TestClient, auth_headers):
    resp = client.post(
        "/api/v1/execute-patch-verify",
        headers=auth_headers,
        json={
            "contract_name": "EtherVault",
            "vulnerable_source": VULNERABLE_VAULT,
            "patched_source": VULNERABLE_VAULT,
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["verdict"] == "PATCH_FAILED"
    assert data["failure_kind"] == "identical_source"
    assert data["exploit_blocked"] is False
    assert data["legitimate_flow_preserved"] is False
    assert "no-op patch" in data["summary"].lower()

def test_patch_verify_successful_patch(client: TestClient, auth_headers):
    vuln_run = {
        "result_state": "REPRODUCED",
        "status": "completed",
        "gas_used": 140000,
        "error_message": None,
    }
    patch_run = {
        "result_state": "NOT_REPRODUCED",
        "exploit_blocked": True,
        "legitimate_flow_preserved": True,
        "gas_used": 150000,
        "error_message": None,
    }

    with patch("app.services.patch_executor.execute_replay", new_callable=AsyncMock) as mock_vuln, \
         patch("app.services.patch_executor.execute_patch_test", new_callable=AsyncMock) as mock_patch:
        mock_vuln.return_value = vuln_run
        mock_patch.return_value = patch_run

        resp = client.post(
            "/api/v1/execute-patch-verify",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "vulnerable_source": VULNERABLE_VAULT,
                "patched_source": PATCHED_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "PATCH_VERIFIED"
        assert data["exploit_blocked"] is True
        assert data["legitimate_flow_preserved"] is True
        assert data["failure_kind"] is None

def test_patch_verify_regression_detected(client: TestClient, auth_headers):
    vuln_run = {"result_state": "REPRODUCED", "status": "completed"}
    patch_run = {
        "result_state": "REGRESSION",
        "exploit_blocked": True,
        "legitimate_flow_preserved": False,
        "failure_kind": "legitimate_functionality_broken",
    }

    with patch("app.services.patch_executor.execute_replay", new_callable=AsyncMock) as mock_vuln, \
         patch("app.services.patch_executor.execute_patch_test", new_callable=AsyncMock) as mock_patch:
        mock_vuln.return_value = vuln_run
        mock_patch.return_value = patch_run

        resp = client.post(
            "/api/v1/execute-patch-verify",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "vulnerable_source": VULNERABLE_VAULT,
                "patched_source": PATCHED_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "REGRESSION_DETECTED"
        assert data["exploit_blocked"] is True
        assert data["legitimate_flow_preserved"] is False
        assert data["failure_kind"] == "legitimate_functionality_broken"

def test_patch_verify_exploit_not_blocked(client: TestClient, auth_headers):
    vuln_run = {"result_state": "REPRODUCED", "status": "completed"}
    patch_run = {
        "result_state": "REPRODUCED",
        "exploit_blocked": False,
        "legitimate_flow_preserved": True,
        "failure_kind": "exploit_not_blocked",
    }

    with patch("app.services.patch_executor.execute_replay", new_callable=AsyncMock) as mock_vuln, \
         patch("app.services.patch_executor.execute_patch_test", new_callable=AsyncMock) as mock_patch:
        mock_vuln.return_value = vuln_run
        mock_patch.return_value = patch_run

        resp = client.post(
            "/api/v1/execute-patch-verify",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "vulnerable_source": VULNERABLE_VAULT,
                "patched_source": PATCHED_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "PATCH_FAILED"
        assert data["exploit_blocked"] is False
        assert data["failure_kind"] == "exploit_not_blocked"

def test_patch_verify_baseline_not_reproduced_inconclusive(client: TestClient, auth_headers):
    vuln_run = {"result_state": "NOT_REPRODUCED", "status": "completed"}
    patch_run = {
        "result_state": "NOT_REPRODUCED",
        "exploit_blocked": True,
        "legitimate_flow_preserved": True,
    }

    with patch("app.services.patch_executor.execute_replay", new_callable=AsyncMock) as mock_vuln, \
         patch("app.services.patch_executor.execute_patch_test", new_callable=AsyncMock) as mock_patch:
        mock_vuln.return_value = vuln_run
        mock_patch.return_value = patch_run

        resp = client.post(
            "/api/v1/execute-patch-verify",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "vulnerable_source": VULNERABLE_VAULT,
                "patched_source": PATCHED_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "INCONCLUSIVE"
        assert data["failure_kind"] == "exploit_not_reproduced"
