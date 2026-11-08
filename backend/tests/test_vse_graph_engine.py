import pytest
import io
import zipfile
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db

DEMO_VAULT_SOL = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./interfaces/IVault.sol";

contract Vault is IVault {
    mapping(address => uint256) public balances;
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw() external {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "No balance");

        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");

        balances[msg.sender] = 0;
    }

    function setOwner(address newOwner) external {
        owner = newOwner;
    }
}
"""

DEMO_INTERFACE_SOL = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IVault {
    function deposit() external payable;
    function withdraw() external;
}
"""

@pytest.mark.asyncio
async def test_visual_security_explorer_e2e_pipeline():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create Project
        res = await ac.post("/api/v1/visual-analysis/projects", json={
            "name": "DeFi Vault Multi-File",
            "description": "Integration test for Visual Security Explorer"
        })
        assert res.status_code == 201
        project_id = res.json()["id"]

        # 2. Upload ZIP with Vault.sol & IVault.sol
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            zf.writestr("contracts/Vault.sol", DEMO_VAULT_SOL)
            zf.writestr("contracts/interfaces/IVault.sol", DEMO_INTERFACE_SOL)
        zip_buffer.seek(0)

        upload_res = await ac.post(
            f"/api/v1/visual-analysis/projects/{project_id}/upload-zip",
            files={"file": ("vault_project.zip", zip_buffer.getvalue(), "application/zip")}
        )
        assert upload_res.status_code == 200
        assert upload_res.json()["files_count"] == 2

        # 3. Trigger Analysis
        analyze_res = await ac.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        assert analyze_res.status_code == 200
        analysis_data = analyze_res.json()
        assert analysis_data["status"] == "completed"
        assert analysis_data["total_nodes"] > 0
        assert analysis_data["total_edges"] > 0
        assert analysis_data["total_findings"] > 0

        # 4. Fetch Graph
        graph_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/graph")
        assert graph_res.status_code == 200
        graph = graph_res.json()
        node_labels = [n["label"] for n in graph["nodes"]]
        assert "Vault" in node_labels
        assert "IVault" in node_labels
        assert any("withdraw()" in l for l in node_labels)

        # Verify edges (inheritance, containment, state writes, reads, targets)
        edge_types = [e["type"] for e in graph["edges"]]
        assert "INHERITS" in edge_types or "IMPORTS" in edge_types
        assert "CONTAINS" in edge_types
        assert "WRITES" in edge_types
        assert "READS" in edge_types
        assert "TARGETS" in edge_types

        # 5. Fetch Attack Paths
        ap_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/attack-paths")
        assert ap_res.status_code == 200
        attack_paths = ap_res.json()
        assert len(attack_paths) > 0
        assert attack_paths[0].get("evidence_classification") == "STATIC_INFERRED"
        reentrancy_paths = [ap for ap in attack_paths if ap["attack_type"] == "reentrancy"]
        assert len(reentrancy_paths) > 0
        reentrancy_step = reentrancy_paths[0]["steps"][0]
        assert reentrancy_step["evidence_status"] == "STATIC_EVIDENCE"

        # 6. Fetch Findings & Update Review Status
        findings_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        assert findings_res.status_code == 200
        findings = findings_res.json()
        assert len(findings) > 0
        target_f_id = findings[0]["id"]

        patch_res = await ac.patch(f"/api/v1/visual-analysis/findings/{target_f_id}/status", json={
            "status": "UNDER_REVIEW",
            "notes": "Assigned to lead auditor for CEI verification."
        })
        assert patch_res.status_code == 200
        assert patch_res.json()["status"] == "UNDER_REVIEW"
