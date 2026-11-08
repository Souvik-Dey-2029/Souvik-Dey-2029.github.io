# ExploitReplay

> **Evidence-Based Smart Contract Security Investigation & Exploit Replay Platform**

ExploitReplay is a full-stack smart-contract security audit and investigation platform engineered to help Web3 developers, auditors, and security researchers detect, investigate, and replay vulnerabilities in Solidity smart contracts.

The platform uniquely combines:
- **Static Security Analysis Engine**: Fast Solidity AST parsing, control-flow graphing, reentrancy Checks-Effects-Interactions (CEI) validation, inline authorization inspection, and taint propagation.
- **Historical Exploit Intelligence**: Curated corpus of real-world Web3 exploits (The DAO, Lendf.Me, Parity Multi-sig) with verified attack preconditions, root-cause mechanisms, and evidence links.
- **Foundry EVM Replay & Patch Verification**: Sandboxed test execution verifying whether proposed remediation patches eliminate the exploit vector without introducing functional regressions.
- **Full PayPal Monetization & Entitlement Lifecycle**: Tiered analysis packages (Basic Scan, Advanced Investigation, Full Validation) powered by PayPal Orders v2 with instant local test checkout in **Payment Demonstration Mode**.
- **Modern Responsive SaaS Experience**: Authentication-aware landing page, interactive pricing modal, top-navbar plans popover, dedicated `/pricing` hub, and live contract workspace.

---

## Key Capabilities

### 1. Static AST Security Analysis
- Inspects contract ASTs for state-changing operations executed after external calls (reentrancy).
- Distinguishes genuine access-control modifiers and inline authorization checks (`require(msg.sender == owner)`) from unverified modifiers.
- Detects critical operations including unprotected `selfdestruct`, unverified proxy delegatecalls, and arbitrary token transfers.

### 2. Historical Incident Correlation & Preconditions
- Grounded correlation engine connecting discovered findings to documented Web3 incidents:
  - **The DAO**: Reentrancy on balance deduction following raw ETH transfer.
  - **Lendf.Me**: ERC-777 hook reentrancy altering supply calculations.
  - **Parity Multi-sig (Wallet Library)**: Uninitialized library contract state and unprotected `initWallet` / `kill` calls.
- Classifies attack preconditions into **Directly Verified Source Evidence**, **Heuristic Indications**, and **Missing / Unknown Conditions**.
- Clear attribution: unsupported attack mechanisms are never presented as confirmed matches, preventing false positives.

### 3. Foundry EVM Replay & Verification
- Automated reproduction harnesses generating Foundry test contracts targeting identified vulnerabilities.
- Comparative patch verification: evaluates contract test results before and after security patches (`PATCH_VERIFIED`, `REGRESSION_DETECTED`).

### 4. Complete PayPal Monetization & Entitlements
- **Catalog & Tiers**:
  - **Basic Scan ($19 / scan)**: Fast AST static security analysis, high-confidence vulnerability detection, downloadable markdown report.
  - **Advanced Investigation ($49 / analysis - Most Popular)**: Everything in Basic plus historical exploit intelligence, attack precondition breakdown, root-cause correlation, and remediation diff generation.
  - **Full Validation ($99 / verification - Beta / Coming Soon)**: Everything in Advanced plus automated Foundry EVM replay tests and comparative patch regression testing.
- **PayPal Orders v2 Integration**: Backend creates, captures, and audits orders against PayPal REST API v2 with signature verification and webhook idempotency.
- **Payment Demonstration Mode (`PAYMENT_DEMO_MODE=true`)**: Instant, zero-cost sandbox checkout enabling reviewers and team members to test complete end-to-end upgrade workflows without needing PayPal credentials or sandbox accounts.

---

## Monorepo Architecture

