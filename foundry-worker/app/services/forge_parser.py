import json
import re
from typing import List, Optional, Tuple

def normalize_source(source: str) -> str:
    """Normalize Solidity source for identity comparison."""
    text = re.sub(r'//[^\n]*', '', source)
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
    text = re.sub(r'\s+', ' ', text).strip().lower()
    return text

def sources_are_identical(src_a: str, src_b: str) -> bool:
    """True when two Solidity sources are semantically identical (ignoring comments/whitespace)."""
    return normalize_source(src_a) == normalize_source(src_b)

class ForgeTestResult:
    """Structured result for a single Forge test function."""
    __slots__ = ("name", "status", "reason", "gas_used", "raw")

    def __init__(self, name: str, status: str, reason: str = "",
                 gas_used: Optional[int] = None, raw: str = ""):
        self.name = name            # e.g. "test_reentrancy_fails_on_patched()"
        self.status = status        # "pass" | "fail" | "error" | "skip"
        self.reason = reason        # revert/assertion reason if available
        self.gas_used = gas_used
        self.raw = raw              # original line from Forge output

    @property
    def passed(self) -> bool:
        return self.status == "pass"

    @property
    def failed(self) -> bool:
        return self.status in ("fail", "error")

def parse_forge_json(json_str: str) -> Optional[List[ForgeTestResult]]:
    """Parse `forge test --json` structured output into per-test results."""
    try:
        data = json.loads(json_str)
    except (json.JSONDecodeError, ValueError):
        return None

    if not isinstance(data, dict):
        return None

    results: List[ForgeTestResult] = []
    for contract_key, contract_data in data.items():
        if not isinstance(contract_data, dict):
            continue
        test_results = contract_data.get("test_results", {})
        if not isinstance(test_results, dict):
            continue
        for fn_name, test_info in test_results.items():
            if not isinstance(test_info, dict):
                continue
            raw_status = str(test_info.get("status", "")).lower()
            if raw_status == "success":
                status = "pass"
            elif raw_status in ("failure", "revert"):
                status = "fail"
            else:
                status = raw_status or "error"

            reason = ""
            decoded = test_info.get("decoded_logs", [])
            if isinstance(decoded, list):
                reason = " ".join(str(l) for l in decoded)
            if test_info.get("reason"):
                reason = str(test_info["reason"]) + (" " + reason if reason else "")

            gas = test_info.get("gas_used")
            gas_int = int(gas) if gas is not None else None

            results.append(ForgeTestResult(
                name=fn_name if fn_name.endswith("()") else fn_name + "()",
                status=status,
                reason=reason.strip(),
                gas_used=gas_int,
            ))

    return results if results else None

def parse_forge_stdout(stdout: str) -> List[ForgeTestResult]:
    """Fallback plaintext parser for Forge test output lines."""
    results: List[ForgeTestResult] = []
    pattern = re.compile(
        r'\[(PASS|FAIL)(?:[.:]?\s*(.*?))?\]\s+'
        r'(\S+\(\))'
        r'(?:\s*\(gas:\s*(\d+)\))?'
    )
    for line in stdout.splitlines():
        m = pattern.search(line)
        if m:
            verdict = m.group(1).lower()
            reason = (m.group(2) or "").strip()
            fn_name = m.group(3)
            gas = int(m.group(4)) if m.group(4) else None
            results.append(ForgeTestResult(
                name=fn_name,
                status=verdict,
                reason=reason,
                gas_used=gas,
                raw=line.strip(),
            ))
    return results

def find_test_by_name(results: List[ForgeTestResult], name: str) -> Optional[ForgeTestResult]:
    """Find a specific test result by function name (exact match)."""
    canonical = name if name.endswith("()") else name + "()"
    for r in results:
        if r.name == canonical:
            return r
    return None

