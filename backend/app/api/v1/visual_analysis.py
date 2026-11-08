"""
Visual Security Explorer API Router
Provides multi-file Solidity project ingestion, ZIP archives,
Slither analysis execution, graph topology, attack paths, and review status.
All project data, contracts, analyses, findings, and review statuses are
durably persisted in the database with strict authentication and project ownership enforcement.
"""

import os
import shutil
import tempfile
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import get_db
from app.models.entities import (
    Project,
    Contract,
    Analysis,
    Finding,
    VisualAnalysisArtifact,
    FindingReviewStatus,
    generate_uuid,
    get_utc_now
)
from app.security.auth import get_current_user, AuthenticatedUser
from app.services.ingestion_manager import IngestionManager, IngestionSecurityError
from app.services.slither_runner import SlitherIntegrationService
from app.services.solidity_ast import SolidityCodeIntelligence
from app.services.graph_engine import GraphEngine

router = APIRouter(prefix="/visual-analysis", tags=["Visual Security Explorer"])

VALID_STATUSES = {
    "OPEN",
    "UNDER_REVIEW",
    "FIXED_PENDING_VERIFICATION",
    "VERIFIED_FIXED",
    "ACCEPTED_RISK",
}

class CreateProjectRequest(BaseModel):
    name: str
    description: Optional[str] = None

class SourceFileInput(BaseModel):
    file_name: str
    relative_path: Optional[str] = None
    source_code: str

class SubmitSourcesRequest(BaseModel):
    files: List[SourceFileInput]

class FindingStatusUpdate(BaseModel):
    status: str = Field(..., description="OPEN, UNDER_REVIEW, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK")
    notes: Optional[str] = None


async def verify_project_ownership(project_id: str, user_id: str, db: AsyncSession) -> Project:
    """Verifies that the project exists and belongs to the authenticated user."""
    stmt = select(Project).where(Project.id == project_id)
    res = await db.execute(stmt)
    project = res.scalars().first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    if project.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: you do not have permission to access this project."
        )
    return project


