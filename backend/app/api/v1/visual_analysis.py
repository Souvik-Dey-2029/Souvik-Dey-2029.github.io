"""
Visual Security Explorer API Router
Provides multi-file Solidity project ingestion, ZIP archives,
Slither analysis execution, graph topology, attack paths, and review status.
"""

import os
import shutil
import tempfile
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.entities import Project, Contract, Analysis, Finding, generate_uuid, get_utc_now
from app.security.auth import get_current_user, AuthenticatedUser
from app.services.ingestion_manager import IngestionManager, IngestionSecurityError
from app.services.slither_runner import SlitherIntegrationService
from app.services.solidity_ast import SolidityCodeIntelligence
from app.services.graph_engine import GraphEngine

router = APIRouter(prefix="/visual-analysis", tags=["Visual Security Explorer"])

# In-memory storage for active visual project sessions / graphs to ensure instant responsiveness
# and compatibility with both local SQLite and remote Supabase
VSE_PROJECT_STORE: Dict[str, Dict[str, Any]] = {}
FINDING_STATUS_STORE: Dict[str, Dict[str, Any]] = {}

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

@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_visual_project(
    req: CreateProjectRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project_id = generate_uuid()
    db_project = Project(
        id=project_id,
        user_id=current_user.user_id,
        name=req.name,
        description=req.description
    )
    db.add(db_project)
    await db.commit()

    VSE_PROJECT_STORE[project_id] = {
        "id": project_id,
        "name": req.name,
        "description": req.description,
        "user_id": current_user.user_id,
        "files": [],
        "framework": "standalone",
        "findings": [],
        "graph": None,
        "attack_paths": [],
        "status": "initialized",
        "created_at": get_utc_now().isoformat()
    }

    return VSE_PROJECT_STORE[project_id]

@router.post("/projects/{project_id}/upload-zip")
async def upload_project_zip(
    project_id: str,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are supported.")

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
            raise HTTPException(status_code=400, detail=f"Archive security check failed: {str(e)}")
        finally:
            if os.path.exists(tmp_zip_path):
                os.remove(tmp_zip_path)

    if not discovered:
        raise HTTPException(status_code=400, detail="No Solidity source files (.sol) found in the uploaded archive.")

    if project_id not in VSE_PROJECT_STORE:
        VSE_PROJECT_STORE[project_id] = {
            "id": project_id,
            "name": file.filename.replace(".zip", ""),
            "user_id": current_user.user_id,
            "files": [],
            "framework": framework_info["framework"],
            "findings": [],
            "graph": None,
            "attack_paths": [],
            "status": "ready"
        }

    VSE_PROJECT_STORE[project_id]["files"] = discovered
    VSE_PROJECT_STORE[project_id]["framework"] = framework_info["framework"]
    VSE_PROJECT_STORE[project_id]["status"] = "sources_uploaded"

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
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    if not req.files:
        raise HTTPException(status_code=400, detail="At least one source file must be provided.")

    files_data = []
    for f in req.files:
        rel_path = f.relative_path or f.file_name
        files_data.append({
            "file_name": f.file_name,
            "relative_path": rel_path,
            "source_code": f.source_code,
            "size_bytes": len(f.source_code.encode("utf-8")),
            "solidity_version": "0.8.20"
        })

    if project_id not in VSE_PROJECT_STORE:
        VSE_PROJECT_STORE[project_id] = {
            "id": project_id,
            "name": req.files[0].file_name,
            "user_id": current_user.user_id,
            "files": [],
            "framework": "standalone",
            "findings": [],
            "graph": None,
            "attack_paths": [],
            "status": "ready"
        }

    VSE_PROJECT_STORE[project_id]["files"] = files_data
    VSE_PROJECT_STORE[project_id]["status"] = "sources_uploaded"

    return {
        "project_id": project_id,
        "files_count": len(files_data),
        "files": [{"relative_path": d["relative_path"], "size_bytes": d["size_bytes"]} for d in files_data]
    }

@router.post("/projects/{project_id}/analyze")
async def trigger_visual_analysis(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project_data = VSE_PROJECT_STORE.get(project_id)
    if not project_data or not project_data.get("files"):
        raise HTTPException(status_code=404, detail="Project not found or no source files uploaded.")

    files = project_data["files"]

    # 1. Dependency Resolution
    dep_info = IngestionManager.resolve_dependencies(files)

    # 2. Slither & AST Static Analysis
    all_findings = []
    slither_service = SlitherIntegrationService()
    code_intel = SolidityCodeIntelligence()

    with tempfile.TemporaryDirectory() as work_dir:
        # Write files preserving relative hierarchy
        for f in files:
            dest = os.path.join(work_dir, f["relative_path"])
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8") as out:
                out.write(f["source_code"])

        # Run Slither
        try:
            for f in files:
                target_file = os.path.join(work_dir, f["relative_path"])
                slither_res = slither_service.run_analysis(target_file, solidity_version="0.8.20")
                if slither_res and slither_res.findings:
                    for nf in slither_res.findings:
                        all_findings.append({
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
                        all_findings.append({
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
                            "detector_id": "cei-violation",
                            "analyzer": "StructuralIntelligence"
                        })
                    for op in func.dangerous_ops:
                        all_findings.append({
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
                            "detector_id": f"dangerous-op-{op.op_type}",
                            "analyzer": "StructuralIntelligence"
                        })

    # 3. Build Security Graph
    graph = GraphEngine.build_security_graph(files, all_findings, dep_info)

    # 4. Generate Attack Paths
    attack_paths = GraphEngine.generate_attack_paths(all_findings, graph)

    project_data["findings"] = all_findings
    project_data["graph"] = graph
    project_data["attack_paths"] = attack_paths
    project_data["dependency_info"] = dep_info
    project_data["status"] = "completed"

    return {
        "project_id": project_id,
        "status": "completed",
        "total_files": len(files),
        "total_findings": len(all_findings),
        "total_nodes": len(graph["nodes"]),
        "total_edges": len(graph["edges"]),
        "attack_paths_count": len(attack_paths)
    }

@router.get("/projects/{project_id}")
async def get_project_summary(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    project_data = VSE_PROJECT_STORE.get(project_id)
    if not project_data:
        raise HTTPException(status_code=404, detail="Project not found.")

    findings = project_data.get("findings", [])
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    for f in findings:
        sev = (f.get("severity") or "low").lower()
        if sev in severity_counts:
            severity_counts[sev] += 1

    return {
        "id": project_id,
        "name": project_data.get("name", "Solidity Project"),
        "status": project_data.get("status", "ready"),
        "framework": project_data.get("framework", "standalone"),
        "total_files": len(project_data.get("files", [])),
        "total_findings": len(findings),
        "severity_counts": severity_counts,
        "files": [{"relative_path": f["relative_path"], "size_bytes": f.get("size_bytes", 0)} for f in project_data.get("files", [])]
    }

@router.get("/projects/{project_id}/graph")
async def get_project_graph(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    project_data = VSE_PROJECT_STORE.get(project_id)
    if not project_data or not project_data.get("graph"):
        raise HTTPException(status_code=404, detail="Project graph not found or analysis has not been run.")

    return project_data["graph"]

@router.get("/projects/{project_id}/findings")
async def get_project_findings(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    project_data = VSE_PROJECT_STORE.get(project_id)
    if not project_data:
        raise HTTPException(status_code=404, detail="Project not found.")

    findings = project_data.get("findings", [])
    # Enrich with review status
    for f in findings:
        f_id = f["id"]
        review = FINDING_STATUS_STORE.get(f_id, {"status": "OPEN", "notes": ""})
        f["review_status"] = review["status"]
        f["review_notes"] = review.get("notes")

    return findings

@router.get("/projects/{project_id}/attack-paths")
async def get_attack_paths(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    project_data = VSE_PROJECT_STORE.get(project_id)
    if not project_data:
        raise HTTPException(status_code=404, detail="Project not found.")

    return project_data.get("attack_paths", [])

@router.patch("/findings/{finding_id}/status")
async def update_finding_review_status(
    finding_id: str,
    req: FindingStatusUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    valid_statuses = {"OPEN", "UNDER_REVIEW", "FIXED_PENDING_VERIFICATION", "VERIFIED_FIXED", "ACCEPTED_RISK"}
    if req.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")

    FINDING_STATUS_STORE[finding_id] = {
        "status": req.status,
        "notes": req.notes,
        "updated_at": get_utc_now().isoformat(),
        "updated_by": current_user.user_id
    }

    return {
        "finding_id": finding_id,
        "status": req.status,
        "notes": req.notes,
        "updated_at": FINDING_STATUS_STORE[finding_id]["updated_at"]
    }
