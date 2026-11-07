import os
import pytest
import asyncio
from app.services.slither_runner import slither_service
from app.services.solidity_compiler import solidity_compiler
from app.services.slither_normalizer import slither_normalizer
from app.services.analysis_engine import analysis_engine
from app.core.database import init_db, AsyncSessionLocal
from app.models.entities import Project, Contract, Analysis, Finding
from sqlalchemy import select

VULNERABLE_REENTRANCY_SRC = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableBank {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient");
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        balances[msg.sender] -= amount;
    }
}
"""

CEI_CORRECTED_SRC = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract CompliantBank {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient");
        balances[msg.sender] -= amount;
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
    }
}
"""

UNPROTECTED_SUICIDAL_SRC = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract DestructibleVault {
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    function kill() external {
        selfdestruct(payable(msg.sender));
    }
}
"""

CLEAN_CONTRACT_SRC = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SafeMathStorage {
    uint256 public storedData;

    function set(uint256 x) public {
        storedData = x;
    }

    function get() public view returns (uint256) {
        return storedData;
    }
}
"""

SYNTAX_ERROR_SRC = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract BrokenContract {
    function invalid() { // missing visibility and body
"""

def test_slither_availability():
    """Verifies Slither binary is available in test environment."""
    assert slither_service.is_slither_available() is True

def test_solidity_compiler_pragma_resolution():
    """Verifies pragma parsing extracts and resolves valid compiler versions."""
    p1 = solidity_compiler.extract_pragma("pragma solidity ^0.8.20;")
    assert p1 == "^0.8.20"
    v1 = solidity_compiler.resolve_version_from_pragma(p1)
    assert v1 == "0.8.20"

    p2 = solidity_compiler.extract_pragma("pragma solidity >=0.8.10 <0.9.0;")
    assert p2 is not None
    v2 = solidity_compiler.resolve_version_from_pragma(p2)
    assert v2.startswith("0.8.")

    # None pragma defaults safely
    v_none = solidity_compiler.resolve_version_from_pragma(None)
    assert v_none == "0.8.20"

def test_slither_detects_real_reentrancy():
    """Verifies Slither actually compiles and identifies genuine reentrancy."""
    result = slither_service.analyze_source(
        VULNERABLE_REENTRANCY_SRC,
        filename="VulnerableBank.sol",
        compiler_version="0.8.20"
    )

    assert result.status == "SUCCESS"
    assert result.is_genuine_slither is True
    assert len(result.findings) > 0

    reentrancy_findings = [f for f in result.findings if "reentrancy" in f.detector_id.lower()]
    assert len(reentrancy_findings) >= 1

    r_f = reentrancy_findings[0]
    assert r_f.vulnerability_category == "Reentrancy"
    assert r_f.severity in ("critical", "high")
    assert r_f.line_start is not None
    assert r_f.line_start in (13, 14, 15, 16, 17, 18)  # actual lines around withdraw and call
    assert r_f.affected_function == "withdraw"
    assert r_f.analyzer == "Slither"

def test_slither_clean_on_cei_corrected_contract():
    """Verifies Slither does NOT report reentrancy on correctly ordered CEI contracts."""
    result = slither_service.analyze_source(
        CEI_CORRECTED_SRC,
        filename="CompliantBank.sol",
        compiler_version="0.8.20"
    )

    assert result.status in ("SUCCESS", "NO_FINDINGS")
    reentrancy_findings = [f for f in result.findings if f.detector_id in ("reentrancy-eth", "reentrancy-no-eth")]
    assert len(reentrancy_findings) == 0

def test_slither_detects_suicidal_contract():
    """Verifies Slither detects unprotected selfdestruct."""
    result = slither_service.analyze_source(
        UNPROTECTED_SUICIDAL_SRC,
        filename="DestructibleVault.sol",
        compiler_version="0.8.20"
    )

    assert result.status == "SUCCESS"
    suicidal_findings = [f for f in result.findings if f.detector_id == "suicidal"]
    assert len(suicidal_findings) == 1
    assert suicidal_findings[0].vulnerability_category == "Access Control"
    assert suicidal_findings[0].severity == "critical"

def test_slither_handles_empty_source():
    """Verifies empty source returns an honest error without crashing."""
    result = slither_service.analyze_source("", filename="Empty.sol")
    assert result.status == "COMPILATION_ERROR"
    assert "empty" in result.error_message.lower()

def test_slither_handles_syntax_error():
    """Verifies compilation failures return COMPILATION_ERROR and exact diagnostic."""
    result = slither_service.analyze_source(SYNTAX_ERROR_SRC, filename="Broken.sol")
    assert result.status == "COMPILATION_ERROR"
    assert result.error_message is not None

@pytest.mark.asyncio
async def test_end_to_end_analysis_engine_execution():
    """
    Verifies that analysis_engine.execute_analysis_job executes Slither,
    persists normalized findings to the database, and marks status 'completed'.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        # Create test project
        project = Project(
            user_id="00000000-0000-0000-0000-000000000001",
            name="Slither E2E Test Project",
            description="Integration testing"
        )
        session.add(project)
        await session.flush()

        # Create test contract
        contract = Contract(
            project_id=project.id,
            user_id=project.user_id,
            contract_name="VulnerableBank",
            file_name="VulnerableBank.sol",
            storage_path="local/test/VulnerableBank.sol",
            solidity_version="0.8.20",
            source_code=VULNERABLE_REENTRANCY_SRC
        )
        session.add(contract)
        await session.flush()

        # Create test analysis
        analysis = Analysis(
            project_id=project.id,
            contract_id=contract.id,
            user_id=project.user_id,
            status="pending",
            analysis_type="quick"
        )
        session.add(analysis)
        await session.commit()
        analysis_id = analysis.id

    # Execute analysis engine job
    await analysis_engine.execute_analysis_job(analysis_id)

    # Check database persistence
    async with AsyncSessionLocal() as session:
        a_res = await session.execute(select(Analysis).where(Analysis.id == analysis_id))
        completed_analysis = a_res.scalar_one()

        assert completed_analysis.status == "completed"
        assert completed_analysis.completed_at is not None
        assert "Slither" in (completed_analysis.summary or "")

        f_res = await session.execute(select(Finding).where(Finding.analysis_id == analysis_id))
        db_findings = f_res.scalars().all()

        assert len(db_findings) > 0
        reentrancy_db = next((f for f in db_findings if f.vulnerability_type == "Reentrancy"), None)
        assert reentrancy_db is not None
        assert reentrancy_db.detector_id == "reentrancy-eth"
        assert reentrancy_db.analyzer == "Slither"
        assert reentrancy_db.line_number is not None

