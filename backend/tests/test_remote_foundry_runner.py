import pytest
from unittest.mock import patch, AsyncMock
import httpx
from app.services.foundry_runner import foundry_runner
from app.core.config import settings

SAMPLE_VULN = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
contract Vault {
    mapping(address => uint256) public balances;
    function deposit() external payable { balances[msg.sender] += msg.value; }
    function withdraw(uint256 amount) external {
        (bool s, ) = msg.sender.call{value: amount}("");
        require(s, "failed");
        balances[msg.sender] -= amount;
    }
}
"""

SAMPLE_PATCH = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
contract Vault {
    mapping(address => uint256) public balances;
    bool private _locked;
    function deposit() external payable { balances[msg.sender] += msg.value; }
    function withdraw(uint256 amount) external {
        require(!_locked, "locked");
        _locked = true;
        balances[msg.sender] -= amount;
        (bool s, ) = msg.sender.call{value: amount}("");
        require(s, "failed");
        _locked = false;
    }
}
"""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Replay Remote Execution Tests
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_remote_replay_unconfigured_uses_local_forge(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", None)
    with patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local, \
         patch.object(foundry_runner, "is_foundry_available", return_value=True):
        mock_local.return_value = {"result_state": "REPRODUCED", "status": "completed"}
        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )
        assert mock_local.called
        assert res["result_state"] == "REPRODUCED"

@pytest.mark.asyncio
async def test_remote_replay_success(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_API_KEY", "secret-key")

    mock_resp = httpx.Response(
        status_code=200,
        json={
            "result_state": "REPRODUCED",
            "status": "completed",
            "execution_trace": "[PASS] test_replay()",
            "stdout": "[PASS] test_replay()",
            "stderr": "",
            "gas_used": 125000,
            "duration_ms": 1100,
            "error_message": None,
            "failure_kind": None,
        },
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-replay"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert not mock_local.called  # Never fell back to local execution
        assert res["result_state"] == "REPRODUCED"
        assert res["gas_used"] == 125000

@pytest.mark.asyncio
async def test_remote_replay_auth_failure_no_fallback(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_API_KEY", "wrong-key")

    mock_resp = httpx.Response(
        status_code=401,
        text="Invalid execution service API key.",
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-replay"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert not mock_local.called  # Strictly no silent fallback
        assert res["result_state"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "authentication failed" in res["error_message"].lower()

@pytest.mark.asyncio
async def test_remote_replay_validation_failure(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    mock_resp = httpx.Response(
        status_code=422,
        text='{"detail": "Invalid contract name"}',
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-replay"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert not mock_local.called
        assert res["result_state"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "422" in res["error_message"]

@pytest.mark.asyncio
async def test_remote_replay_server_error(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    mock_resp = httpx.Response(
        status_code=500,
        text="Internal Server Error in worker sandbox",
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-replay"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert not mock_local.called
        assert res["result_state"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "500" in res["error_message"]

@pytest.mark.asyncio
async def test_remote_replay_timeout(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.side_effect = httpx.TimeoutException("Connection timed out")

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault",
            timeout_seconds=10
        )

        assert mock_post.called
        assert not mock_local.called
        assert res["result_state"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "timed out" in res["error_message"].lower()

@pytest.mark.asyncio
async def test_remote_replay_network_failure(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
         patch.object(foundry_runner, "_run_native_forge", new_callable=AsyncMock) as mock_local:
        mock_post.side_effect = httpx.ConnectError("Failed to establish a new connection: [Errno 111] Connection refused")

        res = await foundry_runner.execute_exploit_replay(
            contract_source=SAMPLE_VULN,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert not mock_local.called
        assert res["result_state"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "connection failed" in res["error_message"].lower()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Patch Verification Remote Execution Tests
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_remote_patch_verification_identity_guard():
    # Even if remote execution is configured, identity guard must catch no-op patch locally
    res = await foundry_runner.execute_patch_verification(
        vulnerable_source=SAMPLE_VULN,
        patched_source=SAMPLE_VULN,
    )
    assert res["verdict"] == "PATCH_FAILED"
    assert res["failure_kind"] == "identical_source"

@pytest.mark.asyncio
async def test_remote_patch_verification_success(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_API_KEY", "secret-key")

    mock_resp = httpx.Response(
        status_code=200,
        json={
            "verdict": "PATCH_VERIFIED",
            "exploit_blocked": True,
            "legitimate_flow_preserved": True,
            "summary": "Verified: Exploit blocked and legitimate flow preserved.",
            "vulnerable_run": {"result_state": "REPRODUCED", "status": "completed"},
            "patched_run": {"result_state": "NOT_REPRODUCED", "status": "completed"},
            "gas_used": 145000,
            "duration_ms": 2200,
            "error_message": None,
            "failure_kind": None,
        },
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-patch-verify"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_patch_verification(
            vulnerable_source=SAMPLE_VULN,
            patched_source=SAMPLE_PATCH,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert res["verdict"] == "PATCH_VERIFIED"
        assert res["exploit_blocked"] is True
        assert res["legitimate_flow_preserved"] is True

@pytest.mark.asyncio
async def test_remote_patch_verification_auth_failure_no_fallback(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_API_KEY", "bad-key")

    mock_resp = httpx.Response(
        status_code=401,
        text="Invalid execution service API key.",
        request=httpx.Request("POST", "http://foundry-worker:8001/api/v1/execute-patch-verify"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_resp

        res = await foundry_runner.execute_patch_verification(
            vulnerable_source=SAMPLE_VULN,
            patched_source=SAMPLE_PATCH,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert res["verdict"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert res["vulnerable_run"]["result_state"] == "INCONCLUSIVE"
        assert res["patched_run"]["result_state"] == "INCONCLUSIVE"
        assert "authentication failed" in res["error_message"].lower()

@pytest.mark.asyncio
async def test_remote_patch_verification_network_failure(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = httpx.ConnectError("Network unreachable")

        res = await foundry_runner.execute_patch_verification(
            vulnerable_source=SAMPLE_VULN,
            patched_source=SAMPLE_PATCH,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert res["verdict"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "connection failed" in res["error_message"].lower()

@pytest.mark.asyncio
async def test_remote_patch_verification_timeout(monkeypatch):
    monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", "http://foundry-worker:8001")

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = httpx.TimeoutException("Remote timeout")

        res = await foundry_runner.execute_patch_verification(
            vulnerable_source=SAMPLE_VULN,
            patched_source=SAMPLE_PATCH,
            vulnerability_type="reentrancy",
            contract_name="Vault"
        )

        assert mock_post.called
        assert res["verdict"] == "INCONCLUSIVE"
        assert res["failure_kind"] == "remote_execution_error"
        assert "timed out" in res["error_message"].lower()

