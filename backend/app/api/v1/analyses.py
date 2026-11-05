import asyncio
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Contract, Analysis, AnalysisJob, Finding
from app.schemas.analysis import (
    AnalysisCreate,
    AnalysisResponse,
    AnalysisStatusResponse,
    JobStatusResponse
)
from app.services.analysis_engine import analysis_engine

router = APIRouter(prefix="/analyses", tags=["Analyses"])

@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    analysis_in: AnalysisCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Creates an analysis run and queues background security inspection.
    """
    # 1. Verify project ownership
    p_check = await db.execute(
        select(Project).where(
            Project.id == analysis_in.project_id,
            Project.user_id == current_user.user_id
        )
    )
    if not p_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied."
        )

    # 2. Verify contract belongs to project
    c_check = await db.execute(
        select(Contract).where(
            Contract.id == analysis_in.contract_id,
            Contract.project_id == analysis_in.project_id
        )
    )
    if not c_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found in the designated project."
        )

    # 3. Create Analysis entity
    new_analysis = Analysis(
        project_id=analysis_in.project_id,
        contract_id=analysis_in.contract_id,
        status="pending",
        analysis_type=analysis_in.analysis_type
    )
    db.add(new_analysis)
    await db.commit()
    await db.refresh(new_analysis)

    # 4. Create AnalysisJob entity
    new_job = AnalysisJob(
        analysis_id=new_analysis.id,
        status="queued",
        progress=0,
        current_stage="Queued for analysis"
    )
    db.add(new_job)
    await db.commit()
    await db.refresh(new_job)

    # 5. Enqueue background analysis worker
    background_tasks.add_task(analysis_engine.execute_analysis_job, new_analysis.id)

    return AnalysisResponse(
        id=new_analysis.id,
        project_id=new_analysis.project_id,
        contract_id=new_analysis.contract_id,
        status=new_analysis.status,
        analysis_type=new_analysis.analysis_type,
        summary=new_analysis.summary,
        error_message=new_analysis.error_message,
        started_at=new_analysis.started_at,
        completed_at=new_analysis.completed_at,
        created_at=new_analysis.created_at,
        job=JobStatusResponse(
            id=new_job.id,
            status=new_job.status,
            progress=new_job.progress,
            current_stage=new_job.current_stage,
            error_message=new_job.error_message
        )
    )

@router.get("/{analysis_id}/status", response_model=AnalysisStatusResponse)
async def get_analysis_status(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns current progress and stage for an active analysis.
    """
    query = (
        select(Analysis)
        .join(Project, Project.id == Analysis.project_id)
        .where(
            Analysis.id == analysis_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found or access denied."
        )

    # Fetch job info
    job_query = select(AnalysisJob).where(AnalysisJob.analysis_id == analysis_id)
    job_res = await db.execute(job_query)
    job = job_res.scalar_one_or_none()

    # Count findings
    f_count = (await db.execute(select(func.count(Finding.id)).where(Finding.analysis_id == analysis_id))).scalar_one_or_none() or 0

    return AnalysisStatusResponse(
        analysis_id=analysis.id,
        status=analysis.status,
        progress=job.progress if job else (100 if analysis.status == "completed" else 0),
        current_stage=job.current_stage if job else ("Completed" if analysis.status == "completed" else "Pending"),
        findings_count=f_count,
        summary=analysis.summary,
        error_message=analysis.error_message
    )

@router.get("", response_model=List[AnalysisResponse])
async def list_analyses(
    project_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Lists analyses belonging to the authenticated user.
    """
    query = (
        select(Analysis)
        .join(Project, Project.id == Analysis.project_id)
        .where(Project.user_id == current_user.user_id)
    )
    if project_id:
        query = query.where(Analysis.project_id == project_id)

    query = query.order_by(Analysis.created_at.desc())
    result = await db.execute(query)
    analyses = result.scalars().all()

    response: List[AnalysisResponse] = []
    for a in analyses:
        job_res = await db.execute(select(AnalysisJob).where(AnalysisJob.analysis_id == a.id))
        job = job_res.scalar_one_or_none()
        job_schema = JobStatusResponse(
            id=job.id,
            status=job.status,
            progress=job.progress,
            current_stage=job.current_stage,
            error_message=job.error_message
        ) if job else None

        response.append(
            AnalysisResponse(
                id=a.id,
                project_id=a.project_id,
                contract_id=a.contract_id,
                status=a.status,
                analysis_type=a.analysis_type,
                summary=a.summary,
                error_message=a.error_message,
                started_at=a.started_at,
                completed_at=a.completed_at,
                created_at=a.created_at,
                job=job_schema
            )
        )

    return response

