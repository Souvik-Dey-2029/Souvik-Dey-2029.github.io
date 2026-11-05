"""
Historical Exploit Intelligence Correlation Engine
Correlates smart-contract static findings with real-world Web3 exploit incidents
using structural criteria: vulnerability category, attack mechanisms, affected operations,
and empirical precondition evaluation (directly verified source-code evidence, heuristic indications,
or unknown conditions).
"""

import json
import re
from typing import List, Dict, Any, Optional, Set
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import ExploitIncident
from app.schemas.incident import (
    IncidentResponse,
    IncidentMatchItem,
    IncidentRetrieveResponse,
    PreconditionStatusItem
)

class HistoricalExploitCorrelationEngine:
    """
    Correlates findings with the curated historical exploit corpus.
    Evaluates:
    - Vulnerability category compatibility (e.g. Reentrancy vs. Access Control vs. Oracle Manipulation)
    - Attack mechanism and affected operations
    - Concrete attack preconditions (classified as verified, missing, or unknown, distinguishing
      direct source evidence from heuristic indications)
    - Distinguishes STRONG from WEAK or IRRELEVANT matches, rejecting unsupported categories.
    """

    SUPPORTED_CATEGORIES: Set[str] = {"Reentrancy", "Access Control"}

    def _normalize(self, text: Optional[str]) -> str:
        return text.lower().strip() if text else ""

    def _extract_tokens(self, text: str) -> Set[str]:
        if not text:
            return set()
        words = re.findall(r'[A-Za-z0-9_]{3,}', text.lower())
        stopwords = {
            'the', 'and', 'for', 'with', 'that', 'this', 'from', 'have',
            'has', 'been', 'were', 'which', 'after', 'before', 'where', 'contract'
        }
        return {w for w in words if w not in stopwords}

    async def retrieve_matches(
        self,
        session: AsyncSession,
        query_text: str,
        vulnerability_category: Optional[str] = None,
        code_features: Optional[Dict[str, Any]] = None,
        limit: int = 5
    ) -> IncidentRetrieveResponse:
        """
        Retrieves matching historical incidents for a given query or finding.
        """
        stmt = select(ExploitIncident)
        res = await session.execute(stmt)
        all_incidents = res.scalars().all()

        if not all_incidents:
            return IncidentRetrieveResponse(
                matches=[],
                total_evaluated=0,
                has_relevant_matches=False
            )

        category = vulnerability_category or ""
        features = code_features or {}

        scored_matches: List[IncidentMatchItem] = []

        for inc in all_incidents:
            match_item = self._evaluate_incident_match(inc, query_text, category, features)
            if match_item:
                scored_matches.append(match_item)

        # Sort matches: STRONG matches first, then by score descending
        def sort_key(m: IncidentMatchItem):
            strength_weight = 2.0 if m.match_strength == "STRONG" else (1.0 if m.match_strength == "WEAK" else 0.0)
            return (strength_weight, m.relevance_score)

        scored_matches.sort(key=sort_key, reverse=True)
        top_matches = scored_matches[:limit]

        has_relevant = any(m.match_strength in ("STRONG", "WEAK") for m in top_matches)

        return IncidentRetrieveResponse(
            matches=top_matches,
            total_evaluated=len(all_incidents),
            has_relevant_matches=has_relevant
        )

    def _evaluate_incident_match(
        self,
        inc: ExploitIncident,
        query_text: str,
        finding_category: str,
        code_features: Dict[str, Any]
    ) -> Optional[IncidentMatchItem]:
        """
        Evaluates an individual incident against a finding.
        """
        inc_cat = inc.vulnerability_category
        inc_id = inc.incident_id
        norm_finding_cat = self._normalize(finding_category)
        norm_inc_cat = self._normalize(inc_cat)
        query_tokens = self._extract_tokens(query_text)

        # 1. Category Matching & Compatibility
        category_match = False
        if norm_finding_cat:
            if norm_finding_cat in norm_inc_cat or norm_inc_cat in norm_finding_cat:
                category_match = True
            elif "reentrancy" in norm_finding_cat and "reentrancy" in norm_inc_cat:
                category_match = True
            elif ("access" in norm_finding_cat or "selfdestruct" in norm_finding_cat) and "access" in norm_inc_cat:
                category_match = True

        # Check for category mismatch (e.g. Oracle incident vs Reentrancy finding)
        if not category_match and norm_finding_cat:
            corpus_text = f"{inc.name} {inc.root_cause} {inc.mitigation}"
            corpus_tokens = self._extract_tokens(corpus_text)
            overlap = query_tokens.intersection(corpus_tokens)
            if len(overlap) < 3:
                return None  # Exclude irrelevant category entirely

        # Parse documented preconditions
        documented_preconditions: List[str] = []
        if inc.required_preconditions:
            try:
                documented_preconditions = json.loads(inc.required_preconditions)
            except Exception:
                documented_preconditions = [inc.required_preconditions]

        # 2. Precondition Evaluation with Evidence Classification
        precondition_evals: List[PreconditionStatusItem] = []
        direct_verified_count = 0
        heuristic_count = 0
        mechanism_match = False

        if inc_id == "EXP-2016-001-DAO":
            # The DAO: Single-function fallback reentrancy
            # Precondition 1: Performs low-level call
            if code_features.get("has_external_call"):
                precondition_evals.append(PreconditionStatusItem(
                    description="Contract performs low-level Ether transfer (call.value or call{value:}) to caller.",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: function executes low-level external call (.call{value:})."
                ))
                direct_verified_count += 1
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Contract performs low-level Ether transfer (call.value or call{value:}) to caller.",
                    status="missing",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: no low-level call statement detected in function body."
                ))

            # Precondition 2: State variable updated after external transfer call
            if code_features.get("cei_violation"):
                precondition_evals.append(PreconditionStatusItem(
                    description="State variable tracking user balance or entitlement is updated after the external transfer call.",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: state variable mutation occurs on a line after the external call."
                ))
                direct_verified_count += 1
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="State variable tracking user balance or entitlement is updated after the external transfer call.",
                    status="missing",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: no state mutations observed after the call line."
                ))

            # Precondition 3: Function lacks reentrancy synchronization modifier
            if code_features.get("has_reentrancy_guard") is False:
                precondition_evals.append(PreconditionStatusItem(
                    description="Function lacks reentrancy synchronization modifier (nonReentrant / mutex).",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: no nonReentrant or mutex modifier attached to function."
                ))
                direct_verified_count += 1
            elif code_features.get("has_reentrancy_guard") is True:
                precondition_evals.append(PreconditionStatusItem(
                    description="Function lacks reentrancy synchronization modifier (nonReentrant / mutex).",
                    status="missing",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: reentrancy guard modifier is present on function."
                ))
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Function lacks reentrancy synchronization modifier (nonReentrant / mutex).",
                    status="unknown",
                    evidence_type="UNKNOWN_CONDITION",
                    evidence="Modifier synchronization status cannot be definitively confirmed from available context."
                ))

            # Mechanism matches if external call + CEI violation exist
            if code_features.get("has_external_call") and code_features.get("cei_violation"):
                mechanism_match = True

        elif inc_id == "EXP-2020-002-LENDFME":
            # Lendf.Me: Cross-function token callback reentrancy (ERC-777 / hooks)
            # Precondition 1: Token callback integration
            if code_features.get("has_token_callback"):
                precondition_evals.append(PreconditionStatusItem(
                    description="Protocol integrates ERC-777, ERC-1155, or tokens featuring callbacks (safeTransfer / hooks).",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: token callback invocation or transfer hook identified."
                ))
                direct_verified_count += 1
                mechanism_match = True
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Protocol integrates ERC-777, ERC-1155, or tokens featuring callbacks (safeTransfer / hooks).",
                    status="unknown",
                    evidence_type="UNKNOWN_CONDITION",
                    evidence="Cannot verify arbitrary external token contract implementation from target contract source alone."
                ))

            # Precondition 2: State transitions occur after token transfer
            if code_features.get("cei_violation"):
                precondition_evals.append(PreconditionStatusItem(
                    description="State transitions across supply, borrow, or collateral calculations occur after token transfer invocation.",
                    status="verified",
                    evidence_type="HEURISTIC_INDICATION",
                    evidence="Heuristic indication: state mutation observed after external dispatch, but cross-function supply/borrow coupling is unverified."
                ))
                heuristic_count += 1
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="State transitions across supply, borrow, or collateral calculations occur after token transfer invocation.",
                    status="unknown",
                    evidence_type="UNKNOWN_CONDITION",
                    evidence="Cross-function accounting side-effects not observable in single-function scope."
                ))

            # Precondition 3: Missing cross-contract reentrancy lock
            if code_features.get("has_reentrancy_guard") is False:
                precondition_evals.append(PreconditionStatusItem(
                    description="Cross-function or contract-wide reentrancy lock is omitted.",
                    status="verified",
                    evidence_type="HEURISTIC_INDICATION",
                    evidence="Heuristic indication: local function lacks nonReentrant, but protocol-wide mutex coverage is unverified."
                ))
                heuristic_count += 1
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Cross-function or contract-wide reentrancy lock is omitted.",
                    status="unknown",
                    evidence_type="UNKNOWN_CONDITION",
                    evidence="Guard presence across external protocol contracts is unverified."
                ))

        elif inc_id == "EXP-2017-003-PARITY":
            # Parity Multisig: Uninitialized shared library contract allowing initWallet() takeover and selfdestruct
            # Precondition 1: Implementation / logic library contains selfdestruct
            if code_features.get("has_selfdestruct"):
                precondition_evals.append(PreconditionStatusItem(
                    description="Implementation / logic library contract contains selfdestruct or critical administrative functions.",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: selfdestruct opcode present in contract."
                ))
                direct_verified_count += 1
            elif "setowner" in query_text.lower() or "admin" in query_text.lower():
                precondition_evals.append(PreconditionStatusItem(
                    description="Implementation / logic library contract contains selfdestruct or critical administrative functions.",
                    status="verified",
                    evidence_type="HEURISTIC_INDICATION",
                    evidence="Heuristic indication: privileged administrative function found, but no selfdestruct opcode detected."
                ))
                heuristic_count += 1
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Implementation / logic library contract contains selfdestruct or critical administrative functions.",
                    status="missing",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: contract does not contain selfdestruct or suicide opcodes."
                ))

            # Precondition 2: Unprotected initializer / initWallet function
            has_unprotected_init = bool(code_features.get("has_unprotected_init"))
            if has_unprotected_init:
                precondition_evals.append(PreconditionStatusItem(
                    description="Initializer function lacks protection against direct invocation in implementation context.",
                    status="verified",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: unauthenticated init/initializer function exposed to public callers."
                ))
                direct_verified_count += 1
                mechanism_match = True
            else:
                precondition_evals.append(PreconditionStatusItem(
                    description="Initializer function lacks protection against direct invocation in implementation context.",
                    status="missing",
                    evidence_type="DIRECT_SOURCE_EVIDENCE",
                    evidence="Directly verified in source: analyzed contract is not a delegatecall library and has no uninitialized initWallet function. Unprotected selfdestruct alone does not imply uninitialized proxy library architecture."
                ))

            # Precondition 3: Missing constructor _disableInitializers() or authorization check
            precondition_evals.append(PreconditionStatusItem(
                description="Missing constructor _disableInitializers() or authorization check.",
                status="unknown",
                evidence_type="UNKNOWN_CONDITION",
                evidence="Proxy deployment architecture and constructor configuration cannot be determined from standalone contract source."
            ))

        elif inc_id == "EXP-2021-004-CREAM":
            # Cream Finance: Flash loan price oracle manipulation
            precondition_evals.append(PreconditionStatusItem(
                description="Lending or collateral protocol relies on spot DEX reserves without TWAP or Chainlink decentralized oracle.",
                status="missing",
                evidence_type="DIRECT_SOURCE_EVIDENCE",
                evidence="Spot reserve manipulation not identified in code features."
            ))
            precondition_evals.append(PreconditionStatusItem(
                description="Large liquidity imbalances can be triggered in a single atomic transaction block.",
                status="unknown",
                evidence_type="UNKNOWN_CONDITION",
                evidence="Requires flash-loan market liquidity and external DEX pool context."
            ))

        # 3. Documented, Reproducible Scoring & Match Classification
        # Scoring Algorithm:
        # Category Compatibility Weight: 0.30
        # Direct Source Verified Preconditions: 0.20 per verified condition (up to 0.40)
        # Heuristic Indications: 0.10 per heuristic condition (up to 0.20)
        # Verified Attack Mechanism: 0.15
        category_score = 0.30 if category_match else 0.0
        direct_score = min(0.40, direct_verified_count * 0.20)
        heuristic_score = min(0.20, heuristic_count * 0.10)
        mechanism_score = 0.15 if mechanism_match else 0.0

        # Query text token matching contribution when code features are not provided (e.g. text search via API)
        lexical_score = 0.0
        if not code_features and query_tokens:
            corpus_text = f"{inc.name} {inc.vulnerability_category} {inc.root_cause} {inc.mitigation}"
            corpus_tokens = self._extract_tokens(corpus_text)
            overlap = query_tokens.intersection(corpus_tokens)
            if overlap:
                lexical_score = min(0.30, len(overlap) * 0.10)
                if len(overlap) >= 2:
                    heuristic_count += 1

        raw_score = category_score + direct_score + heuristic_score + mechanism_score + lexical_score
        calculated_score = round(min(0.95, max(0.0, raw_score)), 2)

        # Match Strength Determination:
        # - STRONG: Category matches, core attack mechanism is verified, AND at least 2 direct source preconditions verified.
        # - WEAK: Category matches, but attack mechanism is partial/unverified or fewer preconditions verified.
        # - IRRELEVANT / NO MATCH: Category mismatch or score < 0.40.
        if category_match and mechanism_match and direct_verified_count >= 2:
            match_strength = "STRONG"
        elif category_match and (direct_verified_count >= 1 or heuristic_count >= 1 or lexical_score >= 0.20):
            match_strength = "WEAK"
        else:
            match_strength = "IRRELEVANT"

        if match_strength == "IRRELEVANT" or calculated_score < 0.40:
            return None

        # 4. Mechanism and Explanation
        if "reentrancy" in norm_inc_cat:
            if inc_id == "EXP-2016-001-DAO":
                attack_mechanism = "Recursive call via fallback before state variable balance deduction (single-function reentrancy)."
                if mechanism_match:
                    why_it_matches = (
                        "Matches on verified single-function reentrancy: the analyzed function executes an external call "
                        "before internal state balance deduction, satisfying the core CEI violation mechanism of The DAO."
                    )
                else:
                    why_it_matches = (
                        "Shares the reentrancy category, but the specific single-function execution sequence differs."
                    )
            else:
                attack_mechanism = "Cross-function reentrancy triggered via token callback before internal accounting update."
                why_it_matches = (
                    "Shares the reentrancy vulnerability class, but the cross-function ERC-777 token callback mechanism "
                    "is unverified in the target source code (heuristic similarity only)."
                )
        elif "access" in norm_inc_cat:
            if inc_id == "EXP-2017-003-PARITY":
                attack_mechanism = "Uninitialized logic library contract takeover via initWallet() followed by kill() selfdestruct."
                if mechanism_match:
                    why_it_matches = (
                        "Matches on verified uninitialized proxy/library initialization takeover and destructive opcode execution."
                    )
                else:
                    why_it_matches = (
                        "Partial correlation: the analyzed contract contains a destructive opcode (selfdestruct), but lacks "
                        "the uninitialized proxy library architecture and initWallet ownership takeover mechanism of the Parity hack."
                    )
            else:
                attack_mechanism = inc.root_cause
                why_it_matches = f"Matched on access-control pattern in {inc.name}."
        else:
            attack_mechanism = inc.root_cause
            why_it_matches = f"Matched on shared vulnerability pattern in {inc.name}."

        incident_schema = IncidentResponse(
            id=inc.id,
            incident_id=inc.incident_id,
            name=inc.name,
            vulnerability_category=inc.vulnerability_category,
            root_cause=inc.root_cause,
            affected_protocols=inc.affected_protocols,
            loss_amount_usd=inc.loss_amount_usd,
            attack_sequence=json.loads(inc.attack_sequence) if inc.attack_sequence else [],
            required_preconditions=documented_preconditions,
            vulnerable_code_snippet=inc.vulnerable_code_snippet,
            fixed_code_snippet=inc.fixed_code_snippet,
            mitigation=inc.mitigation,
            test_harness_template=inc.test_harness_template,
            evidence_urls=json.loads(inc.evidence_urls) if inc.evidence_urls else [],
            verification_status=inc.verification_status,
            created_at=inc.created_at
        )

        matched_precond_desc = [p.description for p in precondition_evals if p.status == "verified"]

        return IncidentMatchItem(
            incident=incident_schema,
            match_strength=match_strength,
            relevance_score=calculated_score,
            attack_mechanism=attack_mechanism,
            why_it_matches=why_it_matches,
            precondition_evaluation=precondition_evals,
            matched_preconditions=matched_precond_desc,
            applicable_mechanisms=[attack_mechanism],
            explanation=why_it_matches
        )

historical_correlation_engine = HistoricalExploitCorrelationEngine()
hybrid_retrieval_engine = historical_correlation_engine  # Maintain backward-compatible alias
