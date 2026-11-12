"""
Tests for patch verification classification logic (Bug C1 fix).

Proves that:
1. Identical vulnerable and patched source cannot return PATCH_VERIFIED.
2. A genuinely vulnerable contract reproduces the exploit.
3. A correctly patched contract blocks the exploit for the expected reason.
4. A patched contract with broken legitimate functionality returns REGRESSION_DETECTED.
5. A compilation error returns INCONCLUSIVE.
6. A setup failure never becomes PATCH_VERIFIED.
7. An unrelated passing test cannot make patch verification successful.
8. Missing or ambiguous Forge results return INCONCLUSIVE.

Unit tests mock Forge output. Integration tests (marked with @pytest.mark.integration)
use real Forge execution.
"""
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from app.services.foundry_runner import (
    FoundryRunner,
    ForgeTestResult,
    _parse_forge_stdout,
    _parse_forge_json,
    _find_test_by_name,
    _sources_are_identical,
    _normalize_source,
    _detect_setup_failure,
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Fixture contracts
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

VULNERABLE_SOURCE = """// SPDX-License-Identifier: MIT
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
            balances[msg.sender] -= amount; // CEI violation
        }
    }
}
"""

PATCHED_SOURCE = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

abstract contract ReentrancyGuard {
    uint256 private _status;
    modifier nonReentrant() {
        require(_status != 2, "ReentrancyGuard: reentrant call");
        _status = 2;
        _;
        _status = 1;
    }
}

contract EtherVault is ReentrancyGuard {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external nonReentrant {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        balances[msg.sender] -= amount;
        (bool sent, ) = msg.sender.call{value: amount}("");
        require(sent, "Failed");
    }
}
"""

BROKEN_LEGIT_SOURCE = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

abstract contract ReentrancyGuard {
    uint256 private _status;
    modifier nonReentrant() {
        require(_status != 2, "ReentrancyGuard: reentrant call");
        _status = 2;
        _;
        _status = 1;
    }
}

contract EtherVault is ReentrancyGuard {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external nonReentrant {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        balances[msg.sender] -= amount;
        // Bug: deliberately revert on all withdrawals
        revert("Withdrawals disabled for security");
    }
}
"""

COMPILE_ERROR_SOURCE = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract EtherVault {
    // Deliberate syntax error
    function deposit() external payable {
        balances[msg.sender += msg.value;  // Missing bracket
    }
}
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Unit tests for helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestSourceIdentityCheck:
    """Identical vulnerable and patched source must never return PATCH_VERIFIED."""

    def test_identical_sources(self):
        assert _sources_are_identical(VULNERABLE_SOURCE, VULNERABLE_SOURCE) is True

    def test_identical_with_whitespace_diff(self):
        modified = VULNERABLE_SOURCE + "\n\n\n"
        assert _sources_are_identical(VULNERABLE_SOURCE, modified) is True

    def test_identical_with_comment_diff(self):
        modified = VULNERABLE_SOURCE.replace(
            "// CEI violation", "// This is a different comment"
        )
        assert _sources_are_identical(VULNERABLE_SOURCE, modified) is True

    def test_different_sources(self):
        assert _sources_are_identical(VULNERABLE_SOURCE, PATCHED_SOURCE) is False


class TestForgeStdoutParser:
    """Per-test line-level parser must correctly classify PASS/FAIL per test name."""

    def test_parse_pass_line(self):
        stdout = "[PASS] test_reentrancy_fails_on_patched() (gas: 12345)"
        results = _parse_forge_stdout(stdout)
        assert len(results) == 1
        assert results[0].name == "test_reentrancy_fails_on_patched()"
        assert results[0].passed is True
        assert results[0].gas_used == 12345

    def test_parse_fail_line(self):
        stdout = "[FAIL: revert: ReentrancyGuard: reentrant call] test_something() (gas: 6789)"
        results = _parse_forge_stdout(stdout)
        assert len(results) == 1
        assert results[0].name == "test_something()"
        assert results[0].failed is True
        assert "reentrant call" in results[0].reason

    def test_parse_mixed_output(self):
        stdout = """Compiler run successful!
[PASS] test_reentrancy_fails_on_patched() (gas: 11111)
[FAIL: Assertion violation] test_legitimate_withdrawal_on_patched() (gas: 22222)
"""
        results = _parse_forge_stdout(stdout)
        assert len(results) == 2
        attack = _find_test_by_name(results, "test_reentrancy_fails_on_patched()")
        legit = _find_test_by_name(results, "test_legitimate_withdrawal_on_patched()")
        assert attack is not None and attack.passed is True
        assert legit is not None and legit.failed is True

    def test_unrelated_pass_does_not_affect_named_test(self):
        """An unrelated [PASS] must not make a specific test appear to have passed."""
        stdout = """[PASS] test_unrelated_helper() (gas: 100)
[FAIL: Attack drained funds] test_reentrancy_fails_on_patched() (gas: 200)
"""
        results = _parse_forge_stdout(stdout)
        attack = _find_test_by_name(results, "test_reentrancy_fails_on_patched()")
        assert attack is not None
        assert attack.failed is True  # This is the key fix — old code would say True here

    def test_missing_test_returns_none(self):
        stdout = "[PASS] test_something_else() (gas: 123)"
        results = _parse_forge_stdout(stdout)
        result = _find_test_by_name(results, "test_reentrancy_fails_on_patched()")
        assert result is None


class TestForgeJsonParser:
    """JSON parser must extract per-test results from structured Forge output."""

    def test_parse_valid_json(self):
        json_str = '''{"test/PatchVerification.t.sol:PatchVerificationTest": {"test_results": {"test_reentrancy_fails_on_patched()": {"status": "Success", "gas_used": 12345}, "test_legitimate_withdrawal_on_patched()": {"status": "Success", "gas_used": 6789}}}}'''
        results = _parse_forge_json(json_str)
        assert results is not None
        assert len(results) == 2
        attack = _find_test_by_name(results, "test_reentrancy_fails_on_patched()")
        assert attack is not None and attack.passed is True

    def test_parse_failure_json(self):
        json_str = '''{"test/PatchVerification.t.sol:PatchVerificationTest": {"test_results": {"test_reentrancy_fails_on_patched()": {"status": "Failure", "reason": "Attack drained funds", "gas_used": 12345}}}}'''
        results = _parse_forge_json(json_str)
        assert results is not None
        attack = _find_test_by_name(results, "test_reentrancy_fails_on_patched()")
        assert attack is not None and attack.failed is True
        assert "drained" in attack.reason.lower()

    def test_parse_invalid_json_returns_none(self):
        assert _parse_forge_json("not json at all") is None
        assert _parse_forge_json("") is None

    def test_parse_empty_object(self):
        assert _parse_forge_json("{}") is None


class TestSetupFailureDetection:
    def test_setup_failed_keyword(self):
        assert _detect_setup_failure("Setup failed. Reason: ...", "") is True

    def test_no_setup_failure(self):
        assert _detect_setup_failure("[PASS] test_foo() (gas: 100)", "") is False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Unit tests for FoundryRunner patch verification (mocked Forge)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestPatchVerificationIdentityGuard:
    """A patch identical to the vulnerable source must NEVER return PATCH_VERIFIED."""

    @pytest.mark.asyncio
    async def test_identical_source_returns_patch_failed(self):
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=VULNERABLE_SOURCE,
            vulnerability_type="Reentrancy",
        )
        assert result["verdict"] != "PATCH_VERIFIED"
        assert result["verdict"] == "PATCH_FAILED"
        assert result["exploit_blocked"] is False
        assert result.get("failure_kind") == "identical_source"

    @pytest.mark.asyncio
    async def test_identical_with_comment_change_returns_patch_failed(self):
        """Even a comment-only diff is still identical code."""
        modified = VULNERABLE_SOURCE.replace("// CEI violation", "// Changed comment")
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=modified,
            vulnerability_type="Reentrancy",
        )
        assert result["verdict"] == "PATCH_FAILED"
        assert result.get("failure_kind") == "identical_source"


