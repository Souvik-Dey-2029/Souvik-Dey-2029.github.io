"""
Comprehensive Dynamic EVM Replay & Anvil/Foundry Integration Tests
Tests Anvil process lifecycle, contract deployment, trace normalization,
report synthesis, and the new asynchronous replay API endpoints.
"""

import pytest
import asyncio
from pathlib import Path
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db, AsyncSessionLocal
from app.services.anvil_manager import anvil_manager
from app.services.contract_deployment_service import contract_deployment_service
from app.services.transaction_trace_service import transaction_trace_service
from app.services.replay_report_service import replay_report_service
from app.services.replay_service import replay_service

SAMPLE_VAULT_SOURCE = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract EtherVault {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        (bool sent, ) = msg.sender.call{value: amount}("");
        require(sent, "Failed");
        unchecked {
            balances[msg.sender] -= amount;
        }
    }
}
"""

FORGE_TRACE_SAMPLE = """
[PASS] test_reentrancy_exploit_succeeds() (gas: 154231)
Traces:
  [154231] ExploitReplayTest::test_reentrancy_exploit_succeeds()
    ├─ [28100] EtherVault::deposit{value: 1000000000000000000}()
    │   └─ ← [Return]
    ├─ [65000] ReentrancyAttacker::attack{value: 100000000000000000}()
    │   ├─ [28100] EtherVault::deposit{value: 100000000000000000}()
    │   │   └─ ← [Return]
    │   ├─ [35000] EtherVault::withdraw(100000000000000000)
    │   │   ├─ [0] ReentrancyAttacker::fallback{value: 100000000000000000}()
    │   │   │   ├─ [32000] EtherVault::withdraw(100000000000000000)
    │   │   │   │   └─ ← [Return]
    │   │   │   └─ ← [Return]
    │   │   └─ ← [Return]
    │   └─ ← [Return]
    └─ ← [Return]
