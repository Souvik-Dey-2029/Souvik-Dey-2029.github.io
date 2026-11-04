import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import ExploitIncident
from app.schemas.incident import (
    IncidentResponse,
    IncidentRetrieveRequest,
    IncidentRetrieveResponse
)
from app.services.retrieval_engine import hybrid_retrieval_engine
from app.services.exploit_corpus import seed_incident_corpus

router = APIRouter(prefix="/incidents", tags=["Exploit Corpus"])

def _to_incident_response(inc: ExploitIncident) -> IncidentResponse:
    return IncidentResponse(
        id=inc.id,
        incident_id=inc.incident_id,
        name=inc.name,
        vulnerability_category=inc.vulnerability_category,
        root_cause=inc.root_cause,
        affected_protocols=inc.affected_protocols,
        loss_amount_usd=inc.loss_amount_usd,
        attack_sequence=json.loads(inc.attack_sequence) if inc.attack_sequence else [],
        required_preconditions=json.loads(inc.required_preconditions) if inc.required_preconditions else [],
        vulnerable_code_snippet=inc.vulnerable_code_snippet,
        fixed_code_snippet=inc.fixed_code_snippet,
        mitigation=inc.mitigation,
        test_harness_template=inc.test_harness_template,
        evidence_urls=json.loads(inc.evidence_urls) if inc.evidence_urls else [],
        verification_status=inc.verification_status,
        created_at=inc.created_at
    )

@router.get("", response_model=List[IncidentResponse])
async def list_incidents(
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Lists historical Web3 exploit incidents with optional vulnerability category filtering.
    """
    await seed_incident_corpus(db)
    query = select(ExploitIncident)
    if category:
        query = query.where(ExploitIncident.vulnerability_category.ilike(f"%{category}%"))
    if search:
        query = query.where(
            ExploitIncident.name.ilike(f"%{search}%") |
            ExploitIncident.root_cause.ilike(f"%{search}%") |
            ExploitIncident.affected_protocols.ilike(f"%{search}%")
        )
    query = query.order_by(ExploitIncident.created_at.desc())
    result = await db.execute(query)
    incidents = result.scalars().all()
    return [_to_incident_response(i) for i in incidents]

@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident(
    incident_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves full details, root cause, preconditions, and proof-of-concept harness for a specific incident.
    """
    await seed_incident_corpus(db)
    query = select(ExploitIncident).where(
        (ExploitIncident.id == incident_id) | (ExploitIncident.incident_id == incident_id)
    )
    result = await db.execute(query)
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exploit incident not found in corpus."
        )
    return _to_incident_response(incident)

@router.post("/retrieve", response_model=IncidentRetrieveResponse)
async def retrieve_relevant_incidents(
    req: IncidentRetrieveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Performs dynamic hybrid retrieval (BM25 lexical + semantic ranking) against the corpus.
    """
    await seed_incident_corpus(db)
    return await hybrid_retrieval_engine.retrieve_matches(
        session=db,
        query_text=req.query,
        vulnerability_category=req.vulnerability_category,
        limit=req.limit
    )