```
exploitreplay/
├── frontend/                         # Next.js 16 (Turbopack), React 19, TypeScript, Tailwind CSS
│   ├── src/
│   │   ├── app/                      # App Router pages
│   │   │   ├── page.tsx              # Landing page (hero, features, live terminal demo, workflow)
│   │   │   ├── pricing/page.tsx      # Dedicated billing & pricing hub (3-tier comparison & order history)
│   │   │   ├── dashboard/page.tsx    # User projects, recent analyses, quick actions
│   │   │   ├── workspace/page.tsx    # Interactive Solidity IDE (Monaco Editor) & analysis trigger
│   │   │   ├── analyses/page.tsx     # Past analyses list & statuses
│   │   │   ├── investigations/[id]/  # Deep-dive finding investigation, context, & incident correlation
│   │   │   ├── reports/[id]/         # Audit report preview, remediation diffs, & export
│   │   │   ├── settings/page.tsx     # Account settings, entitlement status, & developer API keys
│   │   │   └── auth/                 # Sign-in & sign-up flows
│   │   ├── components/
│   │   │   ├── navigation/           # LandingNavbar, ProfileMenu, Dashboard Navbar & Sidebar
│   │   │   ├── pricing/              # PricingModal, PlansPopover (anchored top-navbar quick upgrade)
│   │   │   ├── payments/             # PayPalCheckoutButton (SDK + Demo checkout button)
│   │   │   ├── workspace/            # Editor, file tree, analysis progress, console output
│   │   │   └── ui/                   # Badges, modals, cards, tabs, and skeleton loaders
│   │   ├── lib/                      # Supabase client, payment API client, and centralized FastAPI client
│   │   └── types/                    # Shared TypeScript interfaces (Payment, Analysis, Finding, etc.)
│   └── package.json
│
├── backend/                          # Python FastAPI Security Engine
│   ├── app/
│   │   ├── main.py                   # FastAPI application entrypoint, CORS, and routers
│   │   ├── api/v1/                   # REST endpoints
│   │   │   ├── analyses.py           # Analysis dispatch, status polling, and report retrieval
│   │   │   ├── contracts.py          # Contract upload and source storage
│   │   │   ├── findings.py           # Vulnerability findings retrieval & context
│   │   │   ├── investigations.py     # Finding investigation & historical exploit correlation
│   │   │   ├── payments.py           # PayPal plans, order creation, capture, demo checkout & webhooks
│   │   │   ├── projects.py           # Project workspace management
│   │   │   └── replay.py             # Foundry exploit replay execution & status
│   │   ├── core/                     # Application configuration & async database engine
│   │   ├── models/                   # SQLAlchemy ORM models (User, Entitlement, PaymentOrder, Finding, etc.)
│   │   ├── schemas/                  # Pydantic v2 validation schemas
│   │   ├── security/                 # Supabase JWT Bearer token authentication & dev bypass
│   │   └── services/                 # Business logic
│   │       ├── ast_analyzer.py       # Solidity AST visitor, CEI detector, and access control evaluator
│   │       ├── retrieval_engine.py   # Historical exploit correlation & precondition evaluator
│   │       ├── replay_runner.py      # Sandboxed Foundry test execution harness
│   │       └── paypal_service.py     # PayPal REST v2 API client and webhook signature verifier
│   ├── tests/                        # 83+ comprehensive Pytest unit & integration tests
│   ├── requirements.txt              # Backend Python dependencies
│   ├── pytest.ini                    # Pytest configuration
│   └── Dockerfile                    # Container build configuration
│
├── database/
│   └── schema/
│       └── 001_initial_schema.sql     # Supabase PostgreSQL schema with Row-Level Security (RLS)
│
├── PAYPAL_SETUP.md                   # Complete PayPal developer onboarding & webhook configuration guide
├── .env.example                      # Unified environment variables reference
└── README.md
```

---

## Three Pricing & Checkout Touchpoints

ExploitReplay provides three tailored pricing interactions designed for seamless user onboarding:

