# ExploitReplay — AI Agent Onboarding Context

This file provides high-density, structured context for AI developer agents, subagents, and automated assistants operating within this repository.

---

## 1. Quick Repository Identification

- **Project Name**: ExploitReplay
- **Domain**: Smart contract security analysis, exploit similarity retrieval, and EVM replay reproduction.
- **Repository Architecture**: Monorepo containing Next.js 16 frontend (`frontend/`), FastAPI backend (`backend/`), and Supabase integration (`supabase/`).
- **Live Supabase Project**: Reference `gfobelowwjmmpcqjlnib` (Region `ap-south-1`, PostgreSQL 17).
- **Primary Languages**: TypeScript (Frontend), Python 3.10-3.13 (Backend), Solidity (Target contract domain), SQL (Migrations).

---

## 2. Core Architectural Invariants

1. **Deterministic Core**: Vulnerability detection relies first on deterministic AST inspection (`solidity_ast.py`), not raw LLM hallucination. AI is an enrichment layer (`ai_investigation.py`).
2. **Fail-Closed Security & Asymmetric Verification**: Production requires cryptographic Supabase JWT verification. The backend dynamically fetches and caches public keys from Supabase JWKS (`/auth/v1/.well-known/jwks.json` - ES256).
3. **Database & Row Level Security (RLS)**:
   - All user-owned tables (`projects`, `contracts`, `analyses`, `findings`, `test_executions`, `patch_verifications`, `reports`, `profiles`) have strict RLS enabled with `auth.uid() = user_id`.
   - `exploit_incidents` is publicly readable by all authenticated/anonymous clients.
   - User profiles are auto-provisioned via a database trigger (`on_auth_user_created`) on `auth.users`.
4. **Storage Architecture**: Private buckets `contracts` and `reports` in Supabase Storage with path-based ownership RLS (`{user_id}/{project_id}/...`).
5. **Foundry Portability**: Replays handle missing `forge` binaries gracefully:
   - If local `forge` CLI is present -> sandboxed fork test execution (`REPRODUCED`).
   - If `FOUNDRY_EXECUTION_SERVICE_URL` is configured -> proxies to remote worker.
   - Otherwise -> returns `INCONCLUSIVE` with explicit tool diagnostic notices, never faking execution success.
6. **Single-Domain Deployment**: Vercel coordinates Next.js (root & pages) and FastAPI (`/api/*`) on the exact same domain.

---

## 3. Directory Map & Source of Truth

| Path | Purpose | Key Files |
|---|---|---|
| `frontend/src/app/` | Next.js App Router | `page.tsx` (Landing), `login/`, `dashboard/`, `workspace/`, `projects/`, `findings/`, `knowledge-base/` |
| `frontend/src/lib/` | Browser Utilities | `supabase.ts` (Client & 14-day inactivity timer), `api.ts` (API client) |
| `backend/app/main.py` | FastAPI App Factory | App setup, CORS, router mounts |
| `backend/app/security/auth.py` | Security Middleware | Supabase JWKS/JWT verification & dev bypass |
| `backend/app/api/v1/` | REST Routers | `analyses.py`, `replays.py`, `projects.py`, `contracts.py`, `findings.py`, `incidents.py` |
| `backend/app/services/` | Intelligence Services | `solidity_ast.py`, `retrieval_engine.py`, `foundry_runner.py`, `exploit_corpus.py` |
| `backend/app/models/entities.py` | SQLAlchemy ORM | `Profile`, `Project`, `Contract`, `Analysis`, `Finding`, `ExploitIncident`, `TestExecution`, `PatchVerification` |
| `supabase/migrations/` | Versioned Migrations | `20261104000001_core_schema.sql`, `20261104000002_seed_incidents.sql`, `20261104000003_storage_buckets.sql` |
| `docs/` | System Documentation | Full suite covering setup, API, security, and engine |

---

## 4. Common Execution Commands

```powershell
# Run backend unit & integration tests (14/14 passing)
& "backend\venv\Scripts\pytest.exe" backend\tests -v

# Run frontend production build verification
cd frontend; npm run build

# Push Supabase migrations to remote linked project
npx supabase db push --remote --yes

# Inspect remote database statistics
npx supabase inspect db table-stats --remote
```
