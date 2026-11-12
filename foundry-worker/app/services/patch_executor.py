import os
import time
from typing import Any, Dict, Optional
from app.core.config import settings, resolve_binary
from app.core.sandbox import ephemeral_workspace, generate_sandboxed_foundry_toml, execute_subcommand
from app.services.solc_resolver import resolve_solc_bin
from app.services.forge_parser import (
    sources_are_identical,
    find_primary_contract_name,
    detect_setup_failure,
    extract_gas_used,
    parse_forge_json,
    parse_forge_stdout,
    find_test_by_name,
)
from app.services.replay_executor import execute_replay

def generate_patch_verification_harness(contract_name: str, compiler_version: str) -> str:
    ver = compiler_version.replace("v", "").strip() or "0.8.20"
    return f"""// SPDX-License-Identifier: MIT
pragma solidity ^{ver};

import "../src/{contract_name}.sol";

interface Vm {{
    function deal(address who, uint256 newBalance) external;
    function prank(address sender) external;
}}

contract PatchedAttacker {{
    address public target;
    uint256 public attackCount;

    constructor(address _target) {{
        target = _target;
    }}

    function executeAttack() external payable {{
        (bool s1, ) = target.call{{value: msg.value}}(abi.encodeWithSignature("deposit()"));
        require(s1, "Deposit failed");

        (bool s2, ) = target.call(abi.encodeWithSignature("withdraw(uint256)", msg.value));
        if (!s2) {{
            (s2, ) = target.call(abi.encodeWithSignature("withdraw()"));
        }}
    }}

    receive() external payable {{
        if (attackCount < 1 && address(target).balance >= msg.value) {{
            attackCount++;
            (bool s, ) = target.call(abi.encodeWithSignature("withdraw(uint256)", msg.value));
            if (!s) {{
                (s, ) = target.call(abi.encodeWithSignature("withdraw()"));
            }}
        }}
    }}
}}

contract PatchVerificationTest {{
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    {contract_name} target;
    PatchedAttacker attacker;

    function setUp() public {{
        target = new {contract_name}();
        attacker = new PatchedAttacker(address(target));

        vm.deal(address(this), 20 ether);
        (bool s, ) = address(target).call{{value: 10 ether}}(abi.encodeWithSignature("deposit()"));
        if (!s) {{
            payable(address(target)).transfer(10 ether);
        }}
    }}

    function test_reentrancy_fails_on_patched() public {{
        vm.deal(address(attacker), 1 ether);
        vm.prank(address(attacker));
        try attacker.executeAttack{{value: 1 ether}}() {{
            require(address(attacker).balance <= 1 ether, "Attack drained funds from patched contract");
        }} catch {{
        }}
    }}

    function test_legitimate_withdrawal_on_patched() public {{
        address user = address(0xCAFE);
        vm.deal(user, 2 ether);

        vm.prank(user);
        (bool s1, ) = address(target).call{{value: 2 ether}}(abi.encodeWithSignature("deposit()"));
        require(s1, "User deposit failed");

        vm.prank(user);
        (bool s2, ) = address(target).call(abi.encodeWithSignature("withdraw(uint256)", 2 ether));
        if (!s2) {{
            (s2, ) = address(target).call(abi.encodeWithSignature("withdraw()"));
        }}
        require(s2, "User withdraw failed on patched contract");
    }}
}}
"""

