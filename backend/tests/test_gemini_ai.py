"""
Unit and integration tests for Google Gemini AI features in ExploitReplay.

Tests:
- Successful Gemini response parsing and validation
- Invalid/malformed AI response handling
- API timeout and failure handling
- Missing API key detection
- Graceful fallback on report generation when Gemini is unavailable
- Invariant verification: AI cannot modify vulnerability verdicts or replay results
- Mocked API interactions ensuring zero quota consumption during normal test runs
"""

import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import Response, TimeoutException, AsyncClient, ASGITransport

from app.main import app
from app.core.database import init_db, AsyncSessionLocal
from app.core.config import settings
from app.models.entities import Finding, Contract, Analysis, Project, TestExecution
from app.schemas.ai import (
    VulnerabilityContext,
    VulnerabilityExplanationResponse,
    FixRecommendationResponse,
    AuditReportContext,
    ReportExecutiveSummaryResponse,
)
from app.services.gemini_service import (
    GeminiService,
    GeminiConfigError,
    GeminiQuotaError,
    GeminiTimeoutError,
    GeminiInvalidResponseError,
    GeminiServiceError,
)

# ------------------------------------------------------------------------------
# 1. UNIT TESTS FOR GEMINI SERVICE
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_missing_api_key_raises_config_error():
    """Verify that a missing or blank API key raises GeminiConfigError."""
    service = GeminiService(api_key="")
    with pytest.raises(GeminiConfigError) as exc_info:
        _ = service.api_key
    assert "not configured" in str(exc_info.value)
    assert service.is_available is False


@pytest.mark.asyncio
async def test_explain_vulnerability_success():
    """Verify successful parsing and schema validation of AI vulnerability explanation."""
    service = GeminiService(api_key="test-api-key", max_retries=0)

    mock_llm_output = {
        "summary": "Reentrancy enables external callers to drain funds before internal balance updates.",
        "why_vulnerable": "The contract issues a low-level call at line 14 prior to updating balances[msg.sender].",
        "exploit_scenario": "Attacker creates a malicious contract with fallback() that recursively calls withdraw().",
        "consequences": "Total depletion of contract Ether reserves.",
        "importance": "Critical architectural flaw violating the Checks-Effects-Interactions pattern.",
        "referenced_lines": [14],
        "is_ai_generated": True,
        "disclaimer": "AI-generated explanation based strictly on supplied Slither static findings. Not an empirical vulnerability verification."
    }

    with patch.object(service, "_dispatch_llm_request", new_callable=AsyncMock) as mock_dispatch:
        mock_dispatch.return_value = mock_llm_output

        context = VulnerabilityContext(
            vulnerability_title="Reentrancy in withdraw()",
            vulnerability_type="Reentrancy (Arbitrary Call)",
            severity="critical",
            file_path="contracts/Vault.sol",
            line_number=14,
            code_snippet="14: (bool s, ) = msg.sender.call{value: bal}(\"\");",
            description="Reentrancy detected: external call before state mutation."
        )

        result = await service.explain_vulnerability(context)

        assert isinstance(result, VulnerabilityExplanationResponse)
        assert result.summary == mock_llm_output["summary"]
        assert result.referenced_lines == [14]
        assert result.is_ai_generated is True
        assert "AI-generated" in result.disclaimer
        mock_dispatch.assert_called_once()