"""


@pytest.mark.asyncio
async def test_anvil_manager_lifecycle():
    """Verify Anvil process starts, responds to RPC health queries, and cleans up cleanly."""
    if not anvil_manager.is_anvil_available():
        pytest.skip("Anvil executable not available")

    inst = await anvil_manager.launch_instance()
    assert inst.port > 0
    assert inst.rpc_url.startswith("http://127.0.0.1:")
    assert len(inst.accounts) > 0
    assert len(inst.private_keys) > 0

    healthy = await inst.is_healthy()
    assert healthy is True

    anvil_manager.stop_instance(inst)
    assert inst.process.poll() is not None


@pytest.mark.asyncio
async def test_contract_deployment_on_anvil():
    """Verify compiling contract and deploying to isolated local Anvil instance."""
    if not anvil_manager.is_anvil_available():
        pytest.skip("Anvil executable not available")

    inst = await anvil_manager.launch_instance()
    try:
        dep_res = await contract_deployment_service.deploy_contract(
            rpc_url=inst.rpc_url,
            source_code=SAMPLE_VAULT_SOURCE,
            contract_name="EtherVault",
            compiler_version="0.8.20",
        )
        assert dep_res.success is True
        assert dep_res.contract_address is not None
        assert dep_res.contract_address.startswith("0x")
        assert dep_res.transaction_hash is not None
        assert dep_res.gas_used is not None
        assert dep_res.gas_used > 0
    finally:
        inst.stop()


def test_transaction_trace_parser():
    """Verify parsing hierarchical Forge execution call traces."""
    steps = transaction_trace_service.parse_forge_traces(FORGE_TRACE_SAMPLE)
    assert len(steps) > 0
    root = steps[0]
    assert "ExploitReplayTest" in root.caller
    assert len(root.subcalls) >= 2
    # Verify attacker deposit/withdraw subcalls are preserved
    attacker_call = next((s for s in root.subcalls if "ReentrancyAttacker" in s.caller), None)
    assert attacker_call is not None
    assert len(attacker_call.subcalls) >= 2


def test_transaction_trace_parser_accepts_genuine_utf8_forge_trace():
    """Actual Forge UTF-8 tree characters must produce nested structured calls."""
    raw = (
        "  [100] ReplayTest::test_exploit()\n"
        "    \u251c\u2500 [80] MaliciousReceiver::executeAttack{value: 1 ether}()\n"
        "    \u2502   \u251c\u2500 [60] VaultRouter::withdraw(1 ether)\n"
        "    \u2502   \u2502   \u251c\u2500 [40] MaliciousReceiver::receive{value: 1 ether}()\n"
        "    \u2502   \u2502   \u2502   \u2514\u2500 [20] VaultRouter::withdraw(1 ether)\n"
        "    \u2502   \u2502   \u2502   \u2514\u2500 \u2190 [Return]\n"
    )
    roots = transaction_trace_service.parse_forge_traces(raw)
    assert len(roots) == 1
    assert roots[0].subcalls[0].function_name.startswith("executeAttack")
    assert roots[0].subcalls[0].subcalls[0].subcalls[0].depth == 3
    assert roots[0].subcalls[0].value_eth == "1 ether"


def test_replay_report_generation():
    """Verify structured report synthesis and markdown generation."""
    report = replay_report_service.generate_report(
        replay_id="test-rep-001",
        project_id="test-proj-001",
        contract_name="EtherVault",
        result_state="REPRODUCED",
        execution_environment="foundry+anvil",
        duration_ms=450,
        finding_details={
            "title": "State Reentrancy in withdraw",
            "vulnerability_type": "Reentrancy",
            "severity": "high",
            "detector_id": "reentrancy-eth",
            "affected_function": "withdraw",
            "line_start": 10,
            "line_end": 18,
        },
        deployment_details={
            "contract_address": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
            "transaction_hash": "0xabcdef123456",
            "gas_used": 150000,
        },
        transaction_metrics={
            "total_transactions": 2,
            "successful_transactions": 2,
            "failed_transactions": 0,
            "total_gas_used": 280000,
        },
        raw_stdout=FORGE_TRACE_SAMPLE,
    )

    assert report["replay_id"] == "test-rep-001"
    assert report["result_state"] == "REPRODUCED"
    assert report["verdict_badge"] == "CONFIRMED_VULNERABLE"
    assert "EtherVault" in report["markdown_report"]
    assert "reentrancy-eth" in report["markdown_report"]
    assert "0x5FbDB2315678afecb367f032d93F642f64180aa3" in report["markdown_report"]


@pytest.mark.asyncio
async def test_replays_api_full_workflow():
    """
    End-to-End API verification of the new Replay endpoints:
    1. Upload vulnerable contract and run static analysis
    2. POST /api/v1/replays -> creates replay job
    3. GET /api/v1/replays/{id}/status -> poll until completed
    4. GET /api/v1/replays/{id}/traces -> verify call traces
    5. GET /api/v1/replays/{id}/report -> verify structured & markdown reports
    6. GET /api/v1/replays/{id} -> full details
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create Project
        p_res = await ac.post("/api/v1/projects", json={"name": "Dynamic Replay Project"})
        assert p_res.status_code == 201
        project_id = p_res.json()["id"]

        # Upload Contract
        files = {"file": ("EtherVault.sol", SAMPLE_VAULT_SOURCE.encode("utf-8"), "text/plain")}
        u_res = await ac.post("/api/v1/contracts/upload", data={"project_id": project_id}, files=files)
        assert u_res.status_code == 201
        contract_id = u_res.json()["id"]

        # Run Analysis
        a_res = await ac.post("/api/v1/analyses", json={
            "project_id": project_id,
            "contract_id": contract_id,
            "analysis_type": "deep",
        })
        assert a_res.status_code == 201
        analysis_id = a_res.json()["id"]

        await asyncio.sleep(0.5)

        # Get Reentrancy Finding
        f_res = await ac.get(f"/api/v1/findings?analysis_id={analysis_id}")
        assert f_res.status_code == 200
        findings = f_res.json()
        reentrancy_finding = next((f for f in findings if "reentrancy" in f["vulnerability_type"].lower()), findings[0])
        finding_id = reentrancy_finding["id"]

        # 1. POST /api/v1/replays
        replay_create_res = await ac.post("/api/v1/replays", json={
            "finding_id": finding_id,
            "project_id": project_id,
            "contract_id": contract_id,
        })
        assert replay_create_res.status_code == 201
        replay_init = replay_create_res.json()
        replay_id = replay_init["id"]
        assert replay_init["status"] in ("queued", "running")

        # 2. GET /api/v1/replays/{id}/status (poll)
        max_attempts = 40
        final_status = None
        for _ in range(max_attempts):
            await asyncio.sleep(0.5)
            status_res = await ac.get(f"/api/v1/replays/{replay_id}/status")
            assert status_res.status_code == 200
            status_data = status_res.json()
            if status_data["status"] in ("completed", "failed", "inconclusive"):
                final_status = status_data
                break

        assert final_status is not None, "Replay job timed out"
        assert final_status["status"] == "completed"
        assert final_status["result_state"] == "REPRODUCED"

        # 3. GET /api/v1/replays/{id}/traces
        traces_res = await ac.get(f"/api/v1/replays/{replay_id}/traces")
        assert traces_res.status_code == 200
        traces_data = traces_res.json()
        assert traces_data["id"] == replay_id
        assert traces_data["execution_trace"] is not None
        assert "PASS" in traces_data["execution_trace"] or "Exploit" in traces_data["execution_trace"]

        # 4. GET /api/v1/replays/{id}/report
        report_res = await ac.get(f"/api/v1/replays/{replay_id}/report")
        assert report_res.status_code == 200
        report_data = report_res.json()
        assert report_data["result_state"] == "REPRODUCED"
        assert report_data["verdict_badge"] == "CONFIRMED_VULNERABLE"
        assert "markdown_report" in report_data
        assert "EtherVault" in report_data["markdown_report"]

        # 5. GET /api/v1/replays/{id}
        details_res = await ac.get(f"/api/v1/replays/{replay_id}")
        assert details_res.status_code == 200
        details_data = details_res.json()
        assert details_data["id"] == replay_id
        assert details_data["result_state"] == "REPRODUCED"

        # 6. GET /api/v1/replays (list all user replays)
        list_res = await ac.get("/api/v1/replays")
        assert list_res.status_code == 200
        replays_list = list_res.json()
        assert isinstance(replays_list, list)
        assert any(r["id"] == replay_id for r in replays_list)


