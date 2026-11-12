# ExploitReplay Remote Foundry Execution Worker

A dedicated, isolated microservice for executing sandboxed EVM exploit replays and comparative patch verifications using **Foundry** (`forge` and `anvil`).

---

## Key Features & Security Guarantees

- **Pinned Foundry Version**: Multi-stage Docker build strictly pins `ghcr.io/foundry-rs/foundry:v1.9.0` (commit `6056c5845d34205a83cf7108042adb137325c9df`).
- **Zero Arbitrary Execution**: Callers cannot specify shell commands. Executions run via fixed `subprocess.Popen(..., shell=False)` invoking `forge test`.
- **Ephemeral Sandbox Workspaces**: Each execution is allocated an isolated directory (`/tmp/replay_*`, `/tmp/patch_eval_*`) with strict `foundry.toml` settings (`fs_permissions = [{ access = "none", path = "*" }]`, `ffi = false`). Clean teardown is guaranteed via context managers.
- **Resource & Timeout Controls**: Hard execution timeout enforcement (default 30s, max 60s) with process group SIGKILL termination on timeout, plus max source code size restrictions (512 KB).
- **Authentication**: Constant-time token verification (`Authorization: Bearer <token>` or `X-API-Key: <token>`). Production strictly rejects empty, blank, or development default keys at startup.
- **Single Concurrency Worker**: Runs with `--workers 1` under Uvicorn to keep concurrent workspace counts strictly deterministic.
- **Unprivileged Container**: Runs as unprivileged user `worker` (UID 10001) with memory and CPU cgroup limits and `no-new-privileges: true`.

---

## Railway Deployment Guide

To deploy the Foundry Worker to Railway:

### 1. Service Source & Build Settings
In your Railway Service Dashboard:
- **Repository**: `The-Lazy-Four/ExploitReplay`
- **Branch**: `feature/advanced-security-engine`
- **Root Directory**: `/foundry-worker`
- **Builder**: `Dockerfile`
- **Dockerfile Path**: `Dockerfile` (or `foundry-worker/Dockerfile` if Root Directory is `/`)
- **Healthcheck Path**: `/health`
- **Healthcheck Timeout**: `120` seconds

*(Note: `railway.json` files are committed to both the repository root and `/foundry-worker/` to ensure Railway selects the Dockerfile builder automatically).*

### 2. Environment Variables in Railway
Set the following service environment variables in Railway (do not commit secrets to Git):

| Variable | Recommended Production Value | Description |
|---|---|---|
| `WORKER_ENV` | `production` | Enforces production security checks |
| `WORKER_HOST` | `0.0.0.0` | Binds to all interfaces inside the container |
| `WORKER_PORT` | `8001` | Default container listening port (overridden by `$PORT`) |
| `PORT` | `8001` | Railway routing port (or auto-assigned by Railway) |
| `FOUNDRY_WORKER_API_KEY` | `<generate-a-strong-32-char-random-secret>` | Secret token for authenticating execution requests |
| `MAX_EXECUTION_TIMEOUT_SECONDS` | `60` | Hard cap on test execution duration |
| `DEFAULT_EXECUTION_TIMEOUT_SECONDS` | `30` | Default timeout if not specified in request |
| `MAX_SOURCE_CODE_BYTES` | `524288` | Maximum allowable Solidity payload (512 KB) |
| `MAX_CONCURRENT_WORKSPACES` | `10` | Concurrency limit for active temporary directories |

### 3. Connecting to the FastAPI Backend
In your backend environment (`backend/.env` or hosting provider):
```env
FOUNDRY_EXECUTION_SERVICE_URL=https://<your-railway-worker-domain>.up.railway.app
FOUNDRY_EXECUTION_SERVICE_API_KEY=<the-same-secret-as-FOUNDRY_WORKER_API_KEY>
```

---

## API Endpoints

### 1. `GET /health`
Public health check reporting service status, Foundry binary availability, versions, and current active workspaces.
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "forge_available": true,
  "anvil_available": true,
  "forge_version": "forge 1.9.0 (6056c58 2026-11-02T20:11:29.162616900Z)",
  "anvil_version": "anvil 1.9.0 (6056c58 2026-11-02T20:11:29.162616900Z)",
  "active_workspaces": 0
}
```

### 2. `POST /api/v1/execute-replay`
Requires header `Authorization: Bearer <FOUNDRY_WORKER_API_KEY>` or `X-API-Key: <FOUNDRY_WORKER_API_KEY>`.

**Request**:
```json
{
  "contract_name": "EtherVault",
  "contract_source": "pragma solidity ^0.8.20; ...",
  "vulnerability_type": "reentrancy",
  "custom_harness": null,
  "compiler_version": "0.8.20",
  "timeout_seconds": 30
}
```

**Response**:
```json
{
  "result_state": "REPRODUCED",
  "status": "completed",
  "execution_trace": "[PASS] test_exploit_replay() (gas: 145000)...",
  "stdout": "Running 1 test for test/ExploitReplay.t.sol...",
  "stderr": "",
  "gas_used": 145000,
  "duration_ms": 1450,
  "error_message": null,
  "failure_kind": null
}
```

### 3. `POST /api/v1/execute-patch-verify`
Requires header `Authorization: Bearer <FOUNDRY_WORKER_API_KEY>`.

Executes comparative testing against vulnerable and patched sources with an identity guard against no-op patches.

**Response**:
```json
{
  "verdict": "PATCH_VERIFIED",
  "exploit_blocked": true,
  "legitimate_flow_preserved": true,
  "summary": "Verified: The patched implementation successfully neutralizes reentrancy...",
  "vulnerable_run": { "result_state": "REPRODUCED", "status": "completed" },
  "patched_run": { "result_state": "NOT_REPRODUCED", "exploit_blocked": true, "legitimate_flow_preserved": true },
  "gas_used": 150000,
  "duration_ms": 2300,
  "error_message": null,
  "failure_kind": null
}
```

---

## Local Development & Testing

### Running Tests Locally
```bash
# From repository root
python -m pytest foundry-worker/tests -v
```

### Running with Docker & Docker Compose
```bash
cd foundry-worker
docker-compose up --build
```
Verify health:
```bash
curl http://localhost:8001/health
```
