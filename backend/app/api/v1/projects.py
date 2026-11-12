from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Contract, Analysis
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/projects", tags=["Projects"])

@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Lists all projects owned by the authenticated user.
    """
    query = select(Project).where(Project.user_id == current_user.user_id).order_by(Project.created_at.desc())
    result = await db.execute(query)
    projects = list(result.scalars().all())

    # In public demo mode, auto-provision an isolated demo project so scan submission is instant
    if not projects and current_user.role == "demo":
        demo_project = Project(
            user_id=current_user.user_id,
            name="Public Security Audit Workspace",
            description="Automated Slither & AST Audit Workspace (Public Demo)"
        )
        db.add(demo_project)
        await db.commit()
        await db.refresh(demo_project)
        projects = [demo_project]

    response_list: List[ProjectResponse] = []
    for proj in projects:
        # Count contracts
        c_count_query = select(func.count(Contract.id)).where(Contract.project_id == proj.id)
        c_count_res = await db.execute(c_count_query)
        contract_count = c_count_res.scalar_one_or_none() or 0

        # Count analyses
        a_count_query = select(func.count(Analysis.id)).where(Analysis.project_id == proj.id)
        a_count_res = await db.execute(a_count_query)
        analysis_count = a_count_res.scalar_one_or_none() or 0

        response_list.append(
            ProjectResponse(
                id=proj.id,
                user_id=proj.user_id,
                name=proj.name,
                description=proj.description,
                created_at=proj.created_at,
                updated_at=proj.updated_at,
                contract_count=contract_count,
                analysis_count=analysis_count
            )
        )

    return response_list

@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Creates a new project for the authenticated user.
    """
    new_project = Project(
        user_id=current_user.user_id,
        name=project_in.name,
        description=project_in.description
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)

    return ProjectResponse(
        id=new_project.id,
        user_id=new_project.user_id,
        name=new_project.name,
        description=new_project.description,
        created_at=new_project.created_at,
        updated_at=new_project.updated_at,
        contract_count=0,
        analysis_count=0
    )

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves project details after verifying user ownership.
    """
    query = select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.user_id
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you do not have permission to view it."
        )

    c_count = (await db.execute(select(func.count(Contract.id)).where(Contract.project_id == project.id))).scalar_one_or_none() or 0
    a_count = (await db.execute(select(func.count(Analysis.id)).where(Analysis.project_id == project.id))).scalar_one_or_none() or 0

    return ProjectResponse(
        id=project.id,
        user_id=project.user_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        contract_count=c_count,
        analysis_count=a_count
    )

@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_in: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Updates an existing project name or description.
    """
    query = select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.user_id
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you do not have permission to update it."
        )

    if project_in.name is not None:
        project.name = project_in.name
    if project_in.description is not None:
        project.description = project_in.description

    await db.commit()
    await db.refresh(project)

    c_count = (await db.execute(select(func.count(Contract.id)).where(Contract.project_id == project.id))).scalar_one_or_none() or 0
    a_count = (await db.execute(select(func.count(Analysis.id)).where(Analysis.project_id == project.id))).scalar_one_or_none() or 0

    return ProjectResponse(
        id=project.id,
        user_id=project.user_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        contract_count=c_count,
        analysis_count=a_count
    )

@router.delete("/{project_id}", response_model=MessageResponse)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Deletes a project and all associated contracts and analyses.
    """
    query = select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.user_id
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you do not have permission to delete it."
        )

    await db.delete(project)
    await db.commit()

    return MessageResponse(message=f"Project '{project.name}' successfully deleted.")