@pytest.mark.asyncio
async def test_replay_cancellation():
    """Verify cancelling an active or queued replay."""
    replay_id = "test-cancel-replay-id"
    replay_service._jobs[replay_id] = {
        "id": replay_id,
        "user_id": "test-user-id",
        "status": "queued",
        "stage": "initializing",
        "progress_percent": 10,
        "cancel_requested": False,
    }

    cancelled = replay_service.cancel_job(replay_id)
    assert cancelled is True
    assert replay_service._jobs[replay_id]["status"] == "cancelled"
    assert replay_service._jobs[replay_id]["cancel_requested"] is True


@pytest.mark.asyncio
async def test_reentrancy_vulnerable_vs_safe_contracts():
    """
    Empirically verifies:
    1. VulnerableVault produces REPRODUCED (CONFIRMED_VULNERABLE)
    2. CorrectedVault (safe with CEI) produces NOT_REPRODUCED
    """
    from app.services.foundry_runner import foundry_runner
    if not foundry_runner.is_foundry_available():
        pytest.skip("Foundry not available")

    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "reentrancy"
    vuln_path = fixtures_dir / "VulnerableVault.sol"
    safe_path = fixtures_dir / "CorrectedVault.sol"
    with open(vuln_path, "r", encoding="utf-8") as f:
        vuln_src = f.read()
    with open(safe_path, "r", encoding="utf-8") as f:
        safe_src = f.read()

    # 1. Vulnerable contract test
    vuln_res = await foundry_runner.execute_exploit_replay(
        contract_source=vuln_src,
        vulnerability_type="Reentrancy",
        contract_name="VulnerableVault",
        compiler_version="0.8.20",
    )
    assert vuln_res["result_state"] == "REPRODUCED"
    assert vuln_res["status"] == "completed"
    assert "[PASS]" in vuln_res["stdout"]

    # 2. Safe contract test (CEI pattern)
    safe_res = await foundry_runner.execute_exploit_replay(
        contract_source=safe_src,
        vulnerability_type="Reentrancy",
        contract_name="CorrectedVault",
        compiler_version="0.8.20",
    )
    assert safe_res["result_state"] == "NOT_REPRODUCED"
    assert safe_res["status"] == "completed"
    assert "[FAIL" in safe_res["stdout"]
    assert "Insufficient balance" in safe_res["stdout"]