async def execute_patch_test(
    patched_source: str,
    contract_name: str = "CorrectedVault",
    compiler_version: str = "0.8.20",
    timeout_seconds: int = 30,
) -> Dict[str, Any]:
    start_time = time.time()
    forge_bin = resolve_binary("forge", settings.FORGE_BIN_PATH)
    if not forge_bin:
        return {
            "result_state": "INCONCLUSIVE",
            "status": "failed",
            "execution_trace": "Foundry (forge) binary is unavailable.",
            "exploit_blocked": False,
            "legitimate_flow_preserved": False,
            "error_message": "Foundry (forge) binary is unavailable.",
            "failure_kind": "forge_unavailable",
            "duration_ms": 0,
            "stdout": "",
            "stderr": "Forge executable not found on remote worker.",
        }

    clean_name = find_primary_contract_name(patched_source, contract_name)
    solc_bin = resolve_solc_bin(compiler_version)

    with ephemeral_workspace(prefix="patch_eval_") as tmpdir:
        src_path = os.path.join(tmpdir, "src", f"{clean_name}.sol")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(patched_source)

        foundry_toml = generate_sandboxed_foundry_toml(solc_bin)
        with open(os.path.join(tmpdir, "foundry.toml"), "w", encoding="utf-8") as f:
            f.write(foundry_toml)

        harness = generate_patch_verification_harness(clean_name, compiler_version)
        test_path = os.path.join(tmpdir, "test", "PatchVerification.t.sol")
        with open(test_path, "w", encoding="utf-8") as f:
            f.write(harness)

        env = os.environ.copy()
        if solc_bin:
            env["PATH"] = os.path.dirname(solc_bin) + os.pathsep + env.get("PATH", "")

        cmd = [forge_bin, "test", "-vvv", "--json"]
        if solc_bin:
            cmd.extend(["--use", solc_bin.replace(os.sep, "/")])

        returncode, stdout, stderr, timed_out = execute_subcommand(
            cmd=cmd,
            cwd=tmpdir,
            timeout_seconds=timeout_seconds,
            env=env,
        )

        duration_ms = int((time.time() - start_time) * 1000)

        if timed_out:
            return {
                "result_state": "INCONCLUSIVE",
                "status": "failed",
                "execution_trace": stdout or stderr or "Patch test execution timed out.",
                "exploit_blocked": False,
                "legitimate_flow_preserved": False,
                "duration_ms": duration_ms,
                "stdout": stdout,
                "stderr": "TimeoutExpired",
                "error_message": "Patch test execution timed out.",
                "failure_kind": "timeout",
            }

        if detect_setup_failure(stdout, stderr):
            return {
                "result_state": "INCONCLUSIVE",
                "status": "failed",
                "execution_trace": stdout or stderr,
                "exploit_blocked": False,
                "legitimate_flow_preserved": False,
                "duration_ms": duration_ms,
                "stdout": stdout,
                "stderr": stderr,
                "error_message": "Test setUp() failed — cannot determine patch efficacy.",
                "failure_kind": "setup_failure",
            }

        test_results = parse_forge_json(stdout)
        if test_results is None:
            # Fallback to verbose text run if json parse was empty
            cmd_fallback = [forge_bin, "test", "-vvv"]
            if solc_bin:
                cmd_fallback.extend(["--use", solc_bin.replace(os.sep, "/")])
            ret_fb, stdout_fb, stderr_fb, _ = execute_subcommand(
                cmd=cmd_fallback,
                cwd=tmpdir,
                timeout_seconds=timeout_seconds,
                env=env,
            )
            stdout = stdout_fb
            stderr = stderr_fb
            returncode = ret_fb
            test_results = parse_forge_stdout(stdout)

        if not test_results and returncode != 0:
            is_compile_error = (
                "compiler" in stderr.lower()
                or "error" in stderr.lower()
                or "solc" in stderr.lower()
                or returncode != 0
            )
            return {
                "result_state": "INCONCLUSIVE",
                "status": "failed",
                "execution_trace": stdout or stderr,
                "exploit_blocked": False,
                "legitimate_flow_preserved": False,
                "duration_ms": duration_ms,
                "stdout": stdout,
                "stderr": stderr,
                "error_message": f"Patch compilation/execution failed: {stderr[:300] or stdout[:300]}",
                "failure_kind": "compilation_error" if is_compile_error else "no_test_results",
            }

        attack_test = find_test_by_name(test_results, "test_reentrancy_fails_on_patched()")
        legit_test = find_test_by_name(test_results, "test_legitimate_withdrawal_on_patched()")

        attack_blocked = bool(attack_test and attack_test.passed)
        legit_passed = bool(legit_test and legit_test.passed)
        gas_used = extract_gas_used(stdout)

        if attack_test is None or legit_test is None:
            result_state = "INCONCLUSIVE"
            failure_kind = "missing_required_tests"
        elif attack_blocked and legit_passed:
            result_state = "NOT_REPRODUCED"
            failure_kind = None
        elif attack_blocked and not legit_passed:
            result_state = "REGRESSION"
            failure_kind = "legitimate_functionality_broken"
        elif not attack_blocked:
            result_state = "REPRODUCED"
            failure_kind = "exploit_not_blocked"
        else:
            result_state = "INCONCLUSIVE"
            failure_kind = "ambiguous_results"

        return {
            "result_state": result_state,
            "status": "completed" if result_state in ("REPRODUCED", "NOT_REPRODUCED", "REGRESSION") else "failed",
            "execution_trace": stdout or stderr,
            "exploit_blocked": attack_blocked,
            "legitimate_flow_preserved": legit_passed,
            "duration_ms": duration_ms,
            "gas_used": gas_used,
            "stdout": stdout,
            "stderr": stderr,
            "error_message": None if result_state not in ("INCONCLUSIVE",) else "Required tests inconclusive.",
            "failure_kind": failure_kind,
        }