@pytest.mark.asyncio
async def test_recommend_fix_success():
    """Verify successful parsing and schema validation of AI fix recommendation."""
    service = GeminiService(api_key="test-api-key", max_retries=0)

    mock_llm_output = {
        "root_cause": "State variable updated after low-level external call.",
        "recommended_remediation": "Apply the Checks-Effects-Interactions pattern and add OpenZeppelin ReentrancyGuard.",
        "suggested_code": (
            "function withdraw() external nonReentrant {\n"
            "    uint256 bal = balances[msg.sender];\n"
            "    require(bal > 0, \"Empty\");\n"
            "    balances[msg.sender] = 0;\n"
            "    (bool s, ) = msg.sender.call{value: bal}(\"\");\n"
            "    require(s, \"Failed\");\n"
            "}"
        ),
        "explanation_of_changes": "Moved balance deduction prior to the external call and added nonReentrant guard.",
        "side_effects_and_compatibility": "Slightly increased gas consumption for SSTORE and reentrancy mutex slot.",
        "is_ai_generated": True,
        "verification_notice": "AI-suggested remediation. Never modifies original contract files automatically. This fix is NOT verified secure until confirmed by empirical test execution."
    }

    with patch.object(service, "_dispatch_llm_request", new_callable=AsyncMock) as mock_dispatch:
        mock_dispatch.return_value = mock_llm_output

        context = VulnerabilityContext(
            vulnerability_title="Reentrancy in withdraw()",
            vulnerability_type="Reentrancy",
            severity="critical",
            file_path="contracts/Vault.sol",
            line_number=14,
            code_snippet="14: (bool s, ) = msg.sender.call{value: bal}(\"\");",
            description="Reentrancy flaw detected."
        )

        result = await service.recommend_fix(context)

        assert isinstance(result, FixRecommendationResponse)
        assert "nonReentrant" in result.suggested_code
        assert result.is_ai_generated is True
        assert "NOT verified secure until confirmed" in result.verification_notice


@pytest.mark.asyncio
async def test_audit_report_executive_summary_success():
    """Verify successful generation of executive summary for audit reports."""
    service = GeminiService(api_key="test-api-key", max_retries=0)

    mock_llm_output = {
        "audit_overview": "ExploitReplay analyzed Vault.sol and identified 1 critical reentrancy issue.",
        "important_vulnerabilities": ["Reentrancy in withdraw() on line 14."],
        "major_security_risks": ["Direct drain of all vault funds via malicious callback contract."],
        "exploit_replay_outcomes": "Empirical Foundry EVM replay verified exploit reproduction (REPRODUCED).",
        "recommended_next_steps": [
            "Implement Checks-Effects-Interactions pattern.",
            "Run automated patch verification suite."
        ],
        "is_ai_generated": True,
        "disclaimer": "AI-generated executive summary based strictly on Slither static analysis and Foundry replay evidence."
    }

    with patch.object(service, "_dispatch_llm_request", new_callable=AsyncMock) as mock_dispatch:
        mock_dispatch.return_value = mock_llm_output

        context = AuditReportContext(
            project_name="DeFi Vault",
            contract_name="Vault.sol",
            compiler_version="0.8.20",
            status="completed",
            total_findings=1,
            critical_count=1,
            high_count=0,
            medium_count=0,
            low_count=0,
            informational_count=0,
            findings_summary=[{"title": "Reentrancy in withdraw()", "severity": "critical", "line": 14}],
            replay_outcomes=[{"result_state": "REPRODUCED"}]
        )

        result = await service.generate_audit_executive_summary(context)

        assert isinstance(result, ReportExecutiveSummaryResponse)
        assert "Vault.sol" in result.audit_overview
        assert result.is_ai_generated is True
        assert len(result.recommended_next_steps) == 2


