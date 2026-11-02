# ExploitReplay API Contract (v1)

Base URL: `/api/v1`

All protected endpoints require an `Authorization: Bearer <SUPABASE_JWT_ACCESS_TOKEN>` header.

---

## 1. System Health

### `GET /api/v1/health`
Checks backend responsiveness and database connectivity.
- **Auth**: None
- **Response**:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "database": "connected"
}
```

---

## 2. Projects

### `GET /api/v1/projects`
Retrieves all projects owned by the authenticated user.
- **Auth**: Bearer Token
- **Response**:
```json
[
  {
    "id": "uuid",
    "user_id": "uuid",
    "name": "DeFi Lending Protocol",
    "description": "Lending pool and flash loan router",
    "created_at": "2026-11-02T12:00:00Z",
    "updated_at": "2026-11-02T12:00:00Z",
    "contract_count": 3,
    "analysis_count": 2
  }
]
```

### `POST /api/v1/projects`
Creates a new project.
- **Auth**: Bearer Token
- **Body**:
```json
{
  "name": "DeFi Lending Protocol",
  "description": "Lending pool and flash loan router"
}
```

### `GET /api/v1/projects/{project_id}`
Retrieves a project along with its contracts and recent analyses.
- **Auth**: Bearer Token

### `PUT /api/v1/projects/{project_id}`
Updates a project name or description.
- **Auth**: Bearer Token

### `DELETE /api/v1/projects/{project_id}`
Deletes a project and cascades deletion to contracts, analyses, and findings.
- **Auth**: Bearer Token

---

## 3. Contracts

### `POST /api/v1/contracts/upload`
Uploads a Solidity contract file and associates it with a project.
- **Auth**: Bearer Token
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `project_id`: UUID
  - `compiler_version`: String (e.g. `"0.8.20"`)
  - `file`: Solidity file (`.sol`)
- **Response**:
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "name": "LendingPool.sol",
  "storage_path": "projects/uuid/contracts/LendingPool.sol",
  "compiler_version": "0.8.20",
  "source_code": "pragma solidity ^0.8.20; ...",
  "created_at": "2026-11-02T12:00:00Z"
}
```

### `GET /api/v1/contracts/{contract_id}`
Retrieves contract metadata and source code.
- **Auth**: Bearer Token

---

## 4. Analyses & Jobs

### `POST /api/v1/analyses`
Initiates a new security analysis run for a contract.
- **Auth**: Bearer Token
- **Body**:
```json
{
  "project_id": "uuid",
  "contract_id": "uuid",
  "analysis_type": "quick" // "quick" | "deep" | "historical_exploit_replay"
}
```
- **Response**:
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "contract_id": "uuid",
  "status": "pending",
  "analysis_type": "quick",
  "job": {
    "id": "uuid",
    "status": "queued",
    "progress": 0,
    "current_stage": "initializing"
  },
  "created_at": "2026-11-02T12:00:00Z"
}
```

### `GET /api/v1/analyses/{analysis_id}/status`
Polls analysis execution status and progress.
- **Auth**: Bearer Token
- **Response**:
```json
{
  "analysis_id": "uuid",
  "status": "running", // "pending" | "running" | "completed" | "failed"
  "progress": 45,
  "current_stage": "Checking historical exploit patterns",
  "findings_count": 2,
  "error_message": null
}
```

---

## 5. Security Findings & Investigations

### `GET /api/v1/findings`
Lists security findings with filtering.
- **Auth**: Bearer Token
- **Query Params**:
  - `project_id`: UUID (optional)
  - `analysis_id`: UUID (optional)
  - `severity`: `"critical" | "high" | "medium" | "low" | "informational"` (optional)
  - `verification_status`: `"unverified" | "verified" | "disproved"` (optional)
- **Response**:
```json
[
  {
    "id": "uuid",
    "analysis_id": "uuid",
    "title": "State Variable Modified After External Call (Reentrancy)",
    "vulnerability_type": "Reentrancy",
    "severity": "high",
    "description": "balances[msg.sender] is updated after call.value()",
    "file_path": "LendingPool.sol",
    "line_number": 42,
    "verification_status": "unverified",
    "created_at": "2026-11-02T12:00:00Z"
  }
]
```

### `GET /api/v1/findings/{finding_id}/investigation`
Provides structured investigation evidence for a specific finding.
- **Auth**: Bearer Token
- **Response**:
```json
{
  "finding": { ... },
  "affected_code": {
    "file_path": "LendingPool.sol",
    "start_line": 38,
    "end_line": 48,
    "code_snippet": "function withdraw(uint256 amount) external { ... }"
  },
  "explanation": "Detailed breakdown of the control-flow anomaly.",
  "historical_evidence": [
    {
      "incident_name": "The DAO Hack (2016)",
      "similarity_score": 0.89,
      "summary": "State modification occurred after untrusted external ether transfer.",
      "mitigation": "Check-Effects-Interactions pattern or ReentrancyGuard."
    }
  ],
  "attack_preconditions": [
    "Contract contains an external call without reentrancy guard",
    "Caller can execute fallback code before state is cleared"
  ],
  "test_execution": {
    "test_framework": "Foundry",
    "test_status": "pending",
    "exploit_harness_available": true
  },
  "remediation": {
    "suggested_diff": "- (bool success, ) = msg.sender.call{value: amount}(\"\");\n- balances[msg.sender] -= amount;\n+ balances[msg.sender] -= amount;\n+ (bool success, ) = msg.sender.call{value: amount}(\"\");"
  }
}
```

