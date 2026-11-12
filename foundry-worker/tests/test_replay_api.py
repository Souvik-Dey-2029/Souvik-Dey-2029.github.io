from unittest.mock import patch
from fastapi.testclient import TestClient
from tests.conftest import VULNERABLE_VAULT

def test_replay_reproduced_on_pass(client: TestClient, auth_headers):
    mock_stdout = "[PASS] test_exploit_replay() (gas: 145000)\nTraces:\n  target::deposit()\n"
    with patch("app.services.replay_executor.execute_subcommand") as mock_exec, \
         patch("app.services.replay_executor.resolve_binary", return_value="/mock/forge"):
        mock_exec.return_value = (0, mock_stdout, "", False)

        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
                "vulnerability_type": "reentrancy",
                "compiler_version": "0.8.20",
                "timeout_seconds": 30,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "REPRODUCED"
        assert data["status"] == "completed"
        assert data["gas_used"] == 145000
        assert data["error_message"] is None

def test_replay_not_reproduced(client: TestClient, auth_headers):
    mock_stdout = "[FAIL: Reentrant call failed to execute (blocked or reverted)] test_exploit_replay()"
    with patch("app.services.replay_executor.execute_subcommand") as mock_exec, \
         patch("app.services.replay_executor.resolve_binary", return_value="/mock/forge"):
        mock_exec.return_value = (1, mock_stdout, "", False)

        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
                "vulnerability_type": "reentrancy",
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "NOT_REPRODUCED"
        assert data["status"] == "completed"

def test_replay_test_execution_failed(client: TestClient, auth_headers):
    mock_stdout = "[FAIL: Initial withdrawal failed] test_exploit_replay()"
    with patch("app.services.replay_executor.execute_subcommand") as mock_exec, \
         patch("app.services.replay_executor.resolve_binary", return_value="/mock/forge"):
        mock_exec.return_value = (1, mock_stdout, "", False)

        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
                "vulnerability_type": "reentrancy",
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "TEST_EXECUTION_FAILED"
        assert data["status"] == "failed"
        assert data["failure_kind"] == "harness_revert"

def test_replay_setup_failure(client: TestClient, auth_headers):
    mock_stdout = "[FAIL: EvmError: Revert] setUp() (gas: 0)"
    with patch("app.services.replay_executor.execute_subcommand") as mock_exec, \
         patch("app.services.replay_executor.resolve_binary", return_value="/mock/forge"):
        mock_exec.return_value = (1, mock_stdout, "", False)

        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "INCONCLUSIVE"
        assert data["failure_kind"] == "setup_failure"

def test_replay_timeout(client: TestClient, auth_headers):
    with patch("app.services.replay_executor.execute_subcommand") as mock_exec, \
         patch("app.services.replay_executor.resolve_binary", return_value="/mock/forge"):
        mock_exec.return_value = (-1, "", "TimeoutExpired", True)

        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
                "timeout_seconds": 15,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "INCONCLUSIVE"
        assert data["failure_kind"] == "timeout"
        assert "timed out" in data["error_message"].lower()

def test_replay_forge_missing(client: TestClient, auth_headers):
    with patch("app.services.replay_executor.resolve_binary", return_value=None):
        resp = client.post(
            "/api/v1/execute-replay",
            headers=auth_headers,
            json={
                "contract_name": "EtherVault",
                "contract_source": VULNERABLE_VAULT,
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["result_state"] == "INCONCLUSIVE"
        assert data["failure_kind"] == "forge_unavailable"
