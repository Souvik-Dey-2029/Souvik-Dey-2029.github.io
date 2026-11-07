import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db

SAMPLE_VULNERABLE_CONTRACT = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract EtherVault {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        // Low level call before updating state (Reentrancy vector)
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");

        balances[msg.sender] -= amount;
    }
}
"""

@pytest.mark.asyncio
async def test_health_endpoint():
    """
    Verifies that the /api/v1/health endpoint returns status 200 and healthy.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data

@pytest.mark.asyncio
async def test_full_analysis_workflow():
    """
    End-to-end verification: project creation, contract upload, security analysis execution,
    findings generation, and investigation report retrieval.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create project
        create_res = await ac.post("/api/v1/projects", json={
            "name": "DeFi Protocol Audit",
            "description": "Smart contract security test"
        })
        assert create_res.status_code == 201
        project_id = create_res.json()["id"]

        # 2. Upload contract
        files = {
            "file": ("EtherVault.sol", SAMPLE_VULNERABLE_CONTRACT.encode("utf-8"), "text/plain")
        }
        data = {
            "project_id": project_id,
            "compiler_version": "0.8.20"
        }
        upload_res = await ac.post("/api/v1/contracts/upload", data=data, files=files)
        assert upload_res.status_code == 201
        contract_id = upload_res.json()["id"]

        # 3. Create analysis
        analysis_res = await ac.post("/api/v1/analyses", json={
            "project_id": project_id,
            "contract_id": contract_id,
            "analysis_type": "quick"
        })
        assert analysis_res.status_code == 201
        analysis_id = analysis_res.json()["id"]

        # 4. Wait briefly for background execution
        await asyncio.sleep(1.2)

        # 5. Check findings
        findings_res = await ac.get(f"/api/v1/findings?analysis_id={analysis_id}")
        assert findings_res.status_code == 200
        findings = findings_res.json()
        assert len(findings) > 0

        # Verify reentrancy finding exists
        reentrancy = next((f for f in findings if f["vulnerability_type"] == "Reentrancy"), None)
        assert reentrancy is not None
        assert reentrancy["line_number"] in (17, 21, 15)

        # 6. Retrieve investigation for finding
        finding_id = reentrancy["id"]
        inv_res = await ac.get(f"/api/v1/investigations/{finding_id}")
        assert inv_res.status_code == 200
        investigation = inv_res.json()
        assert "affected_code" in investigation
        assert len(investigation["historical_evidence"]) > 0

        # 7. Get report
        report_res = await ac.get(f"/api/v1/reports/{analysis_id}")
        assert report_res.status_code == 200
        report = report_res.json()
        assert report["project_name"] == "DeFi Protocol Audit"
        assert report["total_findings"] >= 1
        assert "Detected" in report["summary"]

CLEAN_SECURE_CONTRACT = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SafeMathVault {
    mapping(address => uint256) public balances;

    function deposit(uint256 amount) external {
        balances[msg.sender] += amount;
    }

    function getBalance(address account) external view returns (uint256) {
        return balances[account];
    }
}
"""

@pytest.mark.asyncio
async def test_clean_contract_zero_findings_analysis_outcome():
    """
    Regression test:
    When no vulnerabilities are detected:
    1. Zero security findings are created (len(findings) == 0).
    2. No misleading 'Base Security Posture Verified' finding is created.
    3. Outcome is represented on analysis.summary with neutral message:
       'No supported vulnerabilities detected by the current analysis.'
    4. A disclaimer is included stating that this does not prove the contract is secure.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create project
        create_res = await ac.post("/api/v1/projects", json={
            "name": "Clean Contract Audit",
            "description": "Smart contract with no supported vulnerabilities"
        })
        assert create_res.status_code == 201
        project_id = create_res.json()["id"]

        # 2. Upload clean contract
        files = {
            "file": ("SafeMathVault.sol", CLEAN_SECURE_CONTRACT.encode("utf-8"), "text/plain")
        }
        data = {
            "project_id": project_id,
            "compiler_version": "0.8.20"
        }
        upload_res = await ac.post("/api/v1/contracts/upload", data=data, files=files)
        assert upload_res.status_code == 201
        contract_id = upload_res.json()["id"]

        # 3. Create analysis
        analysis_res = await ac.post("/api/v1/analyses", json={
            "project_id": project_id,
            "contract_id": contract_id,
            "analysis_type": "quick"
        })
        assert analysis_res.status_code == 201
        analysis_id = analysis_res.json()["id"]

        # 4. Wait for background execution
        await asyncio.sleep(1.2)

        # 5. Check findings - must be exactly 0, no dummy 'Base Security Posture Verified' finding
        findings_res = await ac.get(f"/api/v1/findings?analysis_id={analysis_id}")
        assert findings_res.status_code == 200
        findings = findings_res.json()
        assert len(findings) == 0
        assert not any(f["title"] == "Base Security Posture Verified" for f in findings)

        # 6. Check report summary and disclaimers
        report_res = await ac.get(f"/api/v1/reports/{analysis_id}")
        assert report_res.status_code == 200
        report = report_res.json()
        assert report["total_findings"] == 0
        assert report["summary"] is not None
        assert "No supported vulnerabilities detected by the current analysis." in report["summary"]
        assert "does not prove the contract is secure" in report["summary"]

        # 7. Check report markdown download includes neutral message and disclaimer
        md_res = await ac.get(f"/api/v1/reports/{analysis_id}/markdown")
        assert md_res.status_code == 200
        md_text = md_res.text
        assert "No supported vulnerabilities detected by the current analysis." in md_text
        assert "does not prove the contract is secure" in md_text