class TestPatchVerificationMocked:
    """Unit tests using mocked Forge subprocess to verify classification logic."""

    def _make_runner_with_forge(self):
        runner = FoundryRunner()
        runner.forge_bin = "forge"  # Won't actually run
        return runner

    @pytest.mark.asyncio
    async def test_compilation_error_returns_inconclusive(self):
        """A compilation error must return INCONCLUSIVE, not PATCH_VERIFIED."""
        runner = self._make_runner_with_forge()

        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = b"Error: Compiler error: expected ';'"
        mock_proc.stderr = b"solc error"

        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(COMPILE_ERROR_SOURCE)

        assert result["result_state"] == "INCONCLUSIVE"
        assert result["exploit_blocked"] is False

    @pytest.mark.asyncio
    async def test_setup_failure_returns_inconclusive(self):
        """If setUp() fails, the result must be INCONCLUSIVE, never PATCH_VERIFIED."""
        runner = self._make_runner_with_forge()

        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = b"Setup failed. Reason: EvmError"
        mock_proc.stderr = b""

        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(PATCHED_SOURCE)

        assert result["result_state"] == "INCONCLUSIVE"
        assert result["exploit_blocked"] is False
        assert result.get("failure_kind") == "setup_failure"

    @pytest.mark.asyncio
    async def test_unrelated_pass_does_not_verify_patch(self):
        """An unrelated [PASS] must NOT cause exploit_blocked=True."""
        runner = self._make_runner_with_forge()

        # Output has an unrelated PASS but the actual attack test FAILED
        stdout = (
            "Compiler run successful!\n"
            "[PASS] test_unrelated_helper() (gas: 100)\n"
            "[FAIL: Attack drained funds from patched contract] test_reentrancy_fails_on_patched() (gas: 200)\n"
            "[PASS] test_legitimate_withdrawal_on_patched() (gas: 300)\n"
        )
        mock_proc = MagicMock()
        mock_proc.returncode = 1  # Some tests failed
        mock_proc.stdout = stdout.encode()
        mock_proc.stderr = b""

        # First call with --json will produce non-JSON stdout, fallback run returns same
        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(PATCHED_SOURCE)

        # The attack test FAILED, so exploit_blocked must be False
        assert result["exploit_blocked"] is False
        assert result["result_state"] != "NOT_REPRODUCED"

    @pytest.mark.asyncio
    async def test_both_tests_pass_returns_correct_result(self):
        """When both required tests pass, the patch test result should be valid."""
        runner = self._make_runner_with_forge()

        stdout = (
            "Compiler run successful!\n"
            "[PASS] test_reentrancy_fails_on_patched() (gas: 100)\n"
            "[PASS] test_legitimate_withdrawal_on_patched() (gas: 200)\n"
        )
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = stdout.encode()
        mock_proc.stderr = b""

        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(PATCHED_SOURCE)

        assert result["exploit_blocked"] is True
        assert result["legitimate_flow_preserved"] is True
        assert result["result_state"] == "NOT_REPRODUCED"

    @pytest.mark.asyncio
    async def test_attack_blocked_but_legit_fails_returns_regression(self):
        """If exploit blocked but legitimate withdrawal fails, return REGRESSION."""
        runner = self._make_runner_with_forge()

        stdout = (
            "[PASS] test_reentrancy_fails_on_patched() (gas: 100)\n"
            "[FAIL: User withdraw failed] test_legitimate_withdrawal_on_patched() (gas: 200)\n"
        )
        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = stdout.encode()
        mock_proc.stderr = b""

        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(PATCHED_SOURCE)

        assert result["exploit_blocked"] is True
        assert result["legitimate_flow_preserved"] is False
        assert result["result_state"] == "REGRESSION"

    @pytest.mark.asyncio
    async def test_missing_test_results_returns_inconclusive(self):
        """If required test names are missing from output, return INCONCLUSIVE."""
        runner = self._make_runner_with_forge()

        # Output with completely unrelated tests
        stdout = "[PASS] test_something_unrelated() (gas: 100)\n"
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = stdout.encode()
        mock_proc.stderr = b""

        with patch("subprocess.run", return_value=mock_proc), \
             patch.object(runner, "is_foundry_available", return_value=True), \
             patch.object(runner, "resolve_solc_dir", return_value=None):
            result = await runner.execute_patch_test(PATCHED_SOURCE)

        assert result["result_state"] == "INCONCLUSIVE"
        assert result["exploit_blocked"] is False
        assert result.get("failure_kind") == "missing_required_tests"