@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_visual_project(
    req: CreateProjectRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    trimmed_name = req.name.strip()
    if not trimmed_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Project name cannot be empty.")

    project_id = generate_uuid()
    db_project = Project(
        id=project_id,
        user_id=current_user.user_id,
        name=trimmed_name,
        description=req.description,
        language="solidity",
        default_branch="main"
    )
    db.add(db_project)
    await db.commit()
    await db.refresh(db_project)

    return {
        "id": db_project.id,
        "name": db_project.name,
        "description": db_project.description,
        "user_id": db_project.user_id,
        "files": [],
        "framework": "standalone",
        "findings": [],
        "graph": None,
        "attack_paths": [],
        "status": "initialized",
        "created_at": db_project.created_at.isoformat()
    }


@router.post("/projects/{project_id}/upload-zip")
async def upload_project_zip(
    project_id: str,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = await verify_project_ownership(project_id, current_user.user_id, db)

    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .zip files are supported.")

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp_zip:
        content = await file.read()
        tmp_zip.write(content)
        tmp_zip_path = tmp_zip.name

    with tempfile.TemporaryDirectory() as extract_dir:
        try:
            extracted_files = IngestionManager.extract_zip_safely(tmp_zip_path, extract_dir)
            discovered = IngestionManager.discover_solidity_files(extract_dir)
            framework_info = IngestionManager.detect_project_structure(extract_dir)
        except IngestionSecurityError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Archive security check failed: {str(e)}")
        finally:
            if os.path.exists(tmp_zip_path):
                os.remove(tmp_zip_path)

    if not discovered:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No Solidity source files (.sol) found in the uploaded archive.")

    # Persist discovered files as Contract entities in the database
    # Clear any previous uploaded contracts for this project
    existing_contracts_stmt = select(Contract).where(Contract.project_id == project_id)
    res = await db.execute(existing_contracts_stmt)
    for ec in res.scalars().all():
        await db.delete(ec)

    for item in discovered:
        db_contract = Contract(
            id=generate_uuid(),
            project_id=project_id,
            user_id=current_user.user_id,
            contract_name=item["relative_path"].split("/")[-1].replace(".sol", ""),
            file_name=item["relative_path"].split("/")[-1],
            storage_path=item["relative_path"],
            solidity_version="0.8.20",
            source_size=item.get("size_bytes", 0),
            source_code=item.get("source_code", "")
        )
        db.add(db_contract)

    await db.commit()

    return {
        "project_id": project_id,
        "files_count": len(discovered),
        "framework": framework_info["framework"],
        "files": [{"relative_path": d["relative_path"], "size_bytes": d["size_bytes"]} for d in discovered]
    }


@router.post("/projects/{project_id}/sources")
async def submit_sources(
    project_id: str,
    req: SubmitSourcesRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = await verify_project_ownership(project_id, current_user.user_id, db)

    if not req.files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one source file must be provided.")

    # Remove existing contracts for this project
    existing_contracts_stmt = select(Contract).where(Contract.project_id == project_id)
    res = await db.execute(existing_contracts_stmt)
    for ec in res.scalars().all():
        await db.delete(ec)

    files_data = []
    for f in req.files:
        rel_path = f.relative_path or f.file_name
        cleaned_source = f.source_code
        db_contract = Contract(
            id=generate_uuid(),
            project_id=project_id,
            user_id=current_user.user_id,
            contract_name=f.file_name.replace(".sol", ""),
            file_name=f.file_name,
            storage_path=rel_path,
            solidity_version="0.8.20",
            source_size=len(cleaned_source.encode("utf-8")),
            source_code=cleaned_source
        )
        db.add(db_contract)
        files_data.append({
            "file_name": f.file_name,
            "relative_path": rel_path,
            "size_bytes": len(cleaned_source.encode("utf-8")),
        })

    await db.commit()

    return {
        "project_id": project_id,
        "files_count": len(files_data),
        "files": files_data
    }


@router.post("/projects/{project_id}/analyze")
async def trigger_visual_analysis(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = await verify_project_ownership(project_id, current_user.user_id, db)

    # Fetch stored contracts
    contracts_res = await db.execute(select(Contract).where(Contract.project_id == project_id))
    contracts = contracts_res.scalars().all()
    if not contracts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No source files uploaded.")

    files = [
        {
            "id": c.id,
            "file_name": c.file_name,
            "relative_path": c.storage_path,
            "source_code": c.source_code or "",
            "size_bytes": c.source_size or len((c.source_code or "").encode("utf-8"))
        }
        for c in contracts
    ]

    # Create new durable Analysis record (preserves full analysis history)
    analysis_id = generate_uuid()
    db_analysis = Analysis(
        id=analysis_id,
        project_id=project_id,
        contract_id=contracts[0].id,
        user_id=current_user.user_id,
        status="running",
        analysis_type="visual_security_explorer",
        started_at=get_utc_now()
    )
    db.add(db_analysis)
    await db.commit()

    # 1. Dependency Resolution
    dep_info = IngestionManager.resolve_dependencies(files)

    # 2. Slither & AST Static Analysis
    all_findings_dicts = []
    slither_service = SlitherIntegrationService()
    code_intel = SolidityCodeIntelligence()

    with tempfile.TemporaryDirectory() as work_dir:
        # Write files preserving relative hierarchy
        for f in files:
            dest = os.path.join(work_dir, f["relative_path"])
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8") as out:
                out.write(f["source_code"])

        # Run Slither across project files
        try:
            for f in files:
                slither_res = slither_service.analyze_source(
                    f["source_code"],
                    filename=f["relative_path"],
                    compiler_version="0.8.20",
                    target_dir=work_dir
                )
                if slither_res and slither_res.findings:
                    for nf in slither_res.findings:
                        all_findings_dicts.append({
                            "id": generate_uuid(),
                            "title": nf.title,
                            "vulnerability_type": nf.vulnerability_type,
                            "severity": nf.severity,
                            "description": nf.description,
                            "source_location": nf.source_location,
                            "line_start": nf.line_start,
                            "line_end": nf.line_end,
                            "evidence": nf.evidence,
                            "recommendation": nf.recommendation,
                            "confidence": nf.confidence,
                            "contract_name": nf.affected_contract,
                            "function_name": nf.affected_function,
                            "file_path": f["relative_path"],
                            "contract_id": f["id"],
                            "detector_id": nf.detector_id,
                            "analyzer": "Slither"
                        })
        except Exception:
            pass

        # Also inspect structural CEI and dangerous operations
        for f in files:
            structures = code_intel.parse(f["source_code"])
            for contract in structures:
                for func in contract.functions:
                    if func.cei_violation:
                        all_findings_dicts.append({
                            "id": generate_uuid(),
                            "title": f"Reentrancy CEI Violation in {contract.name}.{func.name}()",
                            "vulnerability_type": "reentrancy",
                            "severity": "high",
                            "description": f"State variables modified after external interaction in function {func.name}",
                            "source_location": f"{f['relative_path']}:{func.start_line}",
                            "line_start": func.start_line,
                            "line_end": func.end_line,
                            "evidence": "State writes detected after low-level external call without reentrancy guard.",
                            "recommendation": "Adopt Checks-Effects-Interactions (CEI) pattern or use OpenZeppelin ReentrancyGuard.",
                            "confidence": 0.95,
                            "contract_name": contract.name,
                            "function_name": func.name,
                            "file_path": f["relative_path"],
                            "contract_id": f["id"],
                            "detector_id": "cei-violation",
                            "analyzer": "StructuralIntelligence"
                        })
                    for op in func.dangerous_ops:
                        all_findings_dicts.append({
                            "id": generate_uuid(),
                            "title": f"Dangerous Opcode {op.op_type} in {contract.name}.{func.name}()",
                            "vulnerability_type": "access_control" if op.op_type == "selfdestruct" else "tx_origin",
                            "severity": "critical" if op.op_type == "selfdestruct" else "medium",
                            "description": f"Potentially unprotected dangerous operation {op.op_type} on line {op.line_number}",
                            "source_location": f"{f['relative_path']}:{op.line_number}",
                            "line_start": op.line_number,
                            "line_end": op.line_number,
                            "evidence": op.raw_statement,
                            "recommendation": "Restrict execution with access control modifier or remove deprecated opcode.",
                            "confidence": 0.9,
                            "contract_name": contract.name,
                            "function_name": func.name,
                            "file_path": f["relative_path"],
                            "contract_id": f["id"],
                            "detector_id": f"dangerous-op-{op.op_type}",
                            "analyzer": "StructuralIntelligence"
                        })

    # 3. Build Security Graph
    graph = GraphEngine.build_security_graph(files, all_findings_dicts, dep_info)

    # 4. Generate Attack Paths
    attack_paths = GraphEngine.generate_attack_paths(all_findings_dicts, graph)

    # 5. Persist Findings to Database
    for fd in all_findings_dicts:
        db_finding = Finding(
            id=fd["id"],
            analysis_id=analysis_id,
            contract_id=fd.get("contract_id"),
            user_id=current_user.user_id,
            title=fd["title"],
            vulnerability_type=fd["vulnerability_type"],
            severity=fd["severity"].lower(),
            description=fd["description"],
            source_location=fd.get("source_location"),
            line_start=fd.get("line_start"),
            line_end=fd.get("line_end"),
            evidence=fd.get("evidence"),
            recommendation=fd.get("recommendation"),
            confidence=fd.get("confidence", 1.0)
        )
        db.add(db_finding)

    # 6. Persist Visual Analysis Artifact (graph, attack paths, dependency info)
    artifact = VisualAnalysisArtifact(
        id=generate_uuid(),
        project_id=project_id,
        analysis_id=analysis_id,
        user_id=current_user.user_id,
        graph_data=graph,
        attack_paths=attack_paths,
        dependency_info=dep_info
    )
    db.add(artifact)

    # Update Analysis status to completed
    db_analysis.status = "completed"
    db_analysis.completed_at = get_utc_now()
    db_analysis.summary = f"Identified {len(all_findings_dicts)} security findings across {len(files)} Solidity contracts."

    await db.commit()

    return {
        "project_id": project_id,
        "analysis_id": analysis_id,
        "status": "completed",
        "total_files": len(files),
        "total_findings": len(all_findings_dicts),
        "total_nodes": len(graph["nodes"]),
        "total_edges": len(graph["edges"]),
        "attack_paths_count": len(attack_paths)
    }


@router.get("/projects/{project_id}")
async def get_project_summary(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = await verify_project_ownership(project_id, current_user.user_id, db)

    # Fetch contracts
    contracts_res = await db.execute(select(Contract).where(Contract.project_id == project_id))
    contracts = contracts_res.scalars().all()

    # Fetch latest completed analysis
    analysis_stmt = (
        select(Analysis)
        .where(Analysis.project_id == project_id)
        .order_by(desc(Analysis.created_at))
    )
    analysis_res = await db.execute(analysis_stmt)
    latest_analysis = analysis_res.scalars().first()

    findings_count = 0
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}

    if latest_analysis:
        findings_stmt = select(Finding).where(Finding.analysis_id == latest_analysis.id)
        findings_res = await db.execute(findings_stmt)
        findings = findings_res.scalars().all()
        findings_count = len(findings)
        for f in findings:
            sev = (f.severity or "low").lower()
            if sev in severity_counts:
                severity_counts[sev] += 1

    return {
        "id": project.id,
        "name": project.name,
        "status": "completed" if latest_analysis else "ready",
        "framework": "standalone",
        "total_files": len(contracts),
        "total_findings": findings_count,
        "severity_counts": severity_counts,
        "files": [
            {
                "file_name": c.file_name,
                "relative_path": c.storage_path,
                "size_bytes": c.source_size or len((c.source_code or "").encode("utf-8"))
            }
            for c in contracts
        ]
    }


@router.get("/projects/{project_id}/graph")
async def get_project_graph(
    project_id: str,
    analysis_id: Optional[str] = Query(None, description="Optional specific analysis version ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await verify_project_ownership(project_id, current_user.user_id, db)

    stmt = select(VisualAnalysisArtifact).where(VisualAnalysisArtifact.project_id == project_id)
    if analysis_id:
        stmt = stmt.where(VisualAnalysisArtifact.analysis_id == analysis_id)
    else:
        stmt = stmt.order_by(desc(VisualAnalysisArtifact.created_at))

    res = await db.execute(stmt)
    artifact = res.scalars().first()

    if not artifact or not artifact.graph_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project graph not found or analysis has not been run."
        )

    return artifact.graph_data


@router.get("/projects/{project_id}/findings")
async def get_project_findings(
    project_id: str,
    analysis_id: Optional[str] = Query(None, description="Optional specific analysis version ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await verify_project_ownership(project_id, current_user.user_id, db)

    # Determine target analysis
    if analysis_id:
        analysis_res = await db.execute(
            select(Analysis).where(Analysis.id == analysis_id, Analysis.project_id == project_id)
        )
        target_analysis = analysis_res.scalars().first()
    else:
        latest_res = await db.execute(
            select(Analysis).where(Analysis.project_id == project_id).order_by(desc(Analysis.created_at))
        )
        target_analysis = latest_res.scalars().first()

    if not target_analysis:
        return []

    # Fetch findings for the target analysis
    findings_res = await db.execute(select(Finding).where(Finding.analysis_id == target_analysis.id))
    findings = findings_res.scalars().all()

    # Fetch durable review statuses
    reviews_res = await db.execute(
        select(FindingReviewStatus).where(FindingReviewStatus.project_id == project_id)
    )
    reviews_by_finding = {r.finding_id: r for r in reviews_res.scalars().all()}

    res_list = []
    for f in findings:
        review = reviews_by_finding.get(f.id)
        res_list.append({
            "id": f.id,
            "title": f.title,
            "vulnerability_type": f.vulnerability_type,
            "severity": f.severity,
            "description": f.description,
            "source_location": f.source_location,
            "line_start": f.line_start,
            "line_end": f.line_end,
            "evidence": f.evidence,
            "recommendation": f.recommendation,
            "confidence": f.confidence,
            "file_path": f.source_location.split(":")[0] if f.source_location else None,
            "review_status": review.status if review else "OPEN",
            "review_notes": review.notes if review else None,
            "reviewed_by": review.updated_by if review else None,
            "reviewed_at": review.updated_at.isoformat() if review else None
        })

    return res_list


@router.get("/projects/{project_id}/attack-paths")
async def get_attack_paths(
    project_id: str,
    analysis_id: Optional[str] = Query(None, description="Optional specific analysis version ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await verify_project_ownership(project_id, current_user.user_id, db)

    stmt = select(VisualAnalysisArtifact).where(VisualAnalysisArtifact.project_id == project_id)
    if analysis_id:
        stmt = stmt.where(VisualAnalysisArtifact.analysis_id == analysis_id)
    else:
        stmt = stmt.order_by(desc(VisualAnalysisArtifact.created_at))

    res = await db.execute(stmt)
    artifact = res.scalars().first()

    if not artifact or not artifact.attack_paths:
        return []

    return artifact.attack_paths


@router.get("/projects/{project_id}/source-file")
async def get_project_source_file(
    project_id: str,
    file_path: str = Query(..., description="Relative file path of the contract source"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Dedicated privacy-hardened source code retrieval endpoint.
    Guarantees project ownership, prevents path traversal, and returns only the requested file.
    """
    await verify_project_ownership(project_id, current_user.user_id, db)

    import urllib.parse
    import re

    # 1. Reject empty or whitespace-only paths
    if not file_path or not file_path.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File path cannot be empty.")

    # 2. Reject null-byte injection
    if "\x00" in file_path or "%00" in file_path:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Null byte injection detected.")

    # 3. Iteratively decode URL and double-URL encodings (e.g. %252e%252e)
    decoded_path = file_path.strip()
    for _ in range(3):
        new_decoded = urllib.parse.unquote(decoded_path)
        if new_decoded == decoded_path:
            break
        decoded_path = new_decoded

    # 4. Check for null byte post-decode
    if "\x00" in decoded_path:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Null byte injection detected.")

    # 5. Reject absolute paths across platforms (e.g. /etc/passwd, C:\..., D:/...)
    if decoded_path.startswith("/") or decoded_path.startswith("\\"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Absolute paths are forbidden.")
    if re.match(r"^[a-zA-Z]:", decoded_path):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Windows drive paths are forbidden.")

    # 6. Normalize path using pure relative semantics
    normalized_path = os.path.normpath(decoded_path).replace("\\", "/")

    # 7. Check for directory traversal escaping root
    if (
        normalized_path == ".."
        or normalized_path.startswith("../")
        or "/../" in normalized_path
        or normalized_path.endswith("/..")
        or normalized_path.startswith("/")
        or re.match(r"^[a-zA-Z]:", normalized_path)
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Directory traversal detected.")

    stmt = select(Contract).where(
        Contract.project_id == project_id,
        Contract.storage_path == normalized_path
    )
    res = await db.execute(stmt)
    contract = res.scalars().first()

    if not contract:
        # Fallback match by filename
        fallback_stmt = select(Contract).where(
            Contract.project_id == project_id,
            Contract.file_name == os.path.basename(normalized_path)
        )
        fallback_res = await db.execute(fallback_stmt)
        contract = fallback_res.scalars().first()

    if not contract:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source file not found.")

    return {
        "file_name": contract.file_name,
        "relative_path": contract.storage_path,
        "source_code": contract.source_code or "",
        "size_bytes": contract.source_size or len((contract.source_code or "").encode("utf-8")),
        "solidity_version": contract.solidity_version
    }


@router.get("/projects/{project_id}/analyses")
async def get_project_analysis_history(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves full analysis execution history for a project."""
    await verify_project_ownership(project_id, current_user.user_id, db)

    stmt = (
        select(Analysis)
        .where(Analysis.project_id == project_id)
        .order_by(desc(Analysis.created_at))
    )
    res = await db.execute(stmt)
    analyses = res.scalars().all()

    return [
        {
            "id": a.id,
            "project_id": a.project_id,
            "status": a.status,
            "analysis_type": a.analysis_type,
            "started_at": a.started_at.isoformat() if a.started_at else None,
            "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            "summary": a.summary,
            "created_at": a.created_at.isoformat()
        }
        for a in analyses
    ]


@router.patch("/findings/{finding_id}/status")
async def update_finding_review_status(
    finding_id: str,
    req: FindingStatusUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Updates the review status of a finding with durable persistence and audit tracking.
    Enforces that the authenticated user owns the parent project of the finding.
    """
    if req.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {sorted(list(VALID_STATUSES))}"
        )

    # Fetch finding and verify user ownership via project
    finding_res = await db.execute(select(Finding).where(Finding.id == finding_id))
    finding = finding_res.scalars().first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")

    analysis_res = await db.execute(select(Analysis).where(Analysis.id == finding.analysis_id))
    analysis = analysis_res.scalars().first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated analysis not found.")

    await verify_project_ownership(analysis.project_id, current_user.user_id, db)

    # Fetch or create FindingReviewStatus
    review_res = await db.execute(
        select(FindingReviewStatus).where(FindingReviewStatus.finding_id == finding_id)
    )
    review_record = review_res.scalars().first()

    now = get_utc_now()
    if not review_record:
        review_record = FindingReviewStatus(
            id=generate_uuid(),
            finding_id=finding_id,
            project_id=analysis.project_id,
            user_id=current_user.user_id,
            status=req.status,
            notes=req.notes,
            updated_by=current_user.user_id,
            updated_at=now
        )
        db.add(review_record)
    else:
        review_record.status = req.status
        review_record.notes = req.notes
        review_record.updated_by = current_user.user_id
        review_record.updated_at = now

    await db.commit()
    await db.refresh(review_record)

    return {
        "finding_id": finding_id,
        "status": review_record.status,
        "notes": review_record.notes,
        "updated_by": review_record.updated_by,
        "updated_at": review_record.updated_at.isoformat()
    }
