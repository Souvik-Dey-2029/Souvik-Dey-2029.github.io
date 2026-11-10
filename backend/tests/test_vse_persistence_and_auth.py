import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import AsyncSessionLocal
from app.models.entities import Project, Contract, Analysis, Finding, VisualAnalysisArtifact, FindingReviewStatus, generate_uuid
from app.security.auth import get_current_user, AuthenticatedUser

USER_A = AuthenticatedUser(
    user_id="11111111-1111-1111-1111-111111111111",
    email="user_a@exploitreplay.local",
    role="authenticated"
)

USER_B = AuthenticatedUser(
    user_id="22222222-2222-2222-2222-222222222222",
    email="user_b@exploitreplay.local",
    role="authenticated"
)

@pytest.fixture
def auth_user_a():
    app.dependency_overrides[get_current_user] = lambda: USER_A
    yield USER_A
    app.dependency_overrides.pop(get_current_user, None)

@pytest.fixture
def auth_user_b():
    app.dependency_overrides[get_current_user] = lambda: USER_B
    yield USER_B
    app.dependency_overrides.pop(get_current_user, None)

@pytest.mark.asyncio
async def test_vse_multi_user_isolation_and_ownership():
    transport = ASGITransport(app=app)

    # 1. User A creates a project
    app.dependency_overrides[get_current_user] = lambda: USER_A
    async with AsyncClient(transport=transport, base_url="http://test") as client_a:
        create_res = await client_a.post("/api/v1/visual-analysis/projects", json={"name": "User A Private Vault"})
        assert create_res.status_code == 201
        project_id = create_res.json()["id"]

        # User A submits source files
        source_res = await client_a.post(
            f"/api/v1/visual-analysis/projects/{project_id}/sources",
            json={
                "files": [
                    {
                        "file_name": "Vault.sol",
                        "relative_path": "contracts/Vault.sol",
                        "source_code": "pragma solidity ^0.8.20;\ncontract Vault { function withdraw() external {} }"
                    }
                ]
            }
        )
        assert source_res.status_code == 200

        # User A triggers analysis
        analyze_res = await client_a.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        assert analyze_res.status_code == 200
        analysis_id = analyze_res.json()["analysis_id"]

        # User A gets graph
        graph_res = await client_a.get(f"/api/v1/visual-analysis/projects/{project_id}/graph")
        assert graph_res.status_code == 200

        # User A gets findings
        findings_res = await client_a.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        assert findings_res.status_code == 200
        findings = findings_res.json()

    # 2. User B attempts unauthorized access to User A's project
    app.dependency_overrides[get_current_user] = lambda: USER_B
    async with AsyncClient(transport=transport, base_url="http://test") as client_b:
        # User B summary attempt -> 403 Forbidden
        b_summary = await client_b.get(f"/api/v1/visual-analysis/projects/{project_id}")
        assert b_summary.status_code == 403

        # User B graph attempt -> 403 Forbidden
        b_graph = await client_b.get(f"/api/v1/visual-analysis/projects/{project_id}/graph")
        assert b_graph.status_code == 403

        # User B findings attempt -> 403 Forbidden
        b_findings = await client_b.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        assert b_findings.status_code == 403

        # User B source code attempt -> 403 Forbidden
        b_source = await client_b.get(
            f"/api/v1/visual-analysis/projects/{project_id}/source-file?file_path=contracts/Vault.sol"
        )
        assert b_source.status_code == 403

        # User B attack paths attempt -> 403 Forbidden
        b_ap = await client_b.get(f"/api/v1/visual-analysis/projects/{project_id}/attack-paths")
        assert b_ap.status_code == 403

        # User B finding status update attempt -> 403 Forbidden
        if findings:
            b_status = await client_b.patch(
                f"/api/v1/visual-analysis/findings/{findings[0]['id']}/status",
                json={"status": "UNDER_REVIEW", "notes": "Malicious status update attempt"}
            )
            assert b_status.status_code == 403

    # Clean up override
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_vse_durable_persistence_and_status_audit():
    transport = ASGITransport(app=app)
    app.dependency_overrides[get_current_user] = lambda: USER_A

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create project
        create_res = await client.post("/api/v1/visual-analysis/projects", json={"name": "Durable Audit Project"})
        assert create_res.status_code == 201
        project_id = create_res.json()["id"]

        # Submit sources
        await client.post(
            f"/api/v1/visual-analysis/projects/{project_id}/sources",
            json={
                "files": [
                    {
                        "file_name": "Vault.sol",
                        "relative_path": "Vault.sol",
                        "source_code": "pragma solidity ^0.8.20;\ncontract Vault { function drain() external {} }"
                    }
                ]
            }
        )

        # Trigger analysis
        ana_res = await client.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        assert ana_res.status_code == 200
        analysis_id = ana_res.json()["analysis_id"]

        # Fetch findings
        findings_res = await client.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
        findings = findings_res.json()

        # Update finding status
        if findings:
            target_finding = findings[0]
            update_res = await client.patch(
                f"/api/v1/visual-analysis/findings/{target_finding['id']}/status",
                json={"status": "FIXED_PENDING_VERIFICATION", "notes": "Contract team deployed fix PR #42"}
            )
            assert update_res.status_code == 200
            assert update_res.json()["status"] == "FIXED_PENDING_VERIFICATION"
            assert update_res.json()["updated_by"] == USER_A.user_id

            # Verify finding status is retrieved with durable audit metadata
            recheck_res = await client.get(f"/api/v1/visual-analysis/projects/{project_id}/findings")
            recheck_findings = recheck_res.json()
            updated_f = next(f for f in recheck_findings if f["id"] == target_finding["id"])
            assert updated_f["review_status"] == "FIXED_PENDING_VERIFICATION"
            assert updated_f["review_notes"] == "Contract team deployed fix PR #42"
            assert updated_f["reviewed_by"] == USER_A.user_id

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_vse_analysis_history_and_reanalysis_isolation():
    transport = ASGITransport(app=app)
    app.dependency_overrides[get_current_user] = lambda: USER_A

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_res = await client.post("/api/v1/visual-analysis/projects", json={"name": "History Project"})
        project_id = create_res.json()["id"]

        await client.post(
            f"/api/v1/visual-analysis/projects/{project_id}/sources",
            json={
                "files": [
                    {
                        "file_name": "Vault.sol",
                        "relative_path": "Vault.sol",
                        "source_code": "pragma solidity ^0.8.20;\ncontract Vault {}"
                    }
                ]
            }
        )

        # Run Analysis 1
        a1_res = await client.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        a1_id = a1_res.json()["analysis_id"]

        # Run Analysis 2 (Reanalysis)
        a2_res = await client.post(f"/api/v1/visual-analysis/projects/{project_id}/analyze")
        a2_id = a2_res.json()["analysis_id"]

        assert a1_id != a2_id

        # Query analysis history endpoint
        hist_res = await client.get(f"/api/v1/visual-analysis/projects/{project_id}/analyses")
        assert hist_res.status_code == 200
        history = hist_res.json()
        assert len(history) >= 2
        history_ids = [h["id"] for h in history]
        assert a1_id in history_ids
        assert a2_id in history_ids

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_vse_source_code_privacy_and_path_traversal():
    transport = ASGITransport(app=app)
    app.dependency_overrides[get_current_user] = lambda: USER_A

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create project and upload contract
        create_res = await client.post("/api/v1/visual-analysis/projects", json={"name": "Privacy Project"})
        project_id = create_res.json()["id"]

        await client.post(
            f"/api/v1/visual-analysis/projects/{project_id}/sources",
            json={
                "files": [
                    {
                        "file_name": "Vault.sol",
                        "relative_path": "contracts/Vault.sol",
                        "source_code": "pragma solidity ^0.8.20;\ncontract Vault {}"
                    }
                ]
            }
        )

        # 1. Summary response must NOT contain full source code
        sum_res = await client.get(f"/api/v1/visual-analysis/projects/{project_id}")
        assert sum_res.status_code == 200
        summary_files = sum_res.json()["files"]
        assert len(summary_files) == 1
        assert "source_code" not in summary_files[0]

        # 2. Dedicated endpoint returns source code with valid relative path
        src_res = await client.get(
            f"/api/v1/visual-analysis/projects/{project_id}/source-file?file_path=contracts/Vault.sol"
        )
        assert src_res.status_code == 200
        assert "pragma solidity" in src_res.json()["source_code"]

        # 3. Path traversal attacks rejected with 400 Bad Request
        bad_paths = [
            "../secret.env",
            "..\\secret.env",
            "/etc/passwd",
            "C:\\Windows\\win.ini",
            "C:/Windows/win.ini",
            "contracts/../../secret.env",
            "..%2fsecret.env",
            "%2e%2e%2fsecret.env",
            "%252e%252e%252fsecret.env",
            "",
            "   ",
            "contracts/Vault.sol%00.png"
        ]
        for bp in bad_paths:
            bad_res = await client.get(
                f"/api/v1/visual-analysis/projects/{project_id}/source-file?file_path={bp}"
            )
            assert bad_res.status_code == 400

        # 4. Valid nested path works
        valid_res = await client.get(
            f"/api/v1/visual-analysis/projects/{project_id}/source-file?file_path=contracts/Vault.sol"
        )
        assert valid_res.status_code == 200
        assert valid_res.json()["file_name"] == "Vault.sol"

    app.dependency_overrides.pop(get_current_user, None)


