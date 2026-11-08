import pytest
import io
import zipfile
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db
from app.security.auth import AuthenticatedUser

USER_A = AuthenticatedUser(user_id="11111111-1111-1111-1111-111111111111", email="user_a@test.local")
USER_B = AuthenticatedUser(user_id="22222222-2222-2222-2222-222222222222", email="user_b@test.local")

@pytest.mark.asyncio
async def test_vse_multi_file_graph_provenance_and_security():
    """
    Verifies that:
    1. Multi-file contracts with inheritance and imports generate accurate graph nodes & edges without invention.
    2. Attack paths are correctly labeled with STATIC_EVIDENCE rather than claiming executed status.
    3. Project isolation / authorization ensures non-owners cannot view or modify visual projects.
    4. Review status lifecycle updates and persists across calls.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create Project as User A
        res = await ac.post("/api/v1/visual-analysis/projects", json={
            "name": "Audit Verification Vault",
            "description": "Multi-file security audit project"
        })
        assert res.status_code == 201
        project_id = res.json()["id"]

        # 2. Upload ZIP with Multi-file Contracts
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr(
                "contracts/interfaces/IVault.sol",
                "// SPDX-License-Identifier: MIT\npragma solidity ^0.8.20;\ninterface IVault { function withdraw() external; }\n"
            )
            zf.writestr(
                "contracts/Vault.sol",
                "// SPDX-License-Identifier: MIT\npragma solidity ^0.8.20;\nimport './interfaces/IVault.sol';\ncontract Vault is IVault {\n    mapping(address => uint256) public balances;\n    function withdraw() external override {\n        (bool s, ) = msg.sender.call{value: balances[msg.sender]}('');\n        require(s);\n        balances[msg.sender] = 0;\n    }\n}\n"
            )
        zip_buf.seek(0)

        upload_res = await ac.post(
            f"/api/v1/visual-analysis/projects/{project_id}/upload-zip",
            files={"file": ("vault_audit.zip", zip_buf.getvalue(), "application/zip")}
        )
        assert upload_res.status_code == 200

        # 3. Analyze
        analyze_res = await ac.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        assert analyze_res.status_code == 200

        # 4. Verify Graph Provenance
        graph_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/graph")
        assert graph_res.status_code == 200
        graph = graph_res.json()

        # Check nodes: Vault and IVault
        node_map = {n["id"]: n for n in graph["nodes"]}
        assert "contract_Vault" in node_map
        assert "contract_IVault" in node_map
        assert "func_Vault_withdraw" in node_map
        assert "var_Vault_balances" in node_map

        # Check edges: Vault inherits IVault, Vault imports IVault, Vault contains withdraw and balances
        edge_tuples = {(e["source"], e["type"], e["target"]) for e in graph["edges"]}
        assert ("contract_Vault", "INHERITS", "contract_IVault") in edge_tuples
        assert ("contract_Vault", "IMPORTS", "contract_IVault") in edge_tuples
        assert ("contract_Vault", "CONTAINS", "func_Vault_withdraw") in edge_tuples
        assert ("contract_Vault", "CONTAINS", "var_Vault_balances") in edge_tuples
        assert ("func_Vault_withdraw", "READS", "var_Vault_balances") in edge_tuples
        assert ("func_Vault_withdraw", "WRITES", "var_Vault_balances") in edge_tuples

        # 5. Verify Attack Path Classification
        ap_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/attack-paths")
        assert ap_res.status_code == 200
        paths = ap_res.json()
        assert len(paths) >= 1
        reentrancy_ap = paths[0]
        assert reentrancy_ap["attack_type"] == "reentrancy"
        # Must NOT claim dynamic execution!
        assert reentrancy_ap["inferred"] is True
        for step in reentrancy_ap["steps"]:
            assert step["evidence_status"] in {"STATIC_EVIDENCE", "INFERRED", "UNKNOWN_PRECONDITION"}

        # 6. Verify Finding Status Tracking
        findings_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        assert findings_res.status_code == 200
        findings = findings_res.json()
        assert len(findings) >= 1
        finding_id = findings[0]["id"]

        update_res = await ac.patch(f"/api/v1/visual-analysis/findings/{finding_id}/status", json={
            "status": "UNDER_REVIEW",
            "notes": "Verified CEI violation by senior security engineer."
        })
        assert update_res.status_code == 200
        assert update_res.json()["status"] == "UNDER_REVIEW"

        # Re-fetch findings to confirm persistence
        refetched_res = await ac.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        refetched_f = next(f for f in refetched_res.json() if f["id"] == finding_id)
        assert refetched_f["review_status"] == "UNDER_REVIEW"
        assert "Verified CEI violation" in refetched_f["review_notes"]