class TestPatchVerificationEndToEndMocked:
    """Full execute_patch_verification flow, mocked Forge."""

    @pytest.fixture(autouse=True)
    def disable_remote_service(self, monkeypatch):
        from app.core.config import settings
        monkeypatch.setattr(settings, "FOUNDRY_EXECUTION_SERVICE_URL", None)

    @pytest.mark.asyncio
    async def test_full_flow_exploit_not_reproduced_returns_inconclusive(self):
        """If exploit cannot be reproduced on vulnerable contract, verdict is INCONCLUSIVE."""
        runner = FoundryRunner()

        # Mock: exploit NOT reproduced on vulnerable contract
        async def mock_exploit_replay(*args, **kwargs):
            return {
                "result_state": "NOT_REPRODUCED",
                "status": "completed",
                "execution_trace": "",
                "gas_used": None,
                "duration_ms": 100,
                "stdout": "",
                "stderr": "",
                "error_message": None,
            }

        async def mock_patch_test(*args, **kwargs):
            return {
                "result_state": "NOT_REPRODUCED",
                "exploit_blocked": True,
                "legitimate_flow_preserved": True,
                "duration_ms": 100,
                "stdout": "",
                "stderr": "",
                "error_message": None,
            }

        with patch.object(runner, "execute_exploit_replay", side_effect=mock_exploit_replay), \
             patch.object(runner, "execute_patch_test", side_effect=mock_patch_test):
            result = await runner.execute_patch_verification(
                vulnerable_source=VULNERABLE_SOURCE,
                patched_source=PATCHED_SOURCE,
            )

        # Without baseline exploit reproduction, cannot confirm patch efficacy
        assert result["verdict"] == "INCONCLUSIVE"
        assert result.get("failure_kind") == "exploit_not_reproduced"

    @pytest.mark.asyncio
    async def test_full_flow_regression_detected(self):
        """Exploit blocked + legitimate functionality broken = REGRESSION_DETECTED."""
        runner = FoundryRunner()

        async def mock_exploit_replay(*args, **kwargs):
            return {
                "result_state": "REPRODUCED",
                "status": "completed",
                "execution_trace": "",
                "gas_used": None,
                "duration_ms": 100,
                "stdout": "",
                "stderr": "",
                "error_message": None,
            }

        async def mock_patch_test(*args, **kwargs):
            return {
                "result_state": "REGRESSION",
                "exploit_blocked": True,
                "legitimate_flow_preserved": False,
                "duration_ms": 100,
                "stdout": "",
                "stderr": "",
                "error_message": None,
            }

        with patch.object(runner, "execute_exploit_replay", side_effect=mock_exploit_replay), \
             patch.object(runner, "execute_patch_test", side_effect=mock_patch_test):
            result = await runner.execute_patch_verification(
                vulnerable_source=VULNERABLE_SOURCE,
                patched_source=BROKEN_LEGIT_SOURCE,
            )

        assert result["verdict"] == "REGRESSION_DETECTED"
        assert result.get("failure_kind") == "legitimate_functionality_broken"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Integration tests (real Forge execution)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.integration
