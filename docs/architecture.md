# ExploitReplay — System Architecture & Topology

ExploitReplay is a hybrid smart-contract security platform combining deterministic static AST inspection, historical exploit similarity search (BM25 + opcode vectors), AI-assisted exploit scenario synthesis, and Foundry-based EVM execution reproduction.

---

## 1. High-Level System Architecture

ExploitReplay is organized as a decoupled monorepo structured for both standalone local development and unified single-project deployment on Vercel.

```mermaid
flowchart TB
    subgraph Client["Client Browser"]
        UI["Next.js 16 App Router\n(React 19, Tailwind, Framer Motion)"]
        Monaco["Monaco Solidity Editor"]
        CanvasField["SecurityDataField\n(Interactive Canvas Grid)"]
    end

    subgraph Edge["Vercel Edge & Routing"]
        VercelJson["Unified Routing Layer (vercel.json)"]
        RewriteFrontend["/* -> Next.js Frontend"]
        RewriteBackend["/api/* -> FastAPI Application"]
    end

    subgraph Backend["FastAPI Backend (Python 3.10-3.13)"]
        MainApp["app.main:app\n(CORS, Error Middleware, Router Registry)"]
        AuthMiddleware["Security / JWT Verification\n(Supabase fail-closed / Dev bypass)"]

        subgraph Routers["API Routers (/api/v1)"]
            R_Health["/health"]
            R_Proj["/projects"]
            R_Cont["/contracts"]
            R_Anal["/analyses"]
            R_Find["/findings"]
            R_Inves["/investigations"]
            R_Rep["/reports"]
            R_Inc["/incidents"]
            R_Repl["/replays"]
            R_Pay["/payments"]
        end

        subgraph CoreEngine["Core Security & Replay Engine"]
            ASTParser["Solidity AST Engine\n(Regex / Semantic Fallback)"]
            Retrieval["Historical Exploit Engine\n(BM25 + Semantic Matching)"]
            Foundry["Foundry Replay Runner\n(CLI Sandbox / Remote / Structural)"]
            AIInvestigator["AI Investigation Engine\n(Synthesis & Remediation)"]
            ReportGen["Report Generator\n(JSON / Markdown / HTML / PDF)"]
        end
    end

    subgraph DataTier["Data & Storage Tier"]
        DB[(PostgreSQL / Supabase\nvia Async SQLAlchemy 2.0)]
        SQLite[(Local SQLite Fallback\nsqlite+aiosqlite)]
        S3Storage["Supabase Storage / S3\n(Contracts, Proofs, Artifacts)"]
        ExploitCorpus[("Historical Exploit Corpus\n(data/historical_exploits.json)")]
    end

    subgraph RemoteExecution["External Compute (Optional)"]
        ForgeService["External Foundry Execution Service\n(FOUNDRY_EXECUTION_SERVICE_URL)"]
    end

    UI --> VercelJson
    VercelJson --> RewriteFrontend
    VercelJson --> RewriteBackend
    RewriteFrontend --> UI
    RewriteBackend --> MainApp

    MainApp --> AuthMiddleware
    AuthMiddleware --> Routers

    R_Anal --> ASTParser
    R_Anal --> Retrieval
    R_Repl --> Foundry
    R_Inves --> AIInvestigator
    R_Rep --> ReportGen

    Retrieval --> ExploitCorpus
    Foundry -.-> ForgeService
    MainApp --> DB
    MainApp -.-> SQLite
    MainApp --> S3Storage
```

---

## 2. Monorepo Structural Breakdown

