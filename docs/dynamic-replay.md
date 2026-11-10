# Dynamic EVM Replay & Foundry/Anvil Integration

## 1. Overview

The **Dynamic EVM Replay** module empowers ExploitReplay users to empirically verify and reproduce suspected smart contract vulnerabilities identified during static analysis (Slither) within an isolated, ephemeral local EVM environment.

While static analysis detects code patterns that could be vulnerable, dynamic replay proves whether a vulnerability is practically exploitable by:
1. Compiling the contract and dependencies via Foundry Forge.
2. Booting an isolated, dedicated Anvil EVM node.
3. Deploying the target contract onto the local node.
4. Executing controlled, authorized security test scenarios.
5. Capturing low-level call traces, internal calls, and gas consumption.
6. Generating structured reports and actionable remediation verification.

> **Safety Notice:** All dynamic replay operations execute strictly on ephemeral, local Anvil EVM instances. Replay scenarios are never executed against mainnet, testnets, or live third-party systems.

---

## 2. Architecture & Request Flow

```
[User / Frontend UI]
       │
       ▼ POST /api/v1/replays
[FastAPI Router: app/api/v1/replays.py]
       │
       ▼ initiate_replay()
[ReplayService: app/services/replay_service.py]
       │ (spawns asyncio background worker)
       ├────────────────────────────────────────┐
       │ (1) initializing                       │
       ▼                                        ▼
[FoundryRunner]                       [AnvilManager]
  - Solc version pinning                 - Allocate free localhost port
  - forge build / test compilation       - Subprocess spawn anvil.exe
       │                                 - RPC health check (eth_blockNumber)
       ▼                                        │
[ContractDeploymentService]                     │
  - Connect to local Anvil RPC <────────────────┘
  - Deploy target contract bytecode via Web3
  - Record deployed contract address & tx hash
       │
       ▼
[Foundry Test Execution / Replay Harness]
  - Execute exploit scenario with forge test -vvv
  - Capture stdout / stderr / exit code
  - Enforce timeout & process containment
       │
       ▼
[TransactionTraceService]
  - Parse hierarchical call traces (depth, caller, function, gas, revert)
  - Normalize execution trace tree
       │
       ▼
[ReplayReportService]
  - Compile JSON & Markdown audit reports
  - Map empirical verdict: REPRODUCED | NOT_REPRODUCED | INCONCLUSIVE
       │
       ▼
[Database & In-Memory Job State]
  - Update TestExecution entity in SQLite/PostgreSQL
  - Terminate Anvil process gracefully
       ▲
       │ Polling GET /api/v1/replays/{id}/status
[Frontend Stepper & Call Trace Viewer]
```

---

## 3. Core Service Layer Components

### `AnvilManager` (`app/services/anvil_manager.py`)
- **Lifecycle Management:** Spawns and supervises ephemeral Anvil daemon processes (`anvil.exe`).
- **Dynamic Port Allocation:** Queries the OS for available TCP ports in the loopback range (8545+).
- **Health Verification:** Probes JSON-RPC `eth_blockNumber` via HTTP POST until the node confirms ready (up to 10 seconds).
- **Process Teardown:** Guarantees process termination via SIGTERM/SIGKILL, preventing orphaned nodes or socket leaks.

### `ContractDeploymentService` (`app/services/contract_deployment_service.py`)
- Compiles Solidity contracts into bytecode and ABI artifacts using Forge build.
- Connects to the active local Anvil node using Web3.py.
- Deploys the contract with the default Anvil pre-funded account (`0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`).
- Returns `DeploymentResult` containing contract address, transaction hash, gas consumed, and block number.

### `TransactionTraceService` (`app/services/transaction_trace_service.py`)
- **Hierarchical Trace Parsing:** Parses Foundry `-vvv` verbose output into a tree of `TraceStep` nodes.
- **Data Extracted:** Call depth, call type (`CALL`, `DELEGATECALL`, `STATICCALL`), caller address, target contract, function name, ETH value transfer, gas consumed, revert reasons.
- **Anvil Receipt Extraction:** Collects transaction receipts, status flags, and cumulative gas used from the Anvil instance.