@pytest.mark.asyncio
async def test_invalid_ai_response_handling():
    """Verify that malformed or non-JSON responses raise GeminiInvalidResponseError."""
    service = GeminiService(api_key="sk-test-key", max_retries=0)

    mock_response = MagicMock(spec=Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Not valid JSON at all, just plain conversational text."}}]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        with pytest.raises(GeminiInvalidResponseError) as exc_info:
            await service._dispatch_llm_request("sys", "prompt", VulnerabilityExplanationResponse)
        assert "Malformed JSON" in str(exc_info.value)


@pytest.mark.asyncio
async def test_schema_mismatch_raises_invalid_response_error():
    """Verify that JSON missing required schema keys raises GeminiInvalidResponseError."""
    service = GeminiService(api_key="sk-test-key", max_retries=0)

    mock_response = MagicMock(spec=Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": json.dumps({"unrelated_key": "some value"})}}]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        with pytest.raises(GeminiInvalidResponseError) as exc_info:
            await service._dispatch_llm_request("sys", "prompt", VulnerabilityExplanationResponse)
        assert "does not meet schema" in str(exc_info.value)


@pytest.mark.asyncio
async def test_api_timeout_raises_timeout_error():
    """Verify that httpx.TimeoutException translates to GeminiTimeoutError after retries."""
    service = GeminiService(api_key="sk-test-key", timeout=1.0, max_retries=1)

    with patch("httpx.AsyncClient.post", side_effect=TimeoutException("Timeout occurred")) as mock_post:
        with patch("asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(GeminiTimeoutError) as exc_info:
                await service._dispatch_llm_request("sys", "prompt", VulnerabilityExplanationResponse)
            assert "timed out after" in str(exc_info.value)
            assert mock_post.call_count == 2


@pytest.mark.asyncio
async def test_quota_limit_429_raises_quota_error():
    """Verify that HTTP 429 raises GeminiQuotaError."""
    service = GeminiService(api_key="sk-test-key", max_retries=1)

    mock_response = MagicMock(spec=Response)
    mock_response.status_code = 429
    mock_response.text = "Quota exceeded for model"

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        with patch("asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(GeminiQuotaError) as exc_info:
                await service._dispatch_llm_request("sys", "prompt", VulnerabilityExplanationResponse)
            assert "quota or rate limit exceeded" in str(exc_info.value)


# ------------------------------------------------------------------------------
# 2. INTEGRATION TESTS FOR FASTAPI ENDPOINTS & INVARIANTS
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_investigation_ai_explain_and_fix_endpoints():
    """
    Test POST /api/v1/investigations/{finding_id}/ai-explain and /ai-fix.
    Verify responses and ensure AI does NOT modify finding severity or verification status.
    """
    await init_db()

    async with AsyncSessionLocal() as session:
        project = Project(
            name="Security Test Project",
            user_id="00000000-0000-0000-0000-000000000001",
        )
        session.add(project)
        await session.flush()

        contract = Contract(
            project_id=project.id,
            user_id="00000000-0000-0000-0000-000000000001",
            contract_name="BankVault",
            file_name="BankVault.sol",
            storage_path="test/BankVault.sol",
            solidity_version="0.8.20",
            source_code="contract BankVault {\n    function withdraw() external {\n        (bool s, ) = msg.sender.call(\"\");\n    }\n}"
        )
        session.add(contract)
        await session.flush()

        analysis = Analysis(
            project_id=project.id,
            contract_id=contract.id,
            user_id="00000000-0000-0000-0000-000000000001",
            status="completed",
            analysis_type="quick"
        )
        session.add(analysis)
        await session.flush()

        finding = Finding(
            analysis_id=analysis.id,
            contract_id=contract.id,
            title="Unchecked Return Value",
            vulnerability_type="Unchecked Call",
            severity="high",
            description="Low-level call return value is not verified.",
            file_path="BankVault.sol",
            line_number=3,
            confidence=0.5,
            verification_status="unverified"
        )
        session.add(finding)
        await session.commit()
        finding_id = finding.id
        original_severity = finding.severity
        original_verification = finding.verification_status

    mock_explain = VulnerabilityExplanationResponse(
        summary="Low-level call return value not checked.",
        why_vulnerable="Line 3 performs msg.sender.call without requiring boolean success.",
        exploit_scenario="Failed call fails silently.",
        consequences="State desynchronization.",
        importance="High impact on accounting invariants.",
        referenced_lines=[3],
        is_ai_generated=True
    )

    mock_fix = FixRecommendationResponse(
        root_cause="Missing require statement on call return.",
        recommended_remediation="Require that call succeeds.",
        suggested_code="require(s, 'Call failed');",
        explanation_of_changes="Added require guard on returned boolean.",
        side_effects_and_compatibility="Minimal gas overhead.",
        is_ai_generated=True
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        with patch("app.services.gemini_service.gemini_service.explain_vulnerability", new_callable=AsyncMock) as mock_exp:
            mock_exp.return_value = mock_explain
            res = await ac.post(f"/api/v1/investigations/{finding_id}/ai-explain")
            assert res.status_code == 200
            data = res.json()
            assert data["summary"] == mock_explain.summary
            assert data["is_ai_generated"] is True

        with patch("app.services.gemini_service.gemini_service.recommend_fix", new_callable=AsyncMock) as mock_fx:
            mock_fx.return_value = mock_fix
            res = await ac.post(f"/api/v1/investigations/{finding_id}/ai-fix")
            assert res.status_code == 200
            data = res.json()
            assert data["suggested_code"] == mock_fix.suggested_code
            assert data["is_ai_generated"] is True
            assert "NOT verified secure until confirmed" in data["verification_notice"]

    # Invariant check: finding status and severity MUST NOT BE CHANGED
    async with AsyncSessionLocal() as session:
        refreshed = await session.get(Finding, finding_id)
        assert refreshed.severity == original_severity
        assert refreshed.verification_status == original_verification


@pytest.mark.asyncio
async def test_report_graceful_fallback_when_gemini_unavailable():
    """
    Verify that when Gemini is unavailable or raises an exception,
    GET /api/v1/reports/{analysis_id}?include_ai_summary=true gracefully falls back
    and returns the normal report with ai_executive_summary=None.
    """
    await init_db()

    async with AsyncSessionLocal() as session:
        project = Project(
            name="Fallback Project",
            user_id="00000000-0000-0000-0000-000000000001",
        )
        session.add(project)
        await session.flush()

        contract = Contract(
            project_id=project.id,
            user_id="00000000-0000-0000-0000-000000000001",
            contract_name="CleanContract",
            file_name="CleanContract.sol",
            storage_path="test/CleanContract.sol",
            solidity_version="0.8.20",
            source_code="contract CleanContract {}"
        )
        session.add(contract)
        await session.flush()

        analysis = Analysis(
            project_id=project.id,
            contract_id=contract.id,
            user_id="00000000-0000-0000-0000-000000000001",
            status="completed",
            analysis_type="quick"
        )
        session.add(analysis)
        await session.commit()
        analysis_id = analysis.id

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        with patch(
            "app.services.gemini_service.gemini_service.generate_audit_executive_summary",
            side_effect=GeminiQuotaError("Quota exceeded")
        ):
            res = await ac.get(f"/api/v1/reports/{analysis_id}?include_ai_summary=true")
            assert res.status_code == 200
            data = res.json()
            assert data["analysis_id"] == analysis_id
            assert data["ai_executive_summary"] is None  # Graceful fallback!
            assert data["contract_name"] == "CleanContract.sol"


@pytest.mark.asyncio
async def test_report_ai_summary_dedicated_endpoint():
    """
    Test POST /api/v1/reports/{analysis_id}/ai-summary.
    """
    await init_db()

    async with AsyncSessionLocal() as session:
        project = Project(
            name="Audit Project",
            user_id="00000000-0000-0000-0000-000000000001",
        )
        session.add(project)
        await session.flush()

        contract = Contract(
            project_id=project.id,
            user_id="00000000-0000-0000-0000-000000000001",
            contract_name="Vault",
            file_name="Vault.sol",
            storage_path="test/Vault.sol",
            solidity_version="0.8.20",
            source_code="contract Vault {}"
        )
        session.add(contract)
        await session.flush()

        analysis = Analysis(
            project_id=project.id,
            contract_id=contract.id,
            user_id="00000000-0000-0000-0000-000000000001",
            status="completed",
            analysis_type="quick"
        )
        session.add(analysis)
        await session.commit()
        analysis_id = analysis.id

    mock_summary = ReportExecutiveSummaryResponse(
        audit_overview="Assessment found no critical findings in Vault.",
        important_vulnerabilities=[],
        major_security_risks=["No high-severity risks identified."],
        exploit_replay_outcomes="No attack pathways reproduced.",
        recommended_next_steps=["Maintain current defensive standards."],
        is_ai_generated=True
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        with patch(
            "app.services.gemini_service.gemini_service.generate_audit_executive_summary",
            new_callable=AsyncMock
        ) as mock_gen:
            mock_gen.return_value = mock_summary
            res = await ac.post(f"/api/v1/reports/{analysis_id}/ai-summary")
            assert res.status_code == 200
            data = res.json()
            assert data["audit_overview"] == mock_summary.audit_overview
            assert data["is_ai_generated"] is True