```
ExploitReplay/
├── api/
│   └── index.py               # Vercel serverless function entrypoint (wraps backend.app.main:app)
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py        # Dependency injection (DB session, current user)
│   │   │   └── v1/            # API Route definitions
│   │   │       ├── health.py
│   │   │       ├── projects.py
│   │   │       ├── contracts.py
│   │   │       ├── analyses.py
│   │   │       ├── findings.py
│   │   │       ├── investigations.py
│   │   │       ├── reports.py
│   │   │       ├── incidents.py
│   │   │       ├── replays.py
│   │   │       └── payments.py
│   │   ├── core/
│   │   │   ├── config.py      # Pydantic v2 BaseSettings
│   │   │   └── security.py    # Password hashing & JWT helpers
│   │   ├── db/
│   │   │   ├── base.py        # Declarative base & entity imports
│   │   │   └── session.py     # Async session maker & engine
│   │   ├── models/
│   │   │   └── entities.py    # SQLAlchemy 2.0 async models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── analysis_engine.py    # Orchestration of AST + Retrieval
│   │   │   ├── solidity_ast.py       # AST parsing & pattern detection
│   │   │   ├── retrieval_engine.py   # BM25 exploit intelligence retrieval
│   │   │   ├── foundry_runner.py     # EVM replay executor & structural analyzer
│   │   │   ├── ai_investigation.py   # AI exploit synthesis & patch guidance
│   │   │   └── report_generator.py   # Multi-format report builder
│   │   ├── main.py            # FastAPI application factory
│   │   └── auth.py            # Supabase fail-closed JWT verification middleware
│   ├── tests/                 # Pytest async unit & integration tests
│   ├── data/
│   │   └── historical_exploits.json  # Curated real-world Web3 exploit dataset
│   └── requirements.txt       # Production backend Python dependencies
├── frontend/
│   ├── src/
│   │   ├── app/               # Next.js 16 App Router pages
│   │   │   ├── page.tsx       # Public Neo-Brutalist landing page
│   │   │   ├── login/         # Interactive security-themed login
│   │   │   ├── register/      # Registration page
│   │   │   ├── dashboard/     # Project & analysis dashboard (protected)
│   │   │   ├── workspace/     # Contract analysis workspace (protected)
│   │   │   ├── replays/       # Exploit replay runner & trace viewer
│   │   │   └── reports/       # Audit & verification reports
│   │   ├── components/        # UI & Neo-Brutalist components
│   │   │   ├── SecurityDataField.tsx   # Canvas-based cursor reveal background
│   │   │   ├── HeroTerminal3D.tsx     # Perspective 3D interactive terminal
│   │   │   ├── Navigation.tsx         # Responsive header & auth state
│   │   │   ├── MetricCounters.tsx     # Animated stat counters
│   │   │   └── CustomCursor.tsx       # Custom scanner cursor
│   │   ├── context/
│   │   │   └── AuthProvider.tsx       # Supabase session & 14-day inactivity manager
│   │   └── lib/
│   │       ├── api.ts         # Axios/Fetch API client wrapper
│   │       └── supabase.ts    # Supabase browser client & token management
│   ├── package.json           # Next.js 16, React 19, Framer Motion dependencies
│   └── tailwind.config.ts     # Neo-Brutalist design tokens & theme configuration
├── database/
│   ├── migrations/            # Raw SQL migrations (001_initial_schema.sql, 002_user_profiles.sql)
│   └── seed/                  # Reference initial seed data
├── vercel.json                # Vercel Services multi-framework configuration
└── vercel.serverless-fallback.json # Standard Vercel Serverless routing fallback
```

---

## 3. Core Component Interactions & Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Auditor as Security Researcher
    participant UI as Next.js Frontend
    participant Gateway as Vercel Routing / Proxy
    participant API as FastAPI Router
    participant AST as Solidity AST Engine
    participant Retrieval as Retrieval Engine
    participant DB as Supabase PostgreSQL
    participant Foundry as Foundry Runner

    Auditor->>UI: Paste / Upload Solidity Contract
    UI->>Gateway: POST /api/v1/analyses (with Bearer JWT)
    Gateway->>API: Route to analyses router
    API->>API: Verify JWT signature & active session
    API->>AST: Parse AST & Detect Patterns (CEI, Access Control, Math)
    AST-->>API: AstAnalysisResult (vulnerabilities, AST tree, metrics)
    API->>Retrieval: Query BM25 Corpus for Matching Historical Exploits
    Retrieval-->>API: List of HistoricalExploits (DAO, Euler, Cream, Nomad, etc.)
    API->>DB: Persist Analysis & Findings records
    API-->>UI: AnalysisResponse (Analysis ID, Findings, Exploit matches)
    
    Auditor->>UI: Request Foundry Replay Execution
    UI->>Gateway: POST /api/v1/replays/run/{analysis_id}
    Gateway->>API: Route to replays router
    API->>Foundry: Execute Replay (Local forge / Remote Runner / Structural fallback)
    Foundry-->>API: ReplayExecutionResult (status, execution trace, gas, state diff)
    API->>DB: Record Replay execution trace
    API-->>UI: ReplayExecutionResponse
```

---

## 4. Architectural Design Principles

1. **Deterministic Core with Probabilistic Enrichment**: The primary vulnerability identification does not rely solely on LLMs. Static AST inspection and deterministic Checks-Effects-Interactions (CEI) state mutation tracking form the ground truth. AI is used downstream for scenario formulation, incident summarization, and patch generation.
2. **Fail-Closed Security**: Authentication uses cryptographically validated Supabase JWT tokens via `SUPABASE_JWT_SECRET`. Development bypasses are disabled by default and rejected if `ENVIRONMENT=production`.
3. **Execution Portability**: EVM exploit execution adapts to the environment:
   - When Foundry CLI (`forge`) is installed locally or in a container, native sandboxed tests run with custom fork blocks.
   - When deployed on serverless environments where `forge` is absent, execution seamlessly delegates to an external Foundry Runner service via `FOUNDRY_EXECUTION_SERVICE_URL` or runs an in-depth deterministic structural simulation that labels output diagnostics transparently.
4. **Single-Origin Deployment**: Frontend and API coexist behind a single domain, eliminating complex cross-origin resource sharing (CORS) preflights in production and ensuring cookie/token isolation.
