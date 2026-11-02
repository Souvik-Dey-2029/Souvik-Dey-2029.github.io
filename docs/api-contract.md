# ExploitReplay — API Contract & Specification

The ExploitReplay backend exposes a versioned RESTful API under the `/api/v1` namespace.

---

## 1. Authentication & Security

### Bearer Token
Protected endpoints require a standard HTTP Authorization header:
```http
Authorization: Bearer <supabase_jwt_token>
```

- In production (`ENVIRONMENT=production`), every request is cryptographically validated using `SUPABASE_JWT_SECRET` (HS256) or Supabase JWKS (RS256).
- If the token is expired, missing, or invalid, the API returns `401 Unauthorized`.
- In development (`ENVIRONMENT=development` and `DEV_AUTH_BYPASS=True`), if no Authorization header is present, the API uses a development mock user (`dev_user_id`).

### Standard Error Response Format
All errors adhere to standard HTTP status codes and return a JSON payload:
```json
{
  "detail": "Descriptive error message",
  "error_code": "RESOURCE_NOT_FOUND",
  "status_code": 404
}
```

---

## 2. API Endpoints Reference

### 2.1 Health Check

#### `GET /api/v1/health`
Checks backend service operational status and database connectivity.

- **Auth Required**: No
- **Response**: `200 OK`
```json
{
  "status": "healthy",
  "database": "connected",
  "version": "0.1.0"
}
```

---

### 2.2 Projects (`/api/v1/projects`)

#### `POST /api/v1/projects/`
Create a new project workspace.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "name": "DeFi Lending Protocol Audit",
  "description": "Security evaluation of pool contracts and oracle adapters"
}
```
- **Response**: `200 OK`
```json
{
  "id": "7fa8e1b2-...",
  "user_id": "usr_9981...",
  "name": "DeFi Lending Protocol Audit",
  "description": "Security evaluation of pool contracts and oracle adapters",
  "created_at": "2026-11-02T12:00:00Z",
  "updated_at": "2026-11-02T12:00:00Z"
}
```

#### `GET /api/v1/projects/`
List projects belonging to the authenticated user.

- **Auth Required**: Yes
- **Query Params**: `skip` (int, default 0), `limit` (int, default 100)
- **Response**: `200 OK` `List[ProjectResponse]`

#### `GET /api/v1/projects/{project_id}`
Retrieve project details by ID.

- **Auth Required**: Yes
- **Response**: `200 OK` `ProjectResponse`

---

### 2.3 Smart Contracts (`/api/v1/contracts`)

#### `POST /api/v1/contracts/`
Upload or register a Solidity contract source file under a project.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "project_id": "7fa8e1b2-...",
  "name": "LendingVault.sol",
  "source_code": "pragma solidity ^0.8.20;\ncontract LendingVault { ... }",
  "compiler_version": "0.8.20"
}
```
- **Response**: `200 OK` `ContractResponse`

#### `GET /api/v1/contracts/{contract_id}`
Fetch source code and compiler metadata for a contract.

- **Auth Required**: Yes
- **Response**: `200 OK` `ContractResponse`

---

### 2.4 Vulnerability Analysis (`/api/v1/analyses`)