### `ReplayReportService` (`app/services/replay_report_service.py`)
- Generates structured audit JSON dictionaries and user-facing Markdown reports.
- Includes executive summary, vulnerability finding metadata, deployment transaction hash, gas metrics, hierarchical call trace evidence, and remediation advice.
- Computes verdict badges (`CONFIRMED_VULNERABLE`, `NOT_REPRODUCIBLE`, `INCONCLUSIVE`).

### `ReplayService` (`app/services/replay_service.py`)
- Orchestrates the 7 progress stages:
  1. `initializing`
  2. `compiling`
  3. `booting_evm`
  4. `deploying`
  5. `executing_test`
  6. `analyzing_traces`
  7. `completed`
- Tracks live progress percentages and execution states in-memory (`_jobs`).
- Supports user-initiated cancellation (`cancel_job`) with subprocess cleanup.

### `FoundryRunner` (`app/services/foundry_runner.py`)
- Resolves native `forge.exe` and `solc.exe` binaries from `backend/bin/` and virtualenv scripts.
- Pins the solc version in `foundry.toml` (`solc = '<path>'`) and passes `--use <path>` to prevent auto-downloading compiler versions that require un-sandboxed network access.
- Executes comparative patch verification tests against vulnerable and patched sources.

---

## 4. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/replays` | Initiates an asynchronous dynamic replay job. Returns initial status (`201 Created`). |
| `GET` | `/api/v1/replays` | Lists all dynamic replay executions performed by the authenticated user. |
| `GET` | `/api/v1/replays/{id}` | Retrieves full execution details, traces, gas metrics, and verdict for a replay. |
| `GET` | `/api/v1/replays/{id}/status` | Polling endpoint returning the active stage (`executing_test`, etc.) and progress percentage. |
| `GET` | `/api/v1/replays/{id}/traces` | Returns structured hierarchical call traces and raw stdout/stderr. |
| `GET` | `/api/v1/replays/{id}/report` | Returns the structured JSON and Markdown security audit report. |
| `POST` | `/api/v1/replays/{id}/cancel` | Cancels an active or queued replay execution. |
| `POST` | `/api/v1/replays/execute` | Synchronous Foundry exploit test execution endpoint. |
| `POST` | `/api/v1/replays/patch-verify` | Comparative regression test verifying a security patch against an exploit harness. |

---

## 5. Frontend Interfaces

- **Dynamic Replays Dashboard (`/replays`):** Overview of all past and running replays, filtered by verdict (`Confirmed Vulnerable`, `Not Reproducible`, `Inconclusive`, `In Progress`).
- **Replay Stepper & Trace Viewer (`/replays/[id]`):**
  - **7-Stage Visual Stepper:** Real-time feedback from initialization to completion.
  - **Call Trace Explorer:** Expandable, interactive hierarchical tree showing function calls, gas usage, and revert errors.
  - **Markdown Report Viewer:** Formatted audit report ready for review or export.
  - **Raw Output Console:** Unaltered stdout and stderr logs for low-level debugging.
- **Finding Investigation (`/investigations/[id]`):** One-click **"Replay in EVM Sandbox"** button that initiates a dynamic replay directly from an identified vulnerability.
- **Contract Workspace (`/workspace`):** Top-level navigation shortcut and inline finding links to investigate and replay code snippets.
- **Sidebar Navigation:** Direct link to `Dynamic Replays` under the main navigation menu.

---

## 6. Running Automated Tests

Dynamic EVM Replay tests are located in `backend/tests/test_dynamic_replay.py`.

Run tests using the project virtual environment:

```powershell
# Run the dynamic replay test suite
ExploitReplay\backend\venv\Scripts\python.exe -m pytest ExploitReplay\backend\tests\test_dynamic_replay.py -v

# Run the entire backend test suite (103+ tests)
ExploitReplay\backend\venv\Scripts\python.exe -m pytest ExploitReplay\backend\tests -q
```

