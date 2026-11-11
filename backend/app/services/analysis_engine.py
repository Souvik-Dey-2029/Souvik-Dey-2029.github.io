import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Set, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import Analysis, AnalysisJob, Finding, Contract
from app.core.database import AsyncSessionLocal
from app.services.solidity_ast import solidity_intelligence, FunctionNode, ContractStructure
from app.services.slither_runner import slither_service, SlitherRunResult

logger = logging.getLogger("exploitreplay.analysis")

def get_utc_now() -> datetime:
    # Returns the current datetime in UTC timezone
    return datetime.now(timezone.utc)

class SecurityAnalysisEngine:
    """
    Orchestrates static analysis and rule-based vulnerability pattern inspection.
    Integrates Slither analyzer with compiler version resolution and falls back
    to structural AST pattern heuristics when needed.
    """

    async def execute_analysis_job(self, analysis_id: str) -> None:
        """
        Executes an asynchronous analysis workflow updating job stages and storing static findings.
        """
        async with AsyncSessionLocal() as session:
            # 1. Fetch Analysis and Contract records
            analysis_query = select(Analysis).where(Analysis.id == analysis_id)
            analysis_result = await session.execute(analysis_query)
            analysis = analysis_result.scalar_one_or_none()

            if not analysis:
                return

            analysis.status = "running"
            analysis.started_at = get_utc_now()
            analysis.error_message = None
            await session.commit()

            # Retrieve contract source code
            contract_query = select(Contract).where(Contract.id == analysis.contract_id)
            contract_result = await session.execute(contract_query)
            contract = contract_result.scalar_one_or_none()
            source = contract.source_code if contract and contract.source_code else ""
            file_name = contract.name if contract else "Contract.sol"

            if not source or not source.strip():
                analysis.status = "failed"
                analysis.completed_at = get_utc_now()
                analysis.error_message = "Uploaded Solidity contract file is empty."
                analysis.summary = "Analysis aborted: source code is empty."
                await session.commit()
                return

            # Stage 1: Slither Static Analysis Execution
            compiler_ver = contract.solidity_version if contract else None
            try:
                slither_result = slither_service.analyze_source(
                    source,
                    filename=file_name,
                    compiler_version=compiler_ver
                )
            except Exception as exc:
                # Do not leave the analysis permanently in `running` or turn an
                # analyzer crash into a misleading zero-findings result.
                logger.exception("Slither execution failed for analysis %s", analysis_id)
                analysis.status = "failed"
                analysis.completed_at = get_utc_now()
                analysis.error_message = "Static analysis execution failed."
                analysis.summary = "Analysis failed while running Slither."
                await session.commit()
                return

            findings_to_insert: List[Finding] = []

            if slither_result.status in ("SUCCESS", "NO_FINDINGS"):
                for nf in slither_result.findings:
                    f = Finding(
                        analysis_id=analysis_id,
                        contract_id=analysis.contract_id,
                        user_id=analysis.user_id,
                        title=nf.title,
                        vulnerability_type=nf.vulnerability_category,
                        severity=nf.severity,
                        description=nf.description,
                        source_location=nf.file_path or file_name,
                        line_start=nf.line_start,
                        line_end=nf.line_end,
                        evidence=f"Slither detector: {nf.detector_id} (Confidence: {nf.confidence})",
                        recommendation=nf.recommendation,
                        confidence=0.95 if nf.confidence == "High" else (0.8 if nf.confidence == "Medium" else 0.5),
                        verification_status="needs_review",
                        detector_id=nf.detector_id,
                        analyzer="Slither",
                        affected_contract=nf.affected_contract,
                        affected_function=nf.affected_function,
                        source_mapping=nf.source_mapping
                    )
                    findings_to_insert.append(f)

                analysis.status = "completed"
                analysis.completed_at = get_utc_now()
                if not findings_to_insert:
                    analysis.summary = (
                        "No supported vulnerabilities detected by the current analysis. "
                        "Note: This does not prove the contract is secure or free of vulnerabilities outside the supported rule set."
                    )
                else:
                    analysis.summary = f"Detected {len(findings_to_insert)} static vulnerability finding(s) via Slither."

            elif slither_result.status == "TOOL_UNAVAILABLE":
                # Fallback to structural AST heuristics
                heuristic_findings = self._analyze_solidity_source(source, file_name, analysis_id)
                findings_to_insert.extend(heuristic_findings)

                analysis.status = "completed"
                analysis.completed_at = get_utc_now()
                if not findings_to_insert:
                    analysis.summary = (
                        "No supported vulnerabilities detected by structural heuristics. "
                        "Note: This does not prove the contract is secure or free of vulnerabilities outside the supported rule set."
                    )
                else:
                    analysis.summary = f"Detected {len(findings_to_insert)} potential vulnerability finding(s) via structural heuristics."

            elif slither_result.status in ("COMPILATION_ERROR", "TIMEOUT"):
                analysis.status = "failed"
                analysis.completed_at = get_utc_now()
                analysis.error_message = slither_result.error_message
                analysis.summary = f"Analysis failed: {slither_result.error_message}"

            else:
                logger.error(
                    "Unexpected Slither status %s for analysis %s",
                    slither_result.status,
                    analysis_id,
                )
                analysis.status = "failed"
                analysis.completed_at = get_utc_now()
                analysis.error_message = slither_result.error_message or (
                    f"Slither returned unexpected status: {slither_result.status}"
                )
                analysis.summary = "Analysis failed while running Slither."

            # Deduplicate findings
            seen_keys: Set[Tuple[str, str, Optional[int]]] = set()
            for f in findings_to_insert:
                f.contract_id = analysis.contract_id
                f.user_id = analysis.user_id
                key = (f.title, f.file_path, f.line_number)
                if key not in seen_keys:
                    seen_keys.add(key)
                    session.add(f)

            await session.commit()

    def _analyze_solidity_source(self, source: str, file_name: str, analysis_id: str) -> List[Finding]:
        """
        Analyzes Solidity source code using structural scoping and context-aware pattern inspection.
        Focuses on Reentrancy and Access-Control weaknesses.
        Does NOT generate findings when evidence is insufficient or when functions are protected.
        """
        findings: List[Finding] = []
        if not source or not source.strip():
            return findings

        # Run Solidity structural analyzer
        contracts = solidity_intelligence.parse(source)

        for contract in contracts:
            # Skip interfaces and libraries for contract-level vulnerability checks
            if contract.contract_type in ("interface", "library"):
                continue

            for fn in contract.functions:
                # -------------------------------------------------------------
                # 1. REENTRANCY ANALYSIS (Contextual CEI & Guard checks)
                # -------------------------------------------------------------
                if fn.external_calls:
                    low_level_calls = [c for c in fn.external_calls if c.call_type in ("low_level_call", "delegatecall")]
                    
                    if low_level_calls:
                        primary_call = low_level_calls[0]
                        has_guard = fn.has_reentrancy_guard
                        is_cei_violation = fn.cei_violation

                        if is_cei_violation and not has_guard:
                            violating_lines = [str(sw.line_number) for sw in fn.cei_violating_writes]
                            violating_stmts = [sw.raw_statement for sw in fn.cei_violating_writes[:2]]
                            evidence_detail = (
                                f"External call at line {primary_call.line_number} is followed by state update(s) at line(s) {', '.join(violating_lines)}. "
                                f"Mutated expression: '{'; '.join(violating_stmts)}'."
                            )
                            findings.append(
                                Finding(
                                    analysis_id=analysis_id,
                                    title=f"Potential Reentrancy (CEI Violation) in '{fn.name}'",
                                    vulnerability_type="Reentrancy",
                                    severity="critical",
                                    description=(
                                        f"Static analysis detected an external call prior to state mutation in '{fn.name}'. "
                                        f"{evidence_detail} "
                                        f"No reentrancy guard modifier was identified."
                                    ),
                                    file_path=file_name,
                                    line_number=primary_call.line_number,
                                    verification_status="needs_review",
                                    attack_preconditions=(
                                        "Function performs an external call to an untrusted or caller-controlled address before "
                                        "completing state mutations, allowing a malicious fallback to re-enter."
                                    ),
                                    remediation_guidance=(
                                        "Follow the Checks-Effects-Interactions pattern: update all state variables before making external calls. "
                                        "Consider adding a mutex modifier such as OpenZeppelin's nonReentrant."
                                    ),
                                    historical_reference="The DAO Hack (2016), Lendf.Me (2020)"
                                )
                            )

                # -------------------------------------------------------------
                # 2. ACCESS-CONTROL WEAKNESSES
                # -------------------------------------------------------------
                # Check 2A: Dangerous / Unprotected selfdestruct
                selfdestruct_ops = [op for op in fn.dangerous_ops if op.op_type == "selfdestruct"]
                for op in selfdestruct_ops:
                    is_publicly_callable = fn.visibility in ("public", "external")
                    has_auth = fn.has_owner_guard
                    is_uncertain = fn.access_control_uncertain

                    if is_publicly_callable and not has_auth:
                        if is_uncertain:
                            # Modifier implementation could not be resolved from source
                            findings.append(
                                Finding(
                                    analysis_id=analysis_id,
                                    title=f"Uncertain Access Control on selfdestruct in '{fn.name}'",
                                    vulnerability_type="Access Control",
                                    severity="medium",
                                    description=(
                                        f"Function '{fn.name}' at line {op.line_number} invokes '{op.raw_statement}' with modifier(s) "
                                        f"{fn.modifiers}, but the modifier definition(s) could not be resolved from the current source code. "
                                        f"Authorization cannot be verified statically; manual review is required."
                                    ),
                                    file_path=file_name,
                                    line_number=op.line_number,
                                    verification_status="needs_review",
                                    attack_preconditions="External caller invoking selfdestruct if modifier does not enforce sender authentication.",
                                    remediation_guidance="Verify the inherited modifier's implementation enforces sender authorization.",
                                    historical_reference="Parity Multisig Wallet Freeze (2017)"
                                )
                            )
                        else:
                            findings.append(
                                Finding(
                                    analysis_id=analysis_id,
                                    title=f"Unprotected selfdestruct in '{fn.name}'",
                                    vulnerability_type="Access Control",
                                    severity="critical",
                                    description=(
                                        f"Function '{fn.name}' at line {op.line_number} is {fn.visibility} and invokes '{op.raw_statement}' "
                                        f"without an identified access-control modifier (e.g. onlyOwner) or inline sender authorization check. "
                                        f"Any external caller may trigger contract destruction."
                                    ),
                                    file_path=file_name,
                                    line_number=op.line_number,
                                    verification_status="needs_review",
                                    attack_preconditions="Public execution pathway invoking selfdestruct without authorization checks.",
                                    remediation_guidance=(
                                        "Restrict the function using an access-control modifier (e.g. onlyOwner) or remove selfdestruct pursuant to EIP-6780."
                                    ),
                                    historical_reference="Parity Multisig Wallet Freeze (2017)"
                                )
                            )

                # Check 2B: Dangerous tx.origin authentication check
                tx_origin_ops = [op for op in fn.dangerous_ops if op.op_type == "tx_origin"]
                for op in tx_origin_ops:
                    if "authentication check" in op.context_notes:
                        findings.append(
                            Finding(
                                analysis_id=analysis_id,
                                title=f"tx.origin Used for Authorization in '{fn.name}'",
                                vulnerability_type="Access Control",
                                severity="medium",
                                description=(
                                    f"Function '{fn.name}' at line {op.line_number} uses tx.origin in an authentication check: '{op.raw_statement}'. "
                                    f"Using tx.origin for access control leaves the contract vulnerable to phishing attacks where an authorized user "
                                    f"is tricked into calling a malicious contract."
                                ),
                                file_path=file_name,
                                line_number=op.line_number,
                                verification_status="needs_review",
                                attack_preconditions=(
                                    "An authorized user interacts with an intermediate contract that forwards a transaction to this contract."
                                ),
                                remediation_guidance="Replace tx.origin with msg.sender for sender authorization.",
                                historical_reference="SWC-115"
                            )
                        )

                # Check 2C: Sensitive state-mutating functions that are public/external without verified access controls
                sensitive_names = {"setowner", "transferownership", "changeadmin", "updateowner", "setadmin", "kill"}
                if fn.name.lower() in sensitive_names and fn.visibility in ("public", "external"):
                    if not fn.has_owner_guard:
                        if fn.access_control_uncertain:
                            findings.append(
                                Finding(
                                    analysis_id=analysis_id,
                                    title=f"Uncertain Access Control on Sensitive Function '{fn.name}'",
                                    vulnerability_type="Access Control",
                                    severity="medium",
                                    description=(
                                        f"Function '{fn.name}' is declared {fn.visibility} with modifier(s) {fn.modifiers}, "
                                        f"but the modifier implementation cannot be resolved from the source to confirm authorization logic. "
                                        f"Access control is uncertain."
                                    ),
                                    file_path=file_name,
                                    line_number=fn.start_line,
                                    verification_status="needs_review",
                                    attack_preconditions="External caller invoking sensitive function if modifier does not enforce sender authentication.",
                                    remediation_guidance="Verify the inherited modifier enforces caller authorization.",
                                    historical_reference="Rubixi Hack (2016)"
                                )
                            )
                        else:
                            findings.append(
                                Finding(
                                    analysis_id=analysis_id,
                                    title=f"Unprotected Sensitive Function '{fn.name}'",
                                    vulnerability_type="Access Control",
                                    severity="high",
                                    description=(
                                        f"Function '{fn.name}' is declared {fn.visibility} without an access-control modifier or authorization guard. "
                                        f"Administrative actions can be executed by arbitrary callers."
                                    ),
                                    file_path=file_name,
                                    line_number=fn.start_line,
                                    verification_status="needs_review",
                                    attack_preconditions="Direct external call to privileged administrative function without authorization checks.",
                                    remediation_guidance="Apply an access-control modifier such as onlyOwner to restrict callers.",
                                    historical_reference="Rubixi Hack (2016)"
                                )
                            )

        # Deduplicate findings by title, file_path, and line_number (preserving distinct vulnerabilities)
        seen_keys: Set[Tuple[str, str, Optional[int]]] = set()
        deduped_findings: List[Finding] = []
        for f in findings:
            key = (f.title, f.file_path, f.line_number)
            if key not in seen_keys:
                seen_keys.add(key)
                deduped_findings.append(f)

        return deduped_findings

analysis_engine = SecurityAnalysisEngine()