#### `POST /api/v1/analyses/`
Initiate static AST and exploit intelligence analysis on a contract.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "contract_id": "c19b2e04-...",
  "source_code": "// Optional direct inline override\npragma solidity ^0.8.20;...",
  "compiler_version": "0.8.20"
}
```
- **Response**: `200 OK`
```json
{
  "id": "a904d13e-...",
  "contract_id": "c19b2e04-...",
  "status": "COMPLETED",
  "summary": "Detected 1 critical reentrancy vulnerability matching the DAO pattern.",
  "findings_count": 1,
  "findings": [
    {
      "id": "f882a1...",
      "title": "State Update After External Call (Reentrancy)",
      "severity": "CRITICAL",
      "swc_id": "SWC-107",
      "cwe_id": "CWE-841",
      "line_number": 42,
      "code_snippet": "balances[msg.sender] = 0;",
      "remediation": "Apply Checks-Effects-Interactions pattern or ReentrancyGuard."
    }
  ],
  "similar_exploits": [
    {
      "id": "exp_dao_2016",
      "name": "The DAO Hack",
      "similarity_score": 0.94,
      "date": "2016-06-17",
      "amount_stolen_usd": 60000000
    }
  ],
  "created_at": "2026-11-02T12:01:00Z"
}
```

#### `GET /api/v1/analyses/{analysis_id}`
Get status and findings of an analysis run.

- **Auth Required**: Yes
- **Response**: `200 OK` `AnalysisResponse`

---

### 2.5 Security Findings (`/api/v1/findings`)

#### `GET /api/v1/findings/analysis/{analysis_id}`
Retrieve all granular security findings detected for a given analysis run.

- **Auth Required**: Yes
- **Response**: `200 OK` `List[FindingResponse]`

---

### 2.6 AI Investigation (`/api/v1/investigations`)

#### `POST /api/v1/investigations/synthesize`
Trigger AI investigation for exploit precondition formulation and automated patch synthesis.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "analysis_id": "a904d13e-...",
  "focus_finding_id": "f882a1..."
}
```
- **Response**: `200 OK`
```json
{
  "scenario": "Attacker deploys malicious contract with fallback function, calls withdraw(), drains pool recursively.",
  "preconditions": [
    "Attacker possesses positive initial balance in vault",
    "Vault balance exceeds individual withdrawal limit"
  ],
  "remediation_diff": "--- a/LendingVault.sol\n+++ b/LendingVault.sol\n@@ -40,3 +40,3 @@\n- balances[msg.sender] = 0;\n+ balances[msg.sender] = 0;\n (bool s, ) = msg.sender.call{value: bal}(\"\");",
  "confidence_score": 0.91
}
```

---

### 2.7 Audit Reports (`/api/v1/reports`)

#### `POST /api/v1/reports/`
Generate a structured audit report for an analysis run.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "analysis_id": "a904d13e-...",
  "format": "JSON"  // or "MARKDOWN", "HTML", "PDF"
}
```
- **Response**: `200 OK`
```json
{
  "id": "rep_3381...",
  "analysis_id": "a904d13e-...",
  "format": "JSON",
  "content_url": "https://storage.supabase.co/reports/rep_3381.json",
  "created_at": "2026-11-02T12:02:00Z"
}
```

---

### 2.8 Historical Exploit Incidents (`/api/v1/incidents`)

#### `GET /api/v1/incidents/`
Query the curated historical Web3 exploit database.

- **Auth Required**: No
- **Query Params**:
  - `query` (string, optional search query)
  - `category` (string, e.g. `reentrancy`, `oracle_manipulation`, `bridge`)
  - `min_loss_usd` (number, optional minimum lost value)
- **Response**: `200 OK` `List[IncidentSummary]`

#### `GET /api/v1/incidents/{incident_id}`
Retrieve in-depth root cause analysis, bytecode diffs, and Foundry exploit POCs for an incident.

- **Auth Required**: No
- **Response**: `200 OK` `IncidentDetail`

---

### 2.9 Foundry Replay Engine (`/api/v1/replays`)

#### `POST /api/v1/replays/run/{analysis_id}`
Execute or simulate a Foundry exploit test harness.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "fork_block": 18452300,
  "fork_chain_id": 1,
  "gas_limit": 30000000
}
```
- **Response**: `200 OK`
```json
{
  "id": "rpl_5501...",
  "analysis_id": "a904d13e-...",
  "status": "REPRODUCED",
  "execution_mode": "SANDBOX_FORK",
  "execution_trace": [
    {"depth": 1, "op": "CALL", "from": "0xAttacker", "to": "0xVault", "gas": 284100},
    {"depth": 2, "op": "CALL", "from": "0xVault", "to": "0xAttacker", "gas": 242000},
    {"depth": 3, "op": "CALL", "from": "0xAttacker", "to": "0xVault", "gas": 198000}
  ],
  "gas_consumed": 384120,
  "state_diff": {
    "0xVault": {"balance": "-500 ETH"},
    "0xAttacker": {"balance": "+500 ETH"}
  },
  "diagnostics": "Reentrancy loop executed 5 iterations before exhaustion."
}
```

---

### 2.10 Payments & Subscriptions (`/api/v1/payments`)

#### `POST /api/v1/payments/checkout`
Create a Stripe or Web3 billing checkout session.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "plan_id": "pro_monthly",
  "success_url": "https://exploitreplay.io/dashboard?session_id={CHECKOUT_SESSION_ID}",
  "cancel_url": "https://exploitreplay.io/pricing"
}
```
- **Response**: `200 OK` `{"checkout_url": "https://checkout.stripe.com/..."}`
