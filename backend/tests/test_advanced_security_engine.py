"""
Comprehensive Verification Suite for ExploitReplay Advanced Smart Contract Security Intelligence Engine
Verifies multi-layer compiler/AST parsing, CFG sequencing, taint propagation,
positive and negative fixture coverage for all detector families, risk scoring, and orchestrator execution.
"""

import os
import pytest
from app.services.security_engine.compiler_ast import SolidityCompilerASTEngine
from app.services.security_engine.cfg_engine import ControlFlowGraphEngine
from app.services.security_engine.taint_engine import DataFlowTaintEngine
from app.services.security_engine.detector_registry import DetectorRegistry
from app.services.security_engine.risk_scorer import EvidenceRiskScorer
from app.services.security_engine.attack_path_synthesizer import AttackPathSynthesizer
from app.services.security_engine.orchestrator import SecurityAnalysisOrchestrator

# Ensure all detectors are imported and registered
from app.services.security_engine import detectors

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures", "security_engine")

def read_fixture(filename: str) -> str:
    path = os.path.join(FIXTURES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def test_ast_engine_multi_file_parsing():
    vuln_code = read_fixture("VulnerableReentrancy.sol")
    units = SolidityCompilerASTEngine.analyze_source_units([
        {"file_name": "VulnerableReentrancy.sol", "source_code": vuln_code}
    ])
    assert "VulnerableReentrancy.sol" in units
    unit = units["VulnerableReentrancy.sol"]
    assert "VulnerableReentrancy" in unit.contracts
    contract = unit.contracts["VulnerableReentrancy"]
    assert "balances" in contract.state_variables
    assert "withdraw" in contract.functions
    assert "getVirtualPrice" in contract.functions
    withdraw_func = contract.functions["withdraw"]
    assert len(withdraw_func.external_calls) > 0
    assert len(withdraw_func.state_writes) > 0

def test_cfg_engine_sequence_detection():
    vuln_code = read_fixture("VulnerableReentrancy.sol")
    cfg = ControlFlowGraphEngine.build_cfg_for_function(
        func_name="withdraw",
        contract_name="VulnerableReentrancy",
        body_source=vuln_code,
        base_line=1,
        state_variable_names={"balances"}
    )
    assert cfg.has_external_call is True
    assert cfg.has_state_write_after_call is True
    assert len(cfg.violating_writes) > 0

def test_taint_engine_propagation():
    vuln_code = read_fixture("VulnerableCalls.sol")
    flows = DataFlowTaintEngine.analyze_function_taint(
        func_name="executePayload",
        parameters=["implementation", "data"],
        body_source=vuln_code,
        base_line=1,
        state_variables=set()
    )
    assert len(flows) > 0
    assert any(f.sink.kind == "DELEGATECALL" for f in flows)

def test_reentrancy_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableReentrancy.sol")
    sec_code = read_fixture("SecureReentrancy.sol")

    # Positive detection
    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableReentrancy.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    reentrancy_ids = {f.detector_id for f in vuln_findings}
    assert "reentrancy_cei_violation" in reentrancy_ids
    assert "read_only_reentrancy" in reentrancy_ids

    # Negative non-detection
    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureReentrancy.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_reentrancy = [f for f in sec_findings if f.category == "reentrancy"]
    assert len(sec_reentrancy) == 0

def test_access_control_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableAccessControl.sol")
    sec_code = read_fixture("SecureAccessControl.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableAccessControl.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    ac_ids = {f.detector_id for f in vuln_findings}
    assert "unprotected_privileged_function" in ac_ids
    assert "tx_origin_authorization" in ac_ids
    assert "unprotected_initializer" in ac_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureAccessControl.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_ac = [f for f in sec_findings if f.category == "access_control"]
    assert len(sec_ac) == 0

def test_numeric_safety_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableNumeric.sol")
    sec_code = read_fixture("SecureNumeric.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableNumeric.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    num_ids = {f.detector_id for f in vuln_findings}
    assert "division_by_zero" in num_ids
    assert "precision_loss_division_before_multiplication" in num_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureNumeric.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_num = [f for f in sec_findings if f.category == "numeric_safety"]
    assert len(sec_num) == 0

def test_low_level_calls_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableCalls.sol")
    sec_code = read_fixture("SecureCalls.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableCalls.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    call_ids = {f.detector_id for f in vuln_findings}
    assert "unchecked_low_level_call" in call_ids
    assert "arbitrary_delegatecall" in call_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureCalls.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_calls = [f for f in sec_findings if f.category == "external_calls"]
    assert len(sec_calls) == 0

def test_oracle_manipulation_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableOracle.sol")
    sec_code = read_fixture("SecureOracle.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableOracle.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    oracle_ids = {f.detector_id for f in vuln_findings}
    assert "stale_oracle_data" in oracle_ids
    assert "spot_price_manipulation" in oracle_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureOracle.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_oracle = [f for f in sec_findings if f.category == "oracle"]
    assert len(sec_oracle) == 0

def test_denial_of_service_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableDoS.sol")
    sec_code = read_fixture("SecureDoS.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableDoS.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    dos_ids = {f.detector_id for f in vuln_findings}
    assert "push_payment_dos" in dos_ids
    assert "unbounded_loop_gas_limit" in dos_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureDoS.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_dos = [f for f in sec_findings if f.category == "dos"]
    assert len(sec_dos) == 0

def test_defi_and_token_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableDeFiToken.sol")
    sec_code = read_fixture("SecureDeFiToken.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableDeFiToken.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    defi_ids = {f.detector_id for f in vuln_findings}
    assert "missing_slippage_protection" in defi_ids
    assert "fee_on_transfer_accounting" in defi_ids
    assert "unchecked_erc20_transfer" in defi_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureDeFiToken.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_defi = [f for f in sec_findings if f.category in {"defi", "token"}]
    assert len(sec_defi) == 0

def test_signature_detectors_positive_and_negative():
    vuln_code = read_fixture("VulnerableSignature.sol")
    sec_code = read_fixture("SecureSignature.sol")

    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableSignature.sol", "source_code": vuln_code}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    sig_ids = {f.detector_id for f in vuln_findings}
    assert "signature_replay_missing_nonce" in sig_ids
    assert "unchecked_ecrecover_zero" in sig_ids

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureSignature.sol", "source_code": sec_code}])
    sec_findings = DetectorRegistry.run_all(sec_units)
    sec_sig = [f for f in sec_findings if f.category == "cryptography"]
    assert len(sec_sig) == 0

def test_upgradeability_and_protocol_detectors_positive_and_negative():
    vuln_p = read_fixture("VulnerableProxy.sol")
    sec_p = read_fixture("SecureProxy.sol")
    vuln_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableProxy.sol", "source_code": vuln_p}])
    vuln_findings = DetectorRegistry.run_all(vuln_units)
    assert any(f.detector_id == "missing_storage_gap" for f in vuln_findings)

    sec_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureProxy.sol", "source_code": sec_p}])
    assert not any(f.detector_id == "missing_storage_gap" for f in DetectorRegistry.run_all(sec_units))

    vuln_proto = read_fixture("VulnerableProtocol.sol")
    sec_proto = read_fixture("SecureProtocol.sol")
    vuln_proto_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "VulnerableProtocol.sol", "source_code": vuln_proto}])
    proto_findings = DetectorRegistry.run_all(vuln_proto_units)
    proto_ids = {f.detector_id for f in proto_findings}
    assert "weak_randomness" in proto_ids
    assert "missing_zero_address_validation" in proto_ids

    sec_proto_units = SolidityCompilerASTEngine.analyze_source_units([{"file_name": "SecureProtocol.sol", "source_code": sec_proto}])
    sec_proto_findings = DetectorRegistry.run_all(sec_proto_units)
    assert not any(f.category == "solidity_specific" for f in sec_proto_findings)

def test_risk_scorer_dimensions():
    score = EvidenceRiskScorer.calculate_risk(
        severity="critical",
        confidence=0.95,
        exploitability=0.85,
        reachability=0.9,
        economic_impact="critical",
        is_dynamically_reproduced=True
    )
    assert score.overall_score >= 80.0
    assert score.risk_level == "CRITICAL"
    assert "Severity factor" in score.rationale

def test_orchestrator_full_pipeline():
    vuln_code = read_fixture("VulnerableReentrancy.sol")
    result = SecurityAnalysisOrchestrator.execute_analysis([
        {"file_name": "contracts/VulnerableReentrancy.sol", "relative_path": "contracts/VulnerableReentrancy.sol", "source_code": vuln_code}
    ])
    assert result.status == "COMPLETED"
    assert result.total_findings > 0
    assert len(result.pipeline_stages) >= 6
    assert len(result.attack_paths) > 0
    assert len(result.graph["nodes"]) > 0
    stage_names = [s["stage_name"] for s in result.pipeline_stages]
    assert "compiler_ast" in stage_names
    assert "custom_detectors" in stage_names
    assert "control_flow_taint" in stage_names