1. **Landing Page Modal (`PricingModal`)**:
   - Authenticated users clicking **"Plans & Upgrade"** in the top navigation trigger an interactive, animated modal displaying side-by-side plan comparisons with direct checkout buttons.
2. **Dashboard Navbar Popover (`PlansPopover`)**:
   - Inside the dashboard and workspace, clicking the tier pill (e.g. `PRO PLAN` / `ACTIVE`) opens a compact, non-intrusive popover showing current plan details, remaining analyses, quick upgrades, and embedded PayPal checkout without losing workspace context.
3. **Dedicated Billing Hub (`/pricing`)**:
   - Full-page destination showing comprehensive 3-column feature breakdowns, FAQ, active entitlement summary, and past PayPal order transactions.

---

## Getting Started

### Prerequisites
- **Node.js**: v18.x or higher (v20+ recommended)
- **Python**: 3.10+ (tested on Python 3.12, 3.13, and 3.14)
- **Foundry / Forge** *(optional, required for local EVM replay tests)*: [getfoundry.sh](https://getfoundry.sh/)

---

### Backend Setup (FastAPI)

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

3. **Configure Environment Variables**:
   Create a `.env` file in the root or `backend/` directory (see [.env.example](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/.env.example)):
   ```env
   ENVIRONMENT=development
   PAYMENT_DEMO_MODE=true
   DATABASE_URL=sqlite+aiosqlite:///./exploitreplay.db
   ```
   > **Note on Database**: If `SUPABASE_DATABASE_URL` is omitted, ExploitReplay automatically initializes a local SQLite database (`exploitreplay.db`) using SQLAlchemy 2.0 with GUID support. No external database setup is required for local testing!

4. **Run Unit & Integration Tests**:
   ```bash
   cd backend
   pytest
   ```
   *(All 83+ tests pass out of the box covering AST analysis, historical correlation, PayPal Orders v2, and demo checkout).*

5. **Start the API Server**:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
   - API Docs (Swagger UI): [http://localhost:8000/docs](http://localhost:8000/docs)
   - Alternative Docs (ReDoc): [http://localhost:8000/redoc](http://localhost:8000/redoc)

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

---

## Security Model & Zero-Trust Architecture

- **Supabase JWT Verification**: User identity is extracted and cryptographically validated from the JWT `sub` claim. Frontend user IDs are never trusted blindly.
- **Server-Side Price & Entitlement Enforcement**: Client requests cannot alter tier pricing or bypass entitlement requirements. Upgrades are only granted upon cryptographic receipt verification or verified webhook callbacks.
- **Subprocess & Execution Isolation**: Solidity smart contracts and user-supplied tests are treated as untrusted inputs and executed in sandboxed environments without external network egress.
- **No Fabricated Evidence**: Security findings reflect verified AST analysis, control flow evaluations, and documented incident signatures.

---

## Testing & Quality Assurance

ExploitReplay maintains high test coverage across both backend and frontend:

- **Backend Pytest Suite**:
  - `test_paypal_service.py`: Catalog validation, plan tiers, order creation/capture, and demo checkout flow.
  - `test_retrieval_engine.py`: Historical exploit correlation, preconditions, and false-positive suppression.
  - `test_ast_analyzer.py`: Checks-Effects-Interactions (CEI) validation and access-control modifiers.
  - `test_security.py` & `test_api.py`: JWT token validation, project workspaces, and error handling.
- **Frontend TypeScript & Turbopack Validation**:
  - Strictly typed React 19 components with zero TypeScript compiler errors.
  - Clean production builds (`npm run build`).

---

## Documentation Links

- [PAYPAL_SETUP.md](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/PAYPAL_SETUP.md): PayPal developer onboarding, sandbox credentials, and webhook registration.
- [docs/architecture.md](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/docs/architecture.md): Architectural topology and data flow diagrams.
- [docs/api-contract.md](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/docs/api-contract.md): Complete REST API contract definitions and schemas.

---

## License

MIT © ExploitReplay Team
