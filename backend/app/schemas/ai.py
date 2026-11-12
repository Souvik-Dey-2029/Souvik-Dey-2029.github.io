from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class VulnerabilityContext(BaseModel):
    """
    Context supplied to Gemini for explaining or recommending fixes for a Slither finding.
    """
    vulnerability_title: str
    vulnerability_type: str
    severity: str
    file_path: str
    line_number: Optional[int] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    code_snippet: Optional[str] = None
    description: str
    detector_id: Optional[str] = None
    affected_contract: Optional[str] = None
    affected_function: Optional[str] = None


class VulnerabilityExplanationResponse(BaseModel):
    """
    Structured AI-generated explanation for a Slither-detected vulnerability.
    """
    summary: str = Field(description="Clear explanation of what the vulnerability means in simple language")
    why_vulnerable: str = Field(description="Detailed reason why the supplied code is vulnerable")
    exploit_scenario: str = Field(description="How an attacker could potentially exploit it based strictly on the code")
    consequences: str = Field(description="Possible consequences and impact of exploitation")
    importance: str = Field(description="Why this specific finding matters and warrants attention")
    referenced_lines: List[int] = Field(default_factory=list, description="Specific line numbers referenced from the source")
    is_ai_generated: bool = Field(default=True, description="Explicit flag indicating AI generation")
    disclaimer: str = Field(
        default="AI-generated explanation based strictly on supplied Slither static findings. Not an empirical vulnerability verification.",
        description="Mandatory verification disclaimer"
    )


class FixRecommendationResponse(BaseModel):
    """
    Structured AI-generated fix recommendation and code suggestion.
    """
    root_cause: str = Field(description="Underlying root cause of the vulnerability in the code")
    recommended_remediation: str = Field(description="Recommended engineering steps to remediate the flaw")
    suggested_code: str = Field(description="Suggested corrected Solidity code snippet")
    explanation_of_changes: str = Field(description="Clear explanation of the changes made and why")
    side_effects_and_compatibility: str = Field(
        description="Potential side effects, gas considerations, or compiler compatibility aspects"
    )
    is_ai_generated: bool = Field(default=True, description="Explicit flag indicating AI generation")
    verification_notice: str = Field(
        default="AI-suggested remediation. Never modifies original contract files automatically. This fix is NOT verified secure until confirmed by empirical test execution.",
        description="Mandatory safety and empirical test notice"
    )


class AuditReportContext(BaseModel):
    """
    Context supplied to Gemini for generating an executive summary for an audit report.
    """
    project_name: str
    contract_name: str
    compiler_version: str
    status: str
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    informational_count: int
    findings_summary: List[Dict[str, Any]] = Field(default_factory=list)
    replay_outcomes: List[Dict[str, Any]] = Field(default_factory=list)


class ReportExecutiveSummaryResponse(BaseModel):
    """
    Structured AI-generated executive summary for a security audit report.
    """
    audit_overview: str = Field(description="High-level overview of the contract audit and security posture")
    important_vulnerabilities: List[str] = Field(
        default_factory=list,
        description="Key detected vulnerabilities that represent the highest priority"
    )
    major_security_risks: List[str] = Field(
        default_factory=list,
        description="Major architectural, authorization, or economic risks identified"
    )
    exploit_replay_outcomes: str = Field(
        description="Summary of empirical sandbox replay execution results without fabricating success"
    )
    recommended_next_steps: List[str] = Field(
        default_factory=list,
        description="Actionable, prioritized next steps for engineering and deployment"
    )
    is_ai_generated: bool = Field(default=True, description="Explicit flag indicating AI generation")
    disclaimer: str = Field(
        default="AI-generated executive summary based strictly on Slither static analysis and Foundry replay evidence.",
        description="Notice confirming input evidence boundaries"
    )

