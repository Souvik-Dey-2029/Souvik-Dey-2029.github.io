# ExploitReplay

> **Evidence-Based Smart Contract Security Investigation Platform**

ExploitReplay is a smart-contract security investigation platform engineered to help developers analyze and audit Solidity smart contracts by combining:

- **Static Security Analysis**: Slither 0.11.6 static analysis, compiler pragma resolution, AST linting, and taint propagation.
- **Dynamic EVM Replay**: Controlled Foundry/Anvil test execution with network-isolated local EVM instances, hierarchical call trace extraction, and empirical vulnerability verification.
- **Historical Exploit Intelligence**: Curated corpus of real-world Web3 exploits, post-mortems, and attack preconditions.
- **Retrieval-Augmented Generation (RAG)**: Context-grounded explanation and verification using Supabase pgvector.
- **Comparative Patch Verification**: Automated regression testing proving whether security patches neutralize vulnerabilities while preserving intended business logic.
- **Remediation & Reports**: Actionable code diffs, audit reports, and invariant recommendations.

---

## Architecture & Monorepo Structure

```
exploitreplay/
├── frontend/                     # Next.js 14+ (App Router), TypeScript, Tailwind CSS, Monaco Editor
│   ├── src/
│   │   ├── app/                  # App Router pages (Dashboard, Projects, Workspace, Findings, Reports, etc.)
│   │   ├── components/           # Reusable UI primitives (Badges, Buttons, Modals, Editor, Navigation)
│   │   ├── lib/                  # Centralized FastAPI client & Supabase auth wrapper
│   │   └── types/                # TypeScript interfaces and contracts
│   └── package.json
│
├── backend/                      # Python FastAPI Security Engine
│   ├── app/
│   │   ├── main.py               # FastAPI entrypoint, CORS & lifespan configuration
│   │   ├── api/v1/               # Versioned REST endpoints (health, projects, contracts, analyses, findings)
│   │   ├── core/                 # Config & SQLAlchemy 2.0 async database engine
│   │   ├── models/               # SQLAlchemy ORM declarative entities
│   │   ├── schemas/              # Pydantic v2 validation models
│   │   ├── security/             # Zero-trust Supabase JWT verification
│   │   └── services/             # Storage handlers and static analysis engine
│   ├── tests/                    # Pytest test suite with asynchronous client
│   ├── requirements.txt          # Python dependencies
│   ├── pytest.ini                # Pytest configuration
│   └── Dockerfile                # Production container specification (Render/ECS compatible)
│
├── database/
│   └── schema/
│       └── 001_initial_schema.sql # Complete Supabase PostgreSQL DDL with Row Level Security (RLS)
│
├── docs/
│   ├── architecture.md           # System topology and security guardrails
│   ├── api-contract.md           # API specification and sample payloads
│   └── development-setup.md      # Detailed developer setup instructions
│
├── .env.example                  # Environment configuration template
├── .gitignore
└── README.md
```

---

## Getting Started

### 1. Prerequisites
- **Node.js**: v18.x or higher (v20+ recommended)
- **Python**: 3.10+ (tested on Python 3.14)
- **Git**

### 2. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

---

### 3. Backend Setup (FastAPI)

1. **Activate Virtual Environment**:
   ```bash
   # Windows PowerShell
   backend\venv\Scripts\Activate.ps1
   # Linux / macOS
   source backend/venv/bin/activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Run Unit & Integration Tests**:
   ```bash
   cd backend
   pytest
   ```

4. **Start Backend Server**:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
   Interactive Swagger documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### 4. Frontend Setup (Next.js)

1. **Install Dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Run Development Server**:
   ```bash
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000) in your browser.

3. **Build Production Distribution**:
   ```bash
   npm run build
   ```

---

## Database & Supabase Integration

ExploitReplay uses **Supabase PostgreSQL** with strict Row Level Security (RLS):

1. **Schema Deployment**: Execute `database/schema/001_initial_schema.sql` in your Supabase SQL editor.
2. **Tables**:
   - `profiles`: Authenticated developer identities linked to `auth.users`.
   - `projects`: Isolated project workspaces owned by users.
   - `contracts`: Uploaded Solidity source files and compiler targets.
   - `analyses`: Security scan records with status tracking.
   - `analysis_jobs`: Asynchronous worker progress and stages (`queued`, `processing`, `completed`).
   - `findings`: Evidence-based vulnerability findings with verification status.
3. **Private Storage**:
   - Create private storage buckets named `contracts` and `reports`.
   - Never expose contract source code publicly.
4. **Local Fallback Mode**:
   - If Supabase environment variables are omitted, ExploitReplay automatically runs with a local SQLite database and development authentication bypass, allowing full local evaluation without setup friction.

---

## Security Model & Zero-Trust Verification

- **Never Trust Frontend User IDs**: All protected FastAPI endpoints resolve user identity exclusively through verified Supabase JWT Bearer tokens (`sub` claim).
- **Subprocess & Sandbox Isolation**: Solidity code is treated as untrusted input. Analysis and future test executions run within isolated containers without network egress.
- **No Fabricated Evidence**: Findings represent genuine AST taint analysis, control-flow checks, and curated historical incident signatures (e.g. The DAO, Lendf.Me, Parity).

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
- **Documentation**: See [PAYPAL_SETUP.md](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/PAYPAL_SETUP.md) for sandbox test accounts, webhook registration, and live deployment configuration.

---

## License
MIT

