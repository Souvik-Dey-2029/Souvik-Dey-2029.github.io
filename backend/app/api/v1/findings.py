from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Analysis, Finding
from app.schemas.finding import FindingResponse

router = APIRouter(prefix="/findings", tags=["Findings"])

class StatusUpdate(BaseModel):
    verification_status: str

@router.get("", response_model=List[FindingResponse])
async def list_findings(
    project_id: Optional[str] = Query(None),
    analysis_id: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    verification_status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Lists security findings across analyses with optional filters.
    """
    query = (
        select(Finding)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .where(Project.user_id == current_user.user_id)
    )

    if project_id:
        query = query.where(Analysis.project_id == project_id)
    if analysis_id:
        query = query.where(Finding.analysis_id == analysis_id)
    if severity:
        query = query.where(Finding.severity == severity.lower())
    if verification_status:
        query = query.where(Finding.verification_status == verification_status.lower())

    query = query.order_by(Finding.created_at.desc())
    result = await db.execute(query)
    findings = result.scalars().all()

    return [
        FindingResponse(
            id=f.id,
            analysis_id=f.analysis_id,
            title=f.title,
            vulnerability_type=f.vulnerability_type,
            severity=f.severity,
            description=f.description,
            file_path=f.file_path,
            line_number=f.line_number,
            line_start=f.line_start,
            line_end=f.line_end,
            verification_status=f.verification_status,
            attack_preconditions=f.attack_preconditions,
            remediation_guidance=f.remediation_guidance,
            historical_reference=f.historical_reference,
            detector_id=f.detector_id,
            analyzer=f.analyzer,
            affected_contract=f.affected_contract,
            affected_function=f.affected_function,
            created_at=f.created_at
        )
        for f in findings
    ]

@router.get("/{finding_id}", response_model=FindingResponse)
async def get_finding(
    finding_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves detailed information for a single finding.
    """
    query = (
        select(Finding)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .where(
            Finding.id == finding_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    f = result.scalar_one_or_none()
    if not f:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found or access denied."
        )

    return FindingResponse(
        id=f.id,
        analysis_id=f.analysis_id,
        title=f.title,
        vulnerability_type=f.vulnerability_type,
        severity=f.severity,
        description=f.description,
        file_path=f.file_path,
        line_number=f.line_number,
        line_start=f.line_start,
        line_end=f.line_end,
        verification_status=f.verification_status,
        attack_preconditions=f.attack_preconditions,
        remediation_guidance=f.remediation_guidance,
        historical_reference=f.historical_reference,
        detector_id=f.detector_id,
        analyzer=f.analyzer,
        affected_contract=f.affected_contract,
        affected_function=f.affected_function,
        created_at=f.created_at
    )

@router.patch("/{finding_id}/status", response_model=FindingResponse)
async def update_finding_status(
    finding_id: str,
    update: StatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Updates the verification status of a finding (e.g. verified, disproved, needs_review).
    """
    query = (
        select(Finding)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .where(
            Finding.id == finding_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    f = result.scalar_one_or_none()
    if not f:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found or access denied."
        )

    f.verification_status = update.verification_status
    await db.commit()
    await db.refresh(f)

    return FindingResponse(
        id=f.id,
        analysis_id=f.analysis_id,
        title=f.title,
        vulnerability_type=f.vulnerability_type,
        severity=f.severity,
        description=f.description,
        file_path=f.file_path,
        line_number=f.line_number,
        line_start=f.line_start,
        line_end=f.line_end,
        verification_status=f.verification_status,
        attack_preconditions=f.attack_preconditions,
        remediation_guidance=f.remediation_guidance,
        historical_reference=f.historical_reference,
        detector_id=f.detector_id,
        analyzer=f.analyzer,
        affected_contract=f.affected_contract,
        affected_function=f.affected_function,
        created_at=f.created_at
    )