async def execute_patch_verification(
    vulnerable_source: str,
    patched_source: str,
    vulnerability_type: str = "reentrancy",
    contract_name: str = "TargetContract",
    compiler_version: str = "0.8.20",
    timeout_seconds: int = 30,
) -> Dict[str, Any]:
    """
    Executes comparative patch verification against vulnerable and patched sources.
    Includes identity guard against no-op patches.
    """
    start_time = time.time()

    # Identity Guard
    if sources_are_identical(vulnerable_source, patched_source):
        return {
            "verdict": "PATCH_FAILED",
            "exploit_blocked": False,
            "legitimate_flow_preserved": False,
            "failure_kind": "identical_source",
            "summary": (
                "Patch rejected: the patched contract is identical to the vulnerable "
                "contract (ignoring whitespace/comments). A no-op patch cannot fix a vulnerability."
            ),
            "vulnerable_run": {
                "result_state": "SKIPPED",
                "error_message": "Skipped — patch is identical to vulnerable source.",
            },
            "patched_run": {
                "result_state": "SKIPPED",
                "error_message": "Skipped — patch is identical to vulnerable source.",
            },
            "gas_used": None,
            "duration_ms": int((time.time() - start_time) * 1000),
            "error_message": "Identical source submitted.",
        }

    vuln_name = find_primary_contract_name(vulnerable_source, contract_name)
    patched_name = find_primary_contract_name(patched_source, contract_name)

    vuln_res = await execute_replay(
        contract_source=vulnerable_source,
        vulnerability_type=vulnerability_type,
        contract_name=vuln_name,
        compiler_version=compiler_version,
        timeout_seconds=timeout_seconds,
    )

    patch_res = await execute_patch_test(
        patched_source=patched_source,
        contract_name=patched_name,
        compiler_version=compiler_version,
        timeout_seconds=timeout_seconds,
    )

    vuln_reproduced = vuln_res.get("result_state") == "REPRODUCED"
    patch_blocked = patch_res.get("exploit_blocked", False)
    legit_preserved = patch_res.get("legitimate_flow_preserved", False)

    if vuln_res.get("result_state") == "INCONCLUSIVE" or patch_res.get("result_state") == "INCONCLUSIVE":
        verdict = "INCONCLUSIVE"
        failure_kind = patch_res.get("failure_kind") or vuln_res.get("failure_kind") or "inconclusive_run"
        summary = (
            f"Patch verification inconclusive: "
            f"Vulnerable run: {vuln_res.get('result_state')} ({vuln_res.get('error_message') or 'no error'}), "
            f"Patched run: {patch_res.get('result_state')} ({patch_res.get('error_message') or 'no error'})."
        )
    elif not vuln_reproduced:
        verdict = "INCONCLUSIVE"
        failure_kind = "exploit_not_reproduced"
        summary = (
            f"Cannot verify patch: the exploit could not be reproduced on the "
            f"vulnerable contract (result: {vuln_res.get('result_state')}). "
            f"Without a baseline exploit, patch efficacy cannot be confirmed."
        )
    elif vuln_reproduced and patch_blocked and legit_preserved:
        verdict = "PATCH_VERIFIED"
        failure_kind = None
        summary = (
            "Verified: The patched implementation successfully neutralizes reentrancy via "
            "Checks-Effects-Interactions / synchronization mutex. Legitimate user withdrawals continue to function correctly."
        )
    elif vuln_reproduced and patch_blocked and not legit_preserved:
        verdict = "REGRESSION_DETECTED"
        failure_kind = "legitimate_functionality_broken"
        summary = (
            "Regression detected: The exploit was blocked on the patched contract, but "
            "legitimate withdrawal functionality failed. The patch breaks normal operations."
        )
    elif not patch_blocked:
        verdict = "PATCH_FAILED"
        failure_kind = "exploit_not_blocked"
        summary = (
            "Patch Ineffective: The exploit vector was still successfully executed against the patched contract. "
            "State or synchronization vulnerability remains active."
        )
    else:
        verdict = "INCONCLUSIVE"
        failure_kind = "ambiguous_results"
        summary = f"Patch verification result: Vulnerable={vuln_res.get('result_state')}, PatchedBlocked={patch_blocked}, LegitPreserved={legit_preserved}."

    total_duration = int((time.time() - start_time) * 1000)

    result = {
        "verdict": verdict,
        "exploit_blocked": patch_blocked,
        "legitimate_flow_preserved": legit_preserved,
        "summary": summary,
        "vulnerable_run": vuln_res,
        "patched_run": patch_res,
        "gas_used": patch_res.get("gas_used"),
        "duration_ms": total_duration,
        "error_message": patch_res.get("error_message") or vuln_res.get("error_message"),
        "failure_kind": failure_kind,
    }
    return result

