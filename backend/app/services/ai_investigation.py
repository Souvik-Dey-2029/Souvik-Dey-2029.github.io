"""
AI Investigation Engine Service
Performs structured investigation, precondition evaluation, uncertainty quantification,
and remediation synthesis. Strictly bounded: never independently declares a vulnerability
confirmed without empirical execution proof.
"""

from typing import List, Dict, Any, Optional
from app.models.entities import Finding
from app.schemas.incident import IncidentMatchItem

class AIInvestigationEngine:
    """
    Synthesizes code intelligence findings, historical exploit evidence,
    and attack preconditions into a comprehensive security investigation.
    """

    def generate_investigation(
        self,
        finding: Finding,
        code_snippet: Optional[str],
        historical_matches: List[IncidentMatchItem],
        has_foundry_run: bool = False,
        execution_result: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Produces an evidence-grounded technical investigation.
        """
        vuln_type = finding.vulnerability_type
        line_no = finding.line_number or 1

        # 1. Evidence-to-code explanation
        explanation_lines = [
            f"ExploitReplay analyzed the control flow in {finding.file_path} at line {line_no}.",
            f"Vulnerability pattern detected: {vuln_type}."
        ]

        if "reentrancy" in vuln_type.lower():
            explanation_lines.append(
                "A low-level call (`.call{value:}`) was observed. When Ether or execution control is dispatched "
                "to an external recipient prior to finalizing internal contract state, a malicious fallback handler "
                "can recursively invoke the calling contract while balances remain un-deducted."
            )
        elif "selfdestruct" in vuln_type.lower() or "access" in vuln_type.lower():
            explanation_lines.append(
                "A privileged or destructive operation was identified without strict access control modifiers "
                "(e.g., onlyOwner or role verification). Untrusted callers can trigger unauthorized state mutations."
            )
        else:
            explanation_lines.append(
                f"The static parser flagged: {finding.description}"
            )

        # 2. Uncertainty Quantification
        uncertainty_notes = []
        if not has_foundry_run:
            uncertainty_notes.append(
                "Dynamic exploitability is UNCONFIRMED. Static analysis patterns may produce false positives "
                "if caller validation or balance checks occur outside the immediate lexical window. "
                "Execute the controlled Foundry sandbox test to verify actual exploitability."
            )
        else:
            if execution_result == "REPRODUCED":
                uncertainty_notes.append(
                    "High Confidence: The vulnerability mechanism was empirically reproduced in the local EVM sandbox."
                )
            elif execution_result == "NOT_REPRODUCED":
                uncertainty_notes.append(
                    "Defended: The sandbox test reverted the attack attempt. Verify that the test harness accurately models the threat vector."
                )
            else:
                uncertainty_notes.append(
                    "Inconclusive Replay: The sandbox test could not unambiguously reproduce or disprove the attack."
                )

        # 3. Actionable Remediation Diff Generation
        suggested_diff = self._generate_suggested_diff(vuln_type, code_snippet)

        # 4. Attack Preconditions
        attack_preconditions = []
        if finding.attack_preconditions:
            attack_preconditions.append(finding.attack_preconditions)
        if "reentrancy" in vuln_type.lower():
            attack_preconditions.extend([
                "Recipient must be an untrusted contract with an active fallback or receive() function.",
                "Contract balance deduction occurs after the external call execution frame.",
                "Function lacks nonReentrant or mutex locking."
            ])
        elif "access" in vuln_type.lower():
            attack_preconditions.extend([
                "Function must be public or external without modifier restrictions.",
                "Execution must not validate msg.sender against authorized storage slots."
            ])

        # Remove duplicates
        attack_preconditions = list(dict.fromkeys(attack_preconditions))

        related_patterns = [
            "Checks-Effects-Interactions (CEI) Pattern Violation",
            "State Inconsistency During Call Stack Unwinding"
        ] if "reentrancy" in vuln_type.lower() else [
            "Missing Authorization Guard / SWC-106",
            "Unprotected Initializer / Destructive Opcode"
        ]

        return {
            "explanation": " ".join(explanation_lines),
            "uncertainty_assessment": " ".join(uncertainty_notes),
            "attack_preconditions": attack_preconditions,
            "related_patterns": related_patterns,
            "suggested_diff": suggested_diff,
            "remediation_summary": finding.remediation_guidance or "Apply defensive invariants and formal test replay."
        }

    def _generate_suggested_diff(self, vuln_type: str, snippet: Optional[str]) -> str:
        if "reentrancy" in vuln_type.lower():
            return (
                "--- Original (Vulnerable to Reentrancy)\n"
                "+++ Patched (Checks-Effects-Interactions + ReentrancyGuard)\n"
                "@@ -1,5 +1,6 @@\n"
                "- function withdraw(uint256 amount) external {\n"
                "-     (bool success, ) = msg.sender.call{value: amount}(\"\");\n"
                "-     balances[msg.sender] -= amount;\n"
                "+ function withdraw(uint256 amount) external nonReentrant {\n"
                "+     require(balances[msg.sender] >= amount, \"Insufficient balance\");\n"
                "+     balances[msg.sender] -= amount; // Effect before interaction\n"
                "+     (bool success, ) = msg.sender.call{value: amount}(\"\");\n"
                "+     require(success, \"Transfer failed\");\n"
                "  }"
            )
        elif "selfdestruct" in vuln_type.lower() or "access" in vuln_type.lower():
            return (
                "--- Original (Unprotected Privileged Action)\n"
                "+++ Patched (Strict Access Control)\n"
                "@@ -1,3 +1,4 @@\n"
                "- function destroyWallet(address payable recipient) external {\n"
                "+ function destroyWallet(address payable recipient) external onlyOwner {\n"
                "      selfdestruct(recipient);\n"
                "  }"
            )
        return (
            "// Apply standard defensive programming, input validation, and access control."
        )

ai_investigation_engine = AIInvestigationEngine()

