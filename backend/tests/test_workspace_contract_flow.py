"""Regression coverage for the Contract Workspace request contract."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import AsyncSessionLocal
from app.main import app
from app.models.entities import Finding
from app.services.analysis_engine import analysis_engine


VULNERABLE_BANK = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
contract VulnerableBank {
    mapping(address => uint256) public balances;
    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient");
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "Transfer failed");
        balances[msg.sender] -= amount;
    }
}
"""


@pytest.mark.asyncio
async def test_workspace_upload_status_and_findings_routes(monkeypatch):
    """The frontend's upload, status, and findings URLs all resolve consistently."""

    async def no_background_analysis(_analysis_id: str) -> None:
        return None

    monkeypatch.setattr(analysis_engine, "execute_analysis_job", no_background_analysis)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        project = await client.post("/api/v1/projects", json={"name": "Workspace regression"})
        assert project.status_code == 201
        project_id = project.json()["id"]

        upload = await client.post(
            "/api/v1/contracts/upload",
            data={"project_id": project_id, "compiler_version": "0.8.20"},
            files={"file": ("VulnerableBank.sol", VULNERABLE_BANK.encode(), "text/plain")},
        )
        assert upload.status_code == 201
        contract = upload.json()
        assert contract["source_code"] == VULNERABLE_BANK
        assert contract["compiler_version"] == "0.8.20"

        analysis = await client.post(
            "/api/v1/analyses",
            json={"project_id": project_id, "contract_id": contract["id"], "analysis_type": "quick"},
        )
        assert analysis.status_code == 201
        analysis_id = analysis.json()["id"]

        status = await client.get(f"/api/v1/analyses/{analysis_id}/status")
        assert status.status_code == 200
        assert status.json()["analysis_id"] == analysis_id

        findings = await client.get(f"/api/v1/findings?analysis_id={analysis_id}")
        assert findings.status_code == 200
        assert findings.json() == []


@pytest.mark.asyncio
async def test_investigation_omits_source_context_for_out_of_range_finding_line(monkeypatch):
    """A stale line mapping must not produce an invalid source range or server error."""

    async def no_background_analysis(_analysis_id: str) -> None:
        return None

    monkeypatch.setattr(analysis_engine, "execute_analysis_job", no_background_analysis)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        project = await client.post("/api/v1/projects", json={"name": "Source mapping regression"})
        assert project.status_code == 201
        project_id = project.json()["id"]

        upload = await client.post(
            "/api/v1/contracts/upload",
            data={"project_id": project_id, "compiler_version": "0.8.20"},
            files={"file": ("VulnerableBank.sol", VULNERABLE_BANK.encode(), "text/plain")},
        )
        assert upload.status_code == 201
        contract = upload.json()

        analysis = await client.post(
            "/api/v1/analyses",
            json={"project_id": project_id, "contract_id": contract["id"], "analysis_type": "quick"},
        )
        assert analysis.status_code == 201
        analysis_id = analysis.json()["id"]

        async with AsyncSessionLocal() as session:
            finding = Finding(
                user_id='00000000-0000-0000-0000-000000000001', analysis_id=analysis_id,
                contract_id=contract["id"],
                title="Stale source mapping",
                vulnerability_type="Reentrancy",
                severity="high",
                description="The saved source is shorter than the persisted finding location.",
                file_path="VulnerableBank.sol",
                line_number=999,
                verification_status="verified",
            )
            session.add(finding)
            await session.commit()
            finding_id = finding.id

        investigation = await client.get(f"/api/v1/investigations/{finding_id}")
        assert investigation.status_code == 200
        response = investigation.json()
        assert response["finding"]["line_number"] == 999
        assert response["affected_code"] is None
