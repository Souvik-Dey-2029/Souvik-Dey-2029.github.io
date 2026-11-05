import pytest
from app.services.retrieval_engine import historical_correlation_engine
from app.services.exploit_corpus import seed_incident_corpus
from app.core.database import AsyncSessionLocal, init_db

@pytest.mark.asyncio
async def test_strong_incident_match_reentrancy():
    """
    STRONG match:
    - Same category ('Reentrancy').
    - Core single-function CEI violation mechanism is verified by direct source evidence.
    - Relevance score is dynamically calculated (0.30 category + 0.40 direct evidence + 0.15 mechanism = 0.85).
    - Match strength is 'STRONG', root cause and attack mechanism populated.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        code_features = {
            "has_external_call": True,
            "cei_violation": True,
            "has_reentrancy_guard": False
        }
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Potential Reentrancy in withdraw CEI Violation external call before balance deduction",
            vulnerability_category="Reentrancy",
            code_features=code_features,
            limit=2
        )
        assert res.has_relevant_matches is True
        assert len(res.matches) >= 1
        top = res.matches[0]
        assert top.incident.incident_id == "EXP-2016-001-DAO"
        assert top.match_strength == "STRONG"
        assert top.relevance_score == 0.85
        assert "Checks-Effects-Interactions" in top.incident.root_cause
        assert "Recursive call" in top.attack_mechanism
        assert len(top.why_it_matches) > 10

        # Check preconditions evaluation distinguishes direct source evidence
        direct_preconditions = [p for p in top.precondition_evaluation if p.evidence_type == "DIRECT_SOURCE_EVIDENCE" and p.status == "verified"]
        assert len(direct_preconditions) >= 2

@pytest.mark.asyncio
async def test_weak_incident_match_heuristic():
    """
    WEAK match:
    - Same category ('Reentrancy' for Lendf.Me), but token callback and cross-contract preconditions
      are unverified in local source and marked as HEURISTIC_INDICATION or UNKNOWN_CONDITION.
    - Match strength is 'WEAK', relevance score is moderate (0.30 category + 0.20 heuristic = 0.50).
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        code_features = {
            "has_external_call": False,
            "cei_violation": True,
            "has_token_callback": False
        }
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Cross-contract token callback reentrancy hook",
            vulnerability_category="Reentrancy",
            code_features=code_features,
            limit=3
        )
        assert res.has_relevant_matches is True
        lendf = next((m for m in res.matches if m.incident.incident_id == "EXP-2020-002-LENDFME"), None)
        assert lendf is not None
        assert lendf.match_strength == "WEAK"
        assert lendf.relevance_score == 0.40
        assert "unverified in the target source code" in lendf.why_it_matches

@pytest.mark.asyncio
async def test_parity_unprotected_selfdestruct_downgraded_without_library_takeover():
    """
    Parity Multisig review:
    An unprotected selfdestruct alone must NOT imply that the analyzed contract
    has the same uninitialized library / initWallet ownership failure.
    If has_unprotected_init is False:
    - Precondition for initWallet is MISSING with clear source explanation.
    - Match is DOWNGRADED from STRONG to WEAK.
    - Rationale explicitly states that the uninitialized proxy library architecture is absent.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        code_features = {
            "has_selfdestruct": True,
            "is_unprotected": True,
            "has_unprotected_init": False  # analyzed contract does NOT have initWallet / uninitialized proxy library
        }
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Unprotected selfdestruct in destroyWallet",
            vulnerability_category="Access Control",
            code_features=code_features,
            limit=2
        )
        assert res.has_relevant_matches is True
        parity = next((m for m in res.matches if m.incident.incident_id == "EXP-2017-003-PARITY"), None)
        assert parity is not None
        # MUST BE DOWNGRADED TO WEAK because the mechanism (uninitialized library takeover) is not established
        assert parity.match_strength == "WEAK"
        assert parity.relevance_score == 0.50

        # Precondition for initializer is marked missing
        init_precond = next(p for p in parity.precondition_evaluation if "initializer" in p.description.lower())
        assert init_precond.status == "missing"
        assert "not a delegatecall library" in init_precond.evidence

        # Explanation clarifies that it lacks the Parity library takeover mechanism
        assert "lacks the uninitialized proxy library architecture" in parity.why_it_matches

@pytest.mark.asyncio
async def test_parity_strong_match_when_init_and_selfdestruct_present():
    """
    Parity Multisig reaches STRONG only when both selfdestruct AND unprotected initializer are present.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        code_features = {
            "has_selfdestruct": True,
            "is_unprotected": True,
            "has_unprotected_init": True
        }
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Unprotected selfdestruct and initWallet in library",
            vulnerability_category="Access Control",
            code_features=code_features,
            limit=2
        )
        parity = next((m for m in res.matches if m.incident.incident_id == "EXP-2017-003-PARITY"), None)
        assert parity is not None
        assert parity.match_strength == "STRONG"
        assert parity.relevance_score >= 0.80

@pytest.mark.asyncio
async def test_irrelevant_category_filtered_out():
    """
    Unsupported/irrelevant incident categories are NOT returned as matches for unrelated findings.
    E.g. Oracle Manipulation (Cream Finance) must not match an Access Control or Reentrancy finding.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Unprotected selfdestruct and owner setter",
            vulnerability_category="Access Control",
            code_features={"has_selfdestruct": True},
            limit=4
        )
        matched_ids = [m.incident.incident_id for m in res.matches]
        assert "EXP-2021-004-CREAM" not in matched_ids

@pytest.mark.asyncio
async def test_empty_incident_results_when_no_match():
    """
    When nothing sufficiently matches, engine returns empty matches and has_relevant_matches=False.
    """
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_incident_corpus(session)
        res = await historical_correlation_engine.retrieve_matches(
            session=session,
            query_text="Compiler assembly memory alignment layout offset",
            vulnerability_category="Compiler Bug",
            code_features={},
            limit=3
        )
        assert len(res.matches) == 0
        assert res.has_relevant_matches is False