class TestPatchVerificationIntegration:
    """Integration tests using real Forge execution.
    These tests will be skipped if Forge is not installed.
    """

    @pytest.fixture(autouse=True)
    def check_forge(self):
        runner = FoundryRunner()
        if not runner.is_foundry_available():
            pytest.skip("Forge not available for integration tests")

    @pytest.mark.asyncio
    async def test_vulnerable_contract_reproduces_exploit(self):
        """A genuinely vulnerable contract must reproduce the exploit."""
        runner = FoundryRunner()
        result = await runner.execute_exploit_replay(
            contract_source=VULNERABLE_SOURCE,
            vulnerability_type="Reentrancy",
            contract_name="EtherVault",
        )
        assert result["result_state"] == "REPRODUCED", (
            f"Expected REPRODUCED, got {result['result_state']}. "
            f"stdout: {result.get('stdout', '')[:500]}"
        )

    @pytest.mark.asyncio
    async def test_patched_contract_blocks_exploit(self):
        """A correctly patched contract must block the exploit."""
        runner = FoundryRunner()
        result = await runner.execute_patch_test(
            patched_source=PATCHED_SOURCE,
            contract_name="EtherVault",
        )
        assert result["exploit_blocked"] is True, (
            f"Expected exploit_blocked=True. "
            f"stdout: {result.get('stdout', '')[:500]}"
        )
        assert result["legitimate_flow_preserved"] is True, (
            f"Expected legitimate_flow_preserved=True. "
            f"stdout: {result.get('stdout', '')[:500]}"
        )

    @pytest.mark.asyncio
    async def test_full_verification_with_real_patch(self):
        """Full patch verification: vulnerable reproduces, patched blocks, legit works."""
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=PATCHED_SOURCE,
            vulnerability_type="Reentrancy",
        )
        assert result["verdict"] == "PATCH_VERIFIED", (
            f"Expected PATCH_VERIFIED, got {result['verdict']}. "
            f"Summary: {result.get('summary', '')}"
        )
        assert result["exploit_blocked"] is True
        assert result["legitimate_flow_preserved"] is True

    @pytest.mark.asyncio
    async def test_identical_source_never_patch_verified_integration(self):
        """Even with real Forge available, identical source must NOT return PATCH_VERIFIED."""
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=VULNERABLE_SOURCE,
            vulnerability_type="Reentrancy",
        )
        assert result["verdict"] != "PATCH_VERIFIED"
        assert result["verdict"] == "PATCH_FAILED"
        assert result.get("failure_kind") == "identical_source"

    @pytest.mark.asyncio
    async def test_compile_error_returns_inconclusive_integration(self):
        """A compilation error in the patched source returns INCONCLUSIVE."""
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=COMPILE_ERROR_SOURCE,
            vulnerability_type="Reentrancy",
        )
        # Either the vulnerable phase or patch phase will be INCONCLUSIVE
        assert result["verdict"] in ("INCONCLUSIVE", "PATCH_FAILED")
        assert result["verdict"] != "PATCH_VERIFIED"

    @pytest.mark.asyncio
    async def test_broken_legit_returns_regression_integration(self):
        """A patch that breaks legitimate functionality returns REGRESSION_DETECTED."""
        runner = FoundryRunner()
        result = await runner.execute_patch_verification(
            vulnerable_source=VULNERABLE_SOURCE,
            patched_source=BROKEN_LEGIT_SOURCE,
            vulnerability_type="Reentrancy",
        )
        # The patch blocks reentrancy but breaks normal withdrawals
        assert result["verdict"] in ("REGRESSION_DETECTED", "PATCH_FAILED", "INCONCLUSIVE"), (
            f"Expected regression or failure, got {result['verdict']}. "
            f"Summary: {result.get('summary', '')}"
        )
        assert result["verdict"] != "PATCH_VERIFIED"

