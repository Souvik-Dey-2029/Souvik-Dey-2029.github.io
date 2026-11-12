# ExploitReplay
### Historical Exploit Intelligence & Security Regression Platform for Solidity Smart Contracts

> **Evidence-Based Smart Contract Security Investigation Platform**

ExploitReplay is a smart-contract security investigation platform engineered to help developers analyze and audit Solidity smart contracts by combining:

- **Static Security Analysis**: Slither 0.11.6 static analysis, compiler pragma resolution, AST linting, and taint propagation.
- **Dynamic EVM Replay**: Controlled Foundry/Anvil test execution with network-isolated local EVM instances, hierarchical call trace extraction, and empirical vulnerability verification.
- **Historical Exploit Intelligence**: Curated corpus of real-world Web3 exploits, post-mortems, and attack preconditions.
- **Retrieval-Augmented Generation (RAG)**: Context-grounded explanation and verification using Supabase pgvector.
- **Comparative Patch Verification**: Automated regression testing proving whether security patches neutralize vulnerabilities while preserving intended business logic.
- **Remediation & Reports**: Actionable code diffs, audit reports, and invariant recommendations.
[![Python 3.12 | 3.13 | 3.14](https://img.shields.io/badge/Python-3.12%20%7C%203.13%20%7C%203.14-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js 16](https://img.shields.io/badge/Next.js-16.4.3-black?logo=next.js&logoColor=white)](https://nextjs.org)
[![React 19](https://img.shields.io/badge/React-19.0.0-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6?logo=typescript&logoColor=white)](https://typescriptlang.org)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind-v4-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![SQLAlchemy 2.0](https://img.shields.io/badge/SQLAlchemy-2.0%20Async-D71F00?logo=sqlalchemy&logoColor=white)](https://sqlalchemy.org)
[![Tests Passing](https://img.shields.io/badge/Tests-118%20Passed-brightgreen)](https://github.com/The-Lazy-Four/ExploitReplay)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Table of Contents
1. [Product Overview](#1-product-overview)
2. [Key Capabilities & Feature Matrix](#2-key-capabilities--feature-matrix)
3. [Developer Attribution](#developer-attribution)
4. [System Architecture](#3-system-architecture)
5. [Multi-Layer Security Analysis Engine](#4-multi-layer-security-analysis-engine)
6. [Vulnerability Detector Framework (Families A–K)](#5-vulnerability-detector-framework-families-ak)
7. [Evidence-Based Risk Scoring](#6-evidence-based-risk-scoring)
8. [Visual Security Explorer (VSE)](#7-visual-security-explorer-vse)
9. [Installation & Local Setup](#8-installation--local-setup)
10. [REST API Documentation](#9-rest-api-documentation)
11. [Testing & Quality Assurance](#10-testing--quality-assurance)
12. [Visual Tour & Demonstration](#11-visual-tour--demonstration)
13. [Repository Layout](#12-repository-layout)
14. [Limitations & Roadmap](#13-limitations--roadmap)
15. [Contributors & Acknowledgments](#14-contributors--acknowledgments)
16. [License](#15-license)

---

## 1. Product Overview

### What is ExploitReplay?
**ExploitReplay** is an evidence-driven smart-contract security intelligence, visual investigation, and exploit-replay platform engineered for Solidity smart contracts. It enables Web3 security researchers, auditors, and protocol developers to move beyond disconnected compiler warnings and analyze complex protocols through interactive topological graphs, sequenced exploit paths, historical incident correlation, and automated patch regression verification.

### What Problem Does It Solve?
1. **Conventional Static Analysis is Disconnected**: Traditional tools like linters or basic AST scanners emit flat text lists of warning flags without explaining execution sequences, state propagation, or attacker interaction order.
2. **Missing Exploit Context**: Developers struggle to determine whether a flagged line is actually reachable, whether an attacker can satisfy required preconditions, or if the vulnerability can lead to economic loss.
3. **Lack of Historical Grounding**: Billions of dollars have been lost in Web3 to vulnerabilities with recurring patterns (The DAO, Lendf.Me, Parity Multi-sig). Auditors need an engine that correlates live code against documented incident mechanisms.
4. **Unverified Remediations**: Developers frequently attempt to fix security findings by adding arbitrary modifier checks or changing variable assignments, only to introduce functional regressions or leave the attack vector open.

### The ExploitReplay Solution
ExploitReplay solves these problems by providing:
- **Hierarchical Multi-Layer Analysis**: Synthesizes AST extraction, Slither static analysis, Control-Flow Graph (CFG) basic blocks, and data-flow taint propagation into a unified security graph.
- **Evidence-Based Attack Path Synthesis**: Assembles ordered exploit paths showing attacker entry points, external callback triggers, state mutations, and economic drainage sequences.
- **Strict Evidence Taxonomy**: Explicitly distinguishes directly observed static code evidence (`STATIC_EVIDENCE`) from inferred exploit chains (`STATIC_INFERRED`) and dynamically reproduced exploits (`DYNAMICALLY_REPRODUCED`), eliminating fabricated findings.
- **Visual Security Explorer**: A native, interactive workspace featuring React Flow topology, line-targeted Monaco source viewing, and durable finding review tracking.

---

## 2. Key Capabilities & Feature Matrix

| Capability | Status | Description |
| :--- | :---: | :--- |
| **Multi-File Solidity Ingestion** | ✅ **Production** | Ingest multiple contracts via drag-and-drop, raw code paste, or ZIP archives with directory traversal protection. |
| **Compiler & Semantic AST Extractor** | ✅ **Production** | Resolves cross-file imports, contract inheritance, abstract contracts, interfaces, state variables, and modifiers. |
| **Slither Static Analysis Integration** | ✅ **Production** | Sandboxed multi-file Slither execution with structured JSON normalization and error fallback. |
| **Control-Flow Graph (CFG) Engine** | ✅ **Production** | Sequenced basic block graph construction detecting Checks-Effects-Interactions (CEI) violations and state mutations. |
| **Data-Flow Taint Propagation** | ✅ **Production** | Traces data flow from untrusted parameters (`msg.sender`, `msg.value`) to dangerous sinks (`delegatecall`, `.call`). |
| **11-Family Vulnerability Framework** | ✅ **Production** | 17 registered detectors covering Reentrancy, Access Control, Numeric Safety, Low-Level Calls, Oracles, DoS, DeFi, and Crypto. |
| **Multi-Dimensional Risk Scorer** | ✅ **Production** | Mathematical evaluation combining Severity (35%), Confidence (15%), Exploitability (20%), Reachability (15%), and Impact (15%). |
| **Attack-Path Synthesizer** | ✅ **Production** | Constructs step-by-step attacker walkthroughs with evidence status classifications. |
| **Visual Security Explorer (VSE)** | ✅ **Production** | Interactive React Flow topological graph with clustering, filters, breadcrumbs, and node detail drawers. |
| **Line-Targeted Source Code Viewer** | ✅ **Production** | Privacy-hardened code viewer with null-byte rejection, relative path normalization, and line highlighting. |
| **Durable Audit Finding Lifecycle** | ✅ **Production** | Audit review state machine (`OPEN`, `UNDER_REVIEW`, `FIXED_PENDING_VERIFICATION`, `VERIFIED_FIXED`, `ACCEPTED_RISK`). |
| **Historical Incident Correlation** | ✅ **Production** | Grounded incident matcher mapping findings to The DAO, Lendf.Me, and Parity Multi-sig root-cause signatures. |
| **Foundry Patch Regression Testing** | ✅ **Production** | Compares pre-patch vs post-patch Foundry test executions to verify vulnerability elimination (`PATCH_VERIFIED`). |
| **Symbolic Execution Adapter** | ⚠️ *Adapter Ready* | Pluggable Mythril/Halmos adapter; transparently reports `NOT_CONFIGURED` when host solver binaries are absent. |
| **Dynamic Fuzzing Adapter** | ⚠️ *Adapter Ready* | Automated Foundry invariant test generator; reports `INCONCLUSIVE` when local forge execution is unconfigured. |
| **Gemini AI Security Explainer** | 🔄 *Optional* | Contextual AI reasoning and remediation drafting enabled when `GEMINI_API_KEY` is supplied; gracefully degrades if absent. |

---

### Developer Attribution

- **Partha Sarathi Sarkar** — *Main Project Ideationer, Lead Backend Developer, Tester & Refiner*  
  *Core project ideation, backend architecture & FastAPI service development, end-to-end API pipeline design, Slither & Foundry test harness engineering, regression test suites, authentication flows, and system refinement.*

- **Souvik Dey** — *Core Developer & Lead Software Architect*  
  *Full-Stack Engineering, System Architecture, Frontend & UI/UX Development, AST & Graph Engine Development, Attack-Path Intelligence, and Production Engineering.*

---

## 3. System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend Client (Next.js 16 + React 19)"]
        UI["AppShell & Dashboard Navbar"]
        VSE["Visual Security Explorer (/visual-explorer)"]
        GraphUI["React Flow Interactive Graph Canvas"]
        Inspector["Context & Vulnerability Inspector"]
        SourceViewer["Monaco Source Code Viewer"]
        PricingHub["PayPal Entitlements & Pricing Hub (/pricing)"]
    end

    subgraph API["Backend API Gateway (FastAPI + Python 3.13)"]
        AuthLayer["Supabase JWT Auth & Ownership Verification"]
        VSE_Router["Visual Analysis Router (/api/v1/visual-analysis)"]
        Payment_Router["PayPal Payments Router (/api/v1/payments)"]
        Replay_Router["Foundry Replay Router (/api/v1/replay)"]
    end

    subgraph Engine["Master Security Analysis Orchestrator"]
        AST_Engine["Layer A: Compiler & Semantic AST Extractor"]
        Slither_Engine["Layer B: Slither Integration Service"]
        CFG_Engine["Layer C: Control-Flow Graph (CFG) Engine"]
        Taint_Engine["Layer D: Data-Flow & Taint Engine"]
        Detectors["Layer G: 11-Family Vulnerability Detectors"]
        Sym_Adapter["Layer E: Symbolic Adapter (Mythril / Halmos)"]
        Fuzz_Adapter["Layer F: Dynamic Fuzzing Adapter (Foundry)"]
        Risk_Scorer["Multi-Dimensional Risk Scorer"]
        Path_Synth["Attack-Path Synthesizer"]
    end

    subgraph Persistence["Persistence & Security Boundary"]
        SQLAlchemy["SQLAlchemy 2.0 Async ORM"]
        DB[(Supabase PostgreSQL / SQLite Fallback)]
        Artifacts["VisualAnalysisArtifacts (Graph + Attack Paths)"]
        FindingsTable["Findings & Audit Review Statuses"]
    end

    UI --> AuthLayer
    VSE --> VSE_Router
    PricingHub --> Payment_Router
    VSE_Router --> AuthLayer
    AuthLayer --> Engine
    
    Engine --> AST_Engine
    AST_Engine --> Slither_Engine
    AST_Engine --> CFG_Engine
    AST_Engine --> Taint_Engine
    AST_Engine --> Detectors
    
    Detectors --> Sym_Adapter
    Detectors --> Fuzz_Adapter
    Sym_Adapter --> Risk_Scorer
    Fuzz_Adapter --> Risk_Scorer
    Risk_Scorer --> Path_Synth
    
    Path_Synth --> SQLAlchemy
    SQLAlchemy --> DB
    DB --> Artifacts
    DB --> FindingsTable
    
    Artifacts --> GraphUI
    FindingsTable --> Inspector
    DB --> SourceViewer
```

---

## 4. Multi-Layer Security Analysis Engine

The security analysis engine operates as an 8-stage pipeline coordinated by [`SecurityAnalysisOrchestrator`](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/backend/app/services/security_engine/orchestrator.py):

1. **Stage 1 — Compiler & Semantic AST Parsing**: Parses multi-file Solidity units into an Abstract Syntax Tree, extracts contracts, interfaces, libraries, inheritance graphs, state variables (with visibility and constant/immutable attributes), functions, parameters, and modifiers.
2. **Stage 2 — Slither Static Analysis**: Deploys multi-contract compilation workspaces and runs Slither detectors, capturing vulnerabilities and mapping line numbers back to source files.
3. **Stage 3 — 11-Family Detector Registry**: Executes 17 specialized detectors inspecting AST structures, modifier authorization patterns, oracle dependencies, and math operations.
4. **Stage 4 — Control-Flow & Taint Analysis**: Builds function control-flow graphs with basic block ordering to identify state writes occurring after low-level external calls (`call`, `transfer`, `send`).
5. **Stage 5 — Symbolic Execution Adapter**: Interfaces with Mythril/Halmos. Reports `COMPLETED` when available or `NOT_CONFIGURED` without generating false alarms.
6. **Stage 6 — Dynamic Fuzzing Adapter**: Generates Foundry test contracts for invariant testing. Reports `COMPLETED` or `INCONCLUSIVE` based on local Forge availability.
7. **Stage 7 — Evidence-Based Risk Scoring**: Computes transparent multi-dimensional risk scores across severity, confidence, exploitability, reachability, and impact.
8. **Stage 8 — Attack-Path Synthesis**: Connects findings into chronological attacker actions with verified vs missing preconditions.

---

## 5. Vulnerability Detector Framework (Families A–K)

ExploitReplay implements 17 core detectors across all 11 required smart contract vulnerability families. Each detector has paired positive and negative Solidity test fixtures:

```
backend/tests/fixtures/security_engine/
├── VulnerableReentrancy.sol       <-->  SecureReentrancy.sol       (Family A)
├── VulnerableAccessControl.sol    <-->  SecureAccessControl.sol    (Family B)
├── VulnerableNumeric.sol          <-->  SecureNumeric.sol          (Family C)
├── VulnerableCalls.sol            <-->  SecureCalls.sol            (Family D)
├── VulnerableOracle.sol           <-->  SecureOracle.sol           (Family E)
├── VulnerableDoS.sol              <-->  SecureDoS.sol              (Family F)
├── VulnerableDeFiToken.sol        <-->  SecureDeFiToken.sol        (Families G & H)
├── VulnerableSignature.sol        <-->  SecureSignature.sol        (Family I)
├── VulnerableProxy.sol            <-->  SecureProxy.sol            (Family J)
└── VulnerableProtocol.sol         <-->  SecureProtocol.sol         (Family K)
```

### Coverage Matrix

| Family | ID | Detector Name | Category | Severity | Detection Logic |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Family A** | `reentrancy_cei_violation` | Reentrancy CEI Violation | Reentrancy | High | Detects state mutations executed after low-level `.call{value: ...}` without reentrancy guard. |
| **Family A** | `read_only_reentrancy` | Read-Only Reentrancy | Reentrancy | High | Identifies view functions computing valuations based on transient raw `address(this).balance`. |
| **Family B** | `unprotected_privileged_function` | Unprotected Privileged Function | Access Control | Critical | Identifies sensitive state mutations missing caller authorization modifiers. |
| **Family B** | `tx_origin_authorization` | Vulnerable tx.origin Authorization | Access Control | High | Flags authentication checks using `tx.origin == owner` subject to phishing attacks. |
| **Family B** | `unprotected_initializer` | Unprotected Initializer Function | Access Control | Critical | Flags proxy initialization functions missing the `initializer` modifier. |
| **Family C** | `division_by_zero` | Potential Division by Zero | Numeric Safety | High | Detects integer division where divisor is an unchecked function argument. |
| **Family C** | `precision_loss_division_before_multiplication` | Precision Loss in Integer Math | Numeric Safety | Medium | Flags integer division performed prior to multiplication operations. |
| **Family D** | `unchecked_low_level_call` | Unchecked Low-Level Call | Low-Level Calls | High | Identifies raw `.call()` or `.send()` calls whose return boolean is unverified. |
| **Family D** | `arbitrary_delegatecall` | Arbitrary Delegatecall Target | Low-Level Calls | Critical | Flags `delegatecall` targeting addresses controlled by user parameters or mutable state. |
| **Family E** | `stale_oracle_data` | Stale Chainlink Oracle Data | Oracle | High | Flags Chainlink `latestRoundData()` queries missing round completeness and timestamp checks. |
| **Family E** | `spot_price_manipulation` | Spot Price Manipulation | Oracle | High | Detects valuation derived directly from spot AMM reserves without TWAP. |
| **Family F** | `push_payment_dos` | Denial of Service via Push Payment | DoS | Medium | Detects external transfers inside loops where a single recipient reversion halts execution. |
| **Family F** | `unbounded_loop_gas_limit` | Unbounded Loop Gas Limit | DoS | Medium | Flags loops bounded by dynamic storage arrays that can grow until block gas exhaustion. |
| **Family G** | `missing_slippage_protection` | Missing Slippage Protection | DeFi Logic | High | Flags swap functions lacking `minAmountOut` or minimum token return constraints. |
| **Family G** | `fee_on_transfer_accounting` | Fee-on-Transfer Accounting Error | DeFi Logic | Medium | Detects transfer accounting assuming received balance equals sent amount. |
| **Family H** | `unchecked_erc20_transfer` | Unchecked ERC-20 Transfer | Token Integration | Medium | Flags standard `IERC20.transfer` calls that do not inspect return booleans or use SafeERC20. |
| **Family I** | `signature_replay_missing_nonce` | Signature Replay Missing Nonce | Signatures | High | Flags signature recovery routines lacking per-user nonce tracking. |
| **Family I** | `unchecked_ecrecover_zero` | Unchecked ecrecover Zero Address | Signatures | High | Flags `ecrecover` verification missing `recovered != address(0)` validation. |
| **Family J** | `missing_storage_gap` | Missing Upgradeable Storage Gap | Upgradeability | Medium | Flags upgradeable base contracts omitting `uint256[50] __gap` storage reservations. |
| **Family K** | `weak_randomness` | Weak On-Chain Randomness | Solidity Specific | High | Detects randomness derived from `block.timestamp`, `blockhash`, or `prevrandao`. |
| **Family K** | `missing_zero_address_validation` | Missing Zero-Address Setter Validation | Solidity Specific | Low | Flags critical address setter functions missing `require(addr != address(0))`. |

---

## 6. Evidence-Based Risk Scoring

ExploitReplay calculates an overall risk score ($0 \dots 100$) using a transparent multi-dimensional weighted model implemented in [`risk_scorer.py`](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/backend/app/services/security_engine/risk_scorer.py):

$$\text{Overall Score} = \min\left(100, \sum_{i} w_i \cdot S_i + \text{Bonus}_{\text{dynamic}}\right)$$

### Dimensions and Weights

| Dimension | Weight | Description | Scoring Basis |
| :--- | :---: | :--- | :--- |
| **Severity ($S_{\text{sev}}$)** | **35%** | Vulnerability severity | Critical = 100, High = 80, Medium = 50, Low = 25, Informational = 5 |
| **Confidence ($S_{\text{conf}}$)** | **15%** | Analyzer confidence | Normalized detector confidence ($0.0 \dots 1.0 \times 100$) |
| **Exploitability ($S_{\text{exploit}}$)** | **20%** | Ease of exploit execution | Dynamic reproduction = 100; static inferred = $40 \dots 80$; theoretical = 20 |
| **Reachability ($S_{\text{reach}}$)** | **15%** | Entry point accessibility | Public/external unauthenticated = 100; authenticated = 50; internal = 20 |
| **Economic Impact ($S_{\text{impact}}$)** | **15%** | Potential financial loss | Direct drain of funds = 100; state corruption = 70; griefing / DoS = 40 |

### Risk Level Thresholds
- **CRITICAL**: $\text{Score} \ge 85$
- **HIGH**: $70 \le \text{Score} < 85$
- **MEDIUM**: $45 \le \text{Score} < 70$
- **LOW**: $20 \le \text{Score} < 45$
- **INFORMATIONAL**: $\text{Score} < 20$

---

## 7. Visual Security Explorer (VSE)

The Visual Security Explorer is a core module that provides an interactive security workspace within ExploitReplay:

- **Interactive Topology Canvas**: Powered by React Flow, contracts render as primary containers with child nodes for public functions, state variables, modifiers, and identified security findings.
- **Hierarchical Edge Semantics**:
  - `INHERITS`: Cross-contract inheritance relationships.
  - `IMPORTS`: Source file dependency imports.
  - `CONTAINS`: Contract containment of functions and state variables.
  - `WRITES`: Function state variable mutation.
  - `READS`: Function state variable access.
  - `TARGETS`: Vulnerability finding to target function/variable linkage.
- **Line-Targeted Source Code Viewer**: Clicking a finding or selecting "Inspect Source" opens the code viewer focused directly on the vulnerable line.
- **Durable Finding Review Lifecycle**: Findings track full audit review states (`OPEN` $\to$ `UNDER_REVIEW` $\to$ `FIXED_PENDING_VERIFICATION` $\to$ `VERIFIED_FIXED` $\to$ `ACCEPTED_RISK`) persisted durably in PostgreSQL with user attribution.
- **Engine Telemetry Panel**: Live inspection view showing execution durations, status badges, and findings generated across each pipeline stage.

---

## 8. Installation & Local Setup

### Prerequisites
- **Node.js**: v18.x or v20+ recommended
- **Python**: 3.10+ (tested on Python 3.12, 3.13, and 3.14)
- **Slither** *(optional, for full Slither analysis)*: `pip install slither-analyzer`
- **Foundry** *(optional, for local EVM replay tests)*: [getfoundry.sh](https://getfoundry.sh/)

---

### Backend Setup (FastAPI)

1. **Activate Virtual Environment**:
   ```powershell
   # Windows PowerShell
   backend\venv\Scripts\Activate.ps1

   # Linux / macOS
   source backend/venv/bin/activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file in the root or `backend/` directory:
   ```env
   ENVIRONMENT=development
   PAYMENT_DEMO_MODE=true
   DATABASE_URL=sqlite+aiosqlite:///./exploitreplay.db
   # Optional: Configure Supabase for cloud persistence
   # SUPABASE_DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/postgres
   # Optional: Configure Gemini AI security explanation layer
   # GEMINI_API_KEY=AIzaSy...
   ```
   > **Zero-Config Database**: If `SUPABASE_DATABASE_URL` is omitted, ExploitReplay automatically initializes a local SQLite database (`exploitreplay.db`) using SQLAlchemy 2.0 with platform-independent GUID support. No external database setup is required!

4. **Run Backend Tests**:
   ```bash
   python -m pytest backend/tests -v
   ```
   *(All 118 tests pass with 100% pass rate).*

5. **Start API Server**:
   ```bash
   python -m uvicorn app.main:app --reload --port 8000
   ```
   - Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
   - ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### Frontend Setup (Next.js 16)

1. **Install Dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment Variables**:
   Ensure `frontend/.env.local` contains:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   NEXT_PUBLIC_PAYPAL_CLIENT_ID=sb
   NEXT_PUBLIC_PAYMENT_DEMO_MODE=true
   ```

3. **Start Development Server**:
   ```bash
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000) in your browser.

4. **Build for Production**:
   ```bash
   npm run build
   ```
   *(All 17 static and dynamic pages compile cleanly with zero TypeScript errors).*

---

## 9. REST API Documentation

All API routes are served under `/api/v1` with authentication enforcement.

### Visual Security Explorer & Ingestion
- `POST /api/v1/visual-analysis/projects`: Create a new visual analysis project.
- `POST /api/v1/visual-analysis/projects/{id}/upload-zip`: Upload a multi-file Solidity ZIP archive with path traversal protection.
- `POST /api/v1/visual-analysis/projects/{id}/files`: Ingest individual or pasted Solidity source files.
- `POST /api/v1/visual-analysis/projects/{id}/analyze`: Triggers the Master Security Analysis Orchestrator.
- `GET /api/v1/visual-analysis/projects/{id}`: Returns project summary, severity counts, and risk score.
- `GET /api/v1/visual-analysis/projects/{id}/graph`: Returns the React Flow node/edge topology.
- `GET /api/v1/visual-analysis/projects/{id}/findings`: Returns identified findings with review statuses.
- `GET /api/v1/visual-analysis/projects/{id}/attack-paths`: Returns synthesized exploit paths with evidence taxonomy.
- `GET /api/v1/visual-analysis/projects/{id}/source-file`: Securely fetches contract source code with traversal defense.
- `GET /api/v1/visual-analysis/projects/{id}/pipeline-stages`: Returns real pipeline execution telemetry.
- `GET /api/v1/visual-analysis/detector-coverage`: Returns the static 11-family coverage matrix.
- `PATCH /api/v1/visual-analysis/findings/{finding_id}/status`: Updates finding review status with audit logs.

### Core Analyses & Replay
- `POST /api/v1/analyses`: Dispatches standard single-contract AST and Slither analysis.
- `GET /api/v1/analyses/{id}`: Retrieves analysis job status, summary, and findings.
- `GET /api/v1/investigations/{finding_id}`: Returns historical exploit correlations (The DAO, Lendf.Me, Parity).
- `POST /api/v1/replay/execute`: Dispatches sandboxed Foundry EVM test reproduction.
- `POST /api/v1/replay/verify-patch`: Executes comparative patch regression analysis.

### Payments & Entitlements
- `GET /api/v1/payments/plans`: Returns catalog tiers (Basic Scan $19, Advanced Investigation $49, Full Validation $99).
- `POST /api/v1/payments/create-order`: Generates a PayPal REST v2 order.
- `POST /api/v1/payments/capture-order`: Captures order and provisions user entitlements.
- `POST /api/v1/payments/demo-checkout`: Instant zero-cost local test upgrade in demo mode.

---

## 10. Testing & Quality Assurance

ExploitReplay maintains continuous automated test coverage across the full stack:

```
================= 118 passed, 6 skipped, 6 warnings in 59.02s =================
```

### Test Suite Structure
- `backend/tests/test_advanced_security_engine.py` (14 tests): Validates compiler AST parsing, CFG ordering, taint propagation, 11 detector families, risk scoring dimensions, and orchestrator execution.
- `backend/tests/test_vse_persistence_and_auth.py` (4 tests): Verifies multi-user project isolation, durable database persistence across restarts, audit review tracking, and path traversal rejection.
- `backend/tests/test_vse_graph_engine.py` (1 test): Full end-to-end multi-file pipeline test (Upload $\to$ Slither $\to$ Analyze $\to$ Graph $\to$ Attack Paths $\to$ Review Update).
- `backend/tests/test_vse_provenance_and_security.py` (1 test): Verifies node/edge provenance and strict `STATIC_EVIDENCE` / `INFERRED` evidence classification.
- `backend/tests/test_vse_connectivity_and_cors.py` (4 tests): CORS headers, pasted code submission, and invalid ZIP rejection.
- `backend/tests/test_vse_ingestion.py` (3 tests): Safe ZIP extraction, Zip-Slip attack defense, and relative dependency resolution.
- `backend/tests/test_api.py`, `test_auth_jwt.py`, `test_slither_integration.py`, `test_paypal_checkout.py`, `test_patch_verification.py`, `test_vulnerability_engine_accuracy.py` (91 tests): Authentication, historical correlation, PayPal checkout, and patch verification.

---

## Dynamic EVM Replay & Foundry/Anvil Integration

ExploitReplay features a dedicated, local EVM replay engine to empirically verify findings:

- **Isolated Anvil Daemon**: Spawns ephemeral, local Anvil nodes with automated port assignment and JSON-RPC health verification (`eth_blockNumber`).
- **Contract Deployment & Test Harness**: Deploys compiled contract bytecode onto the local EVM and runs controlled test scenarios via Forge.
- **Hierarchical Call Traces**: Parses `-vvv` execution traces into an interactive call tree (caller, target, gas, and revert analysis).
- **Asynchronous Execution Stepper**: 7-stage live progress stepper (`initializing` → `compiling` → `booting_evm` → `deploying` → `executing_test` → `analyzing_traces` → `completed`).
- **Safety First**: Runs strictly in local sandbox environments with zero network access and automatic process cleanup.
- **Documentation**: See [docs/dynamic-replay.md](docs/dynamic-replay.md) for architecture, API specifications, and usage instructions.

---

## PayPal Monetization & Checkout Integration

ExploitReplay integrates PayPal REST API v2 (Orders v2) for subscription and pay-per-analysis monetization:

- **Server-Enforced Catalog**: Three pricing tiers (`Basic Scan` @ $19, `Advanced Investigation` @ $49, and `Full Validation` @ $99 in beta). Prices and entitlements are strictly server-side.
- **Verification & Capture**: Frontend initiates orders via backend, PayPal JS SDK renders the checkout buttons, and backend verifies amounts and currencies before provisioning entitlements.
- **Idempotency & Webhooks**: Handlers for `PAYMENT.CAPTURE.COMPLETED`, `DENIED`, `REFUNDED`, and `REVERSED` with event deduplication.
- **Documentation**: See [PAYPAL_SETUP.md](PAYPAL_SETUP.md) for sandbox test accounts, webhook registration, and live deployment configuration.

---

## 11. Visual Tour & Demonstration

### 1. Main Dashboard & Workspace
The central hub displaying user projects, analysis history, security risk metrics, and quick actions.
![Main Dashboard](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/01_initial_landing.png)

### 2. Multi-File Project Ingestion
Support for drag-and-drop ZIP archives and individual contract uploads with client-side validation.
![Upload Modal](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/02_upload_modal.png)

### 3. Multi-Contract Source Paste
Allows direct pasting and naming of multiple interrelated Solidity source files.
![Paste Contracts](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/03_paste_contracts.png)

### 4. Interactive Security Graph Topology
Visual representation of contracts, functions, state variables, and vulnerability edges powered by React Flow.
![Graph Topology](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/04_graph_rendered.png)

### 5. Node-Selected Context Inspector
Selecting any node opens a context drawer displaying functions, state reads/writes, modifiers, and findings.
![Context Inspector](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/05_node_selected_inspector.png)

### 6. Line-Targeted Source Code Viewer
Directly inspects the underlying source code focused on the exact vulnerable line.
![Source Viewer](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/06_source_viewer.png)

### 7. Synthesized Attack Paths
Chronological, evidence-backed exploit sequences detailing attacker interactions and state mutations.
![Attack Paths](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/07_attack_paths_tab.png)

### 8. Durable Audit Finding Review Status
Auditors can transition findings through review stages (`OPEN` $\to$ `UNDER_REVIEW` $\to$ `FIXED_PENDING_VERIFICATION`).
![Review Status](https://raw.githubusercontent.com/The-Lazy-Four/ExploitReplay/docs/comprehensive-readme-and-attribution/docs/screenshots/08_status_updated.png)

---

## 12. Repository Layout

```
ExploitReplay/
├── backend/
│   ├── app/
│   │   ├── api/v1/                   # FastAPI REST API endpoints
│   │   │   ├── analyses.py           # Analysis dispatch and polling
│   │   │   ├── contracts.py          # Contract upload and retrieval
│   │   │   ├── findings.py           # Findings management
│   │   │   ├── investigations.py     # Historical incident correlation
│   │   │   ├── payments.py           # PayPal Orders v2 & demo checkout
│   │   │   ├── projects.py           # Project workspace management
│   │   │   ├── replay.py             # Foundry exploit replay runner
│   │   │   └── visual_analysis.py    # Visual Security Explorer router
│   │   ├── core/                     # Database engine and app settings
│   │   ├── models/entities.py        # SQLAlchemy 2.0 async ORM models
│   │   ├── schemas/                  # Pydantic v2 validation models
│   │   ├── security/auth.py          # Supabase JWT authentication
│   │   └── services/
│   │       ├── graph_engine.py       # React Flow graph topology builder
│   │       ├── ingestion_manager.py  # Multi-file & safe ZIP unpacker
│   │       ├── slither_runner.py     # Slither CLI static analysis runner
│   │       ├── solidity_ast.py       # Structural Solidity parser
│   │       └── security_engine/      # Advanced Security Intelligence Engine
│   │           ├── compiler_ast.py   # Layer A: Compiler & semantic AST engine
│   │           ├── cfg_engine.py     # Layer C: Control-Flow Graph engine
│   │           ├── taint_engine.py   # Layer D: Data-Flow & Taint engine
│   │           ├── detector_registry.py # Layer G: 11-family detector registry
│   │           ├── detectors/        # 17 specialized vulnerability detectors
│   │           ├── symbolic_adapter.py  # Layer E: Mythril / Halmos adapter
│   │           ├── fuzzing_adapter.py   # Layer F: Dynamic Foundry fuzzer adapter
│   │           ├── risk_scorer.py    # Multi-dimensional risk score model
│   │           ├── attack_path_synthesizer.py # Attack path synthesizer
│   │           ├── gemini_explainer.py  # Gemini AI security explainer
│   │           └── orchestrator.py   # Master Security Analysis Orchestrator
│   └── tests/                        # 118 Pytest unit & integration tests
│       ├── fixtures/security_engine/ # Positive & negative Solidity contract pairs
│       └── test_*.py                 # Test suites covering all modules
│
├── frontend/
│   ├── src/
│   │   ├── app/                      # Next.js 16 App Router pages
│   │   │   ├── page.tsx              # Landing page
│   │   │   ├── dashboard/page.tsx    # Main dashboard
│   │   │   ├── visual-explorer/page.tsx # Visual Security Explorer workspace
│   │   │   ├── workspace/page.tsx    # Monaco Solidity IDE workspace
│   │   │   ├── pricing/page.tsx      # Pricing and entitlement hub
│   │   │   └── investigations/[id]/  # Incident investigation deep-dive
│   │   ├── components/
│   │   │   ├── visual_explorer/      # Graph view, inspectors, code viewer, upload
│   │   │   ├── layout/AppShell.tsx   # Dashboard layout and navigation
│   │   │   ├── pricing/              # Pricing modal and plan popover
│   │   │   └── payments/             # PayPal checkout button
│   │   ├── lib/visualAnalysisApi.ts  # Visual analysis API client
│   │   └── types/visual_explorer.ts  # Shared TypeScript interfaces
│   └── package.json                  # Next.js 16 & dependencies
│
├── docs/
│   ├── api-contract.md               # API schema specification
│   └── architecture.md               # Architecture details
│
├── .env.example                      # Unified environment variables template
├── PAYPAL_SETUP.md                   # PayPal developer onboarding guide
└── README.md                         # Master project documentation
```

---

## 13. Limitations & Roadmap

### Current Limitations
- **Dynamic Reproduction Dependency**: Exploit reproduction via Foundry requires a locally installed `forge` binary on the host system. When absent, exploitability is honestly classified as `STATIC_INFERRED` rather than falsely asserting reproduction.
- **Symbolic Solver Execution Time**: Symbolic constraint analysis via Mythril or Halmos is path-exhaustive; large contracts with deep loop iterations may timeout without bounding options.
- **Compiler Version Range**: The semantic AST parser supports Solidity `^0.8.0` up to `0.8.28`. Contracts requiring legacy `0.4.x` or `0.5.x` constructs are analyzed via Slither fallback.

### Future Roadmap
- [ ] **Automated Invariant Generator**: Auto-generate Foundry invariant test suites directly from detected attack paths.
- [ ] **Mainnet RPC Forking**: Fork mainnet state via Anvil / Hardhat to test exploit replay against real deployed protocol balances.
- [ ] **Cross-Contract Taint Tracking via Bytecode**: Combine EVM symbolic traces with decompiled bytecode for unverified external contracts.
- [ ] **Automated GitHub PR Bot**: GitHub Action integration that comments visual attack paths directly on pull requests.

---

## 14. Contributors & Acknowledgments

ExploitReplay is maintained by the core team with specialized contributions across milestone implementations:
- **Partha Sarathi Sarkar** (`@atomic.here007`): Main Project Ideationer, Lead Backend Developer, Tester, and Refiner.
- **Souvik Dey** (`@Souvik-Dey-2029`): Core Developer & Lead Software Architect.
- **Samrat Chatterjee** (`@samrat9474457`): Initial prototype Slither integration branch (PR #4).
- **Snehasis Chakraborty** (`@csnehasis2`): Patch verification test helpers (PR #3).

---

## 15. License

Distributed under the **MIT License**. See `LICENSE` for more information.

Copyright © 2026 ExploitReplay Team. Designed and developed by **Partha Sarathi Sarkar** and **Souvik Dey**.