def test_affected_function_and_report_explanation():
    """Verify affected function defaults to withdraw instead of None, and report explains NOT_REPRODUCED."""
    report = replay_report_service.generate_report(
        replay_id="rep-safe-001",
        project_id="proj-001",
        contract_name="CorrectedVault",
        result_state="NOT_REPRODUCED",
        execution_environment="foundry+anvil",
        duration_ms=300,
        finding_details={
            "title": "State Reentrancy",
            "vulnerability_type": "Reentrancy",
            "severity": "high",
            "detector_id": "reentrancy-eth",
            "affected_function": None,
        },
        raw_stdout="[FAIL: Reentrant call failed to execute] Insufficient balance",
    )

    assert report["result_state"] == "NOT_REPRODUCED"
    assert report["verdict_badge"] == "NOT_REPRODUCIBLE"
    assert "Affected Function:** `withdraw`" in report["markdown_report"]
    assert "Insufficient balance" in report["markdown_report"]
    assert "None" not in report["markdown_report"]


def test_transaction_metrics_accounting():
    """Verify transaction metrics accurately distinguish deployment, internal calls, and assertion failures."""
    steps = transaction_trace_service.parse_forge_traces(FORGE_TRACE_SAMPLE)
    metrics = transaction_trace_service.compute_trace_metrics(
        traces=steps,
        deployment_details={"contract_address": "0x123", "gas_used": 100000},
        result_state="REPRODUCED",
        raw_stdout=FORGE_TRACE_SAMPLE,
        total_gas=154231,
    )

    assert metrics["deployment_transactions"] == 1
    assert metrics["internal_calls"] > 0
    assert metrics["total_gas_used"] == 154231


# ---------------------------------------------------------------------------
# Regression tests: setUp() failure classification
# ---------------------------------------------------------------------------

def test_setup_failure_classified_correctly_exact_forge_output():
    """Forge prints '[FAIL: EvmError: Revert] setUp() (gas: 0)' — must return True."""
    from app.services.foundry_runner import _detect_setup_failure
    forge_stdout = "[FAIL: EvmError: Revert] setUp() (gas: 0)"
    assert _detect_setup_failure(forge_stdout, "") is True


def test_setup_failure_classified_correctly_setup_failed_text():
    """'Setup failed' in output — must return True."""
    from app.services.foundry_runner import _detect_setup_failure
    assert _detect_setup_failure("Setup failed: VM error", "") is True


def test_actual_test_fail_not_classified_as_setup_failure():
    """A real test function failure must NOT be detected as setUp() failure."""
    from app.services.foundry_runner import _detect_setup_failure
    forge_stdout = "[FAIL: assertion failed] test_exploit_reentrancy() (gas: 44805)"
    assert _detect_setup_failure(forge_stdout, "") is False


def test_passing_test_not_classified_as_setup_failure():
    """A passing test must NOT be detected as setUp() failure."""
    from app.services.foundry_runner import _detect_setup_failure
    forge_stdout = "[PASS] test_exploit_reentrancy() (gas: 44805)"
    assert _detect_setup_failure(forge_stdout, "") is False


def test_setup_failure_detection_is_sufficient_guard():
    """Confirm _detect_setup_failure True means downstream code uses INCONCLUSIVE branch.

    The actual classification is inline in FoundryRunner.execute_exploit_replay; this
    test validates the guard function that branches into that path is correct.
    """
    from app.services.foundry_runner import _detect_setup_failure

    # Forge setUp() revert — must be detected
    forge_stdout = "[FAIL: EvmError: Revert] setUp() (gas: 0)"
    assert _detect_setup_failure(forge_stdout, "") is True, (
        "setUp() revert output must be detected by _detect_setup_failure. "
        "Without this, the runner falls through to NOT_REPRODUCED — a wrong verdict."
    )

    # Normal test failure — must NOT be detected as setUp failure
    normal_fail = "[FAIL: insufficient balance] test_exploit_reentrancy() (gas: 44805)"
    assert _detect_setup_failure(normal_fail, "") is False, (
        "A normal test failure should not be classified as setUp() failure."
    )


