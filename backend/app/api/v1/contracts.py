from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Contract
from app.schemas.contract import ContractResponse
from app.services.storage import storage_service

router = APIRouter(prefix="/contracts", tags=["Contracts"])

# Maximum file size 5MB for Solidity source files
MAX_FILE_SIZE = 5 * 1024 * 1024

@router.post("/upload", response_model=ContractResponse, status_code=status.HTTP_201_CREATED)
async def upload_contract(
    project_id: str = Form(...),
    compiler_version: str = Form("0.8.20"),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Uploads a Solidity contract file and attaches it to an authenticated user's project.
    """
    # 1. Verify project ownership
    project_query = select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.user_id
    )
    result = await db.execute(project_query)
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you lack permission to add contracts to it."
        )

    # 2. Validate file name and extension
    filename = file.filename or "Contract.sol"
    if not filename.endswith(".sol"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Solidity (.sol) source files are supported."
        )

    # 3. Read and check file content size
    content_bytes = await file.read()
    if len(content_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Contract file exceeds the maximum allowed size (5MB)."
        )

    # Decode source text for analysis and syntax highlighting
    try:
        source_code = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        source_code = content_bytes.decode("latin-1", errors="replace")

    # 4. Save to private storage (Supabase private bucket contracts or local fallback)
    storage_path = await storage_service.save_contract_file(
        project_id, filename, content_bytes, user_id=current_user.user_id
    )

    clean_contract_name = filename.replace(".sol", "")

    # 5. Create database record in PostgreSQL
    new_contract = Contract(
        project_id=project_id,
        user_id=current_user.user_id,
        contract_name=clean_contract_name,
        file_name=filename,
        storage_path=storage_path,
        solidity_version=compiler_version,
        source_code=source_code,
        source_size=len(content_bytes)
    )
    db.add(new_contract)
    await db.commit()
    await db.refresh(new_contract)

    return ContractResponse(
        id=new_contract.id,
        project_id=new_contract.project_id,
        name=new_contract.file_name,
        storage_path=new_contract.storage_path,
        compiler_version=new_contract.solidity_version,
        source_code=new_contract.source_code,
        created_at=new_contract.uploaded_at
    )

@router.get("/{contract_id}", response_model=ContractResponse)
async def get_contract(
    contract_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves contract details, verifying ownership through its associated project.
    """
    query = (
        select(Contract)
        .join(Project, Project.id == Contract.project_id)
        .where(
            Contract.id == contract_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    contract = result.scalar_one_or_none()

    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found or access denied."
        )

    return ContractResponse(
        id=contract.id,
        project_id=contract.project_id,
        name=contract.file_name,
        storage_path=contract.storage_path,
        compiler_version=contract.solidity_version,
        source_code=contract.source_code,
        created_at=contract.uploaded_at
    )

@router.get("", response_model=List[ContractResponse])
async def list_contracts_for_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Lists all contracts for a specific project verified by user ownership.
    """
    # Verify project belongs to current user
    p_check = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.user_id
        )
    )
    if not p_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied."
        )

    query = select(Contract).where(Contract.project_id == project_id).order_by(Contract.uploaded_at.desc())
    result = await db.execute(query)
    contracts = result.scalars().all()

    return [
        ContractResponse(
            id=c.id,
            project_id=c.project_id,
            name=c.file_name,
            storage_path=c.storage_path,
            compiler_version=c.solidity_version,
            source_code=c.source_code,
            created_at=c.uploaded_at
        )
        for c in contracts
    ]