def detect_setup_failure(stdout: str, stderr: str) -> bool:
    """Detect whether Forge output indicates a setUp() failure."""
    combined = (stdout + "\n" + stderr).lower()
    if "setup failed" in combined:
        return True
    if "[fail: setup" in combined or "[fail. reason: setup" in combined:
        return True
    setup_fail_pattern = re.compile(r'\[FAIL[.:].*?\]\s+setUp\(\)', re.IGNORECASE)
    if setup_fail_pattern.search(stdout):
        return True
    if "setup()" in combined and ("revert" in combined or "evmcreaterror" in combined):
        actual_test_pattern = re.compile(r'\[(PASS|FAIL)[.:].*?\]\s+test\w*\(', re.IGNORECASE)
        if not actual_test_pattern.search(stdout):
            return True
    return False

def extract_gas_used(stdout: str) -> Optional[int]:
    match = re.search(r"\(gas:\s*(\d+)\)", stdout)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            pass
    return None

def find_primary_contract_name(source_code: str, fallback_name: str) -> str:
    """Extract primary contract name prioritizing submitted fallback."""
    clean_fallback = fallback_name.replace(".sol", "").strip() if fallback_name else ""
    matches = re.findall(r'(?<!abstract\s)\bcontract\s+([A-Za-z0-9_]+)', source_code)
    if not matches:
        matches = re.findall(r'\bcontract\s+([A-Za-z0-9_]+)', source_code)

    if clean_fallback:
        if clean_fallback in matches:
            return clean_fallback
        for m in matches:
            if m.lower() == clean_fallback.lower():
                return m

    if matches:
        return matches[0]

    return clean_fallback or "TargetContract"

def detect_contract_interfaces(contract_source: str, contract_name: str) -> Tuple[str, str, str]:
    """Infers deposit, withdraw, and reenter call signatures from Solidity source."""
    src = contract_source or ""
    # Deposit
    if re.search(r'function\s+deposit\s*\(\s*uint256', src):
        deposit_call = 'abi.encodeWithSignature("deposit(uint256)", msg.value)'
    elif re.search(r'function\s+depositFunds\s*\(\s*\)', src):
        deposit_call = 'abi.encodeWithSignature("depositFunds()")'
    elif re.search(r'function\s+deposit\s*\(\s*\)', src):
        deposit_call = 'abi.encodeWithSignature("deposit()")'
    elif re.search(r'receive\s*\(\s*\)\s*external\s*payable', src) and not re.search(r'function\s+deposit', src):
        deposit_call = '""'
    else:
        deposit_call = 'abi.encodeWithSignature("deposit()")'

    # Withdraw
    if re.search(r'function\s+withdraw\s*\(\s*uint256', src):
        withdraw_call = 'abi.encodeWithSignature("withdraw(uint256)", amountToWithdraw)'
        reenter_call = 'abi.encodeWithSignature("withdraw(uint256)", amountToWithdraw)'
    elif re.search(r'function\s+withdraw\s*\(\s*\)', src):
        withdraw_call = 'abi.encodeWithSignature("withdraw()")'
        reenter_call = 'abi.encodeWithSignature("withdraw()")'
    elif re.search(r'function\s+withdrawAll\s*\(\s*\)', src):
        withdraw_call = 'abi.encodeWithSignature("withdrawAll()")'
        reenter_call = 'abi.encodeWithSignature("withdrawAll()")'
    elif re.search(r'function\s+withdrawBalance\s*\(\s*\)', src):
        withdraw_call = 'abi.encodeWithSignature("withdrawBalance()")'
        reenter_call = 'abi.encodeWithSignature("withdrawBalance()")'
    elif re.search(r'function\s+withdrawFunds\s*\(\s*uint256', src):
        withdraw_call = 'abi.encodeWithSignature("withdrawFunds(uint256)", amountToWithdraw)'
        reenter_call = 'abi.encodeWithSignature("withdrawFunds(uint256)", amountToWithdraw)'
    elif re.search(r'function\s+withdrawFunds\s*\(\s*\)', src):
        withdraw_call = 'abi.encodeWithSignature("withdrawFunds()")'
        reenter_call = 'abi.encodeWithSignature("withdrawFunds()")'
    else:
        withdraw_call = 'abi.encodeWithSignature("withdraw(uint256)", amountToWithdraw)'
        reenter_call = 'abi.encodeWithSignature("withdraw(uint256)", amountToWithdraw)'

    return deposit_call, withdraw_call, reenter_call

