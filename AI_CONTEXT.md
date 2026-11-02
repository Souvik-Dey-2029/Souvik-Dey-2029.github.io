# ExploitReplay — AI Agent Onboarding Context

This file provides high-density, structured context for AI developer agents, subagents, and automated assistants operating within this repository.

---

## 1. Quick Repository Identification

- **Project Name**: ExploitReplay
- **Domain**: Smart contract security analysis, exploit similarity retrieval, and EVM replay reproduction.
- **Repository Architecture**: Monorepo containing Next.js 16 frontend (`frontend/`), FastAPI backend (`backend/`), and Vercel serverless adapter (`api/index.py`).
- **Primary Language**: TypeScript (Frontend), Python 3.10-3.13 (Backend), Solidity (Target contract domain).

---

## 2. Core Architectural Invariants

1. **Deterministic Core**: Vulnerability detection relies first on deterministic AST inspection (`solidity_ast.py`), not raw LLM hallucination. AI is an enrichment layer (`ai_investigation.py`).
2. **Fail-Closed Security**: Production requires cryptographic Supabase JWT verification. If `ENVIRONMENT=production` and `DEV_AUTH_BYPASS=True`, the backend crashes on purpose.
3. **Foundry Portability**: Replays handle missing `forge` binaries gracefully:
   - If local `forge` CLI is present -> sandboxed fork test execution.
   - If `FOUNDRY_EXECUTION_SERVICE_URL` is configured -> proxies to remote worker.
   - Otherwise -> deterministic structural simulation with transparent diagnostic labels.
4. **Single-Domain Deployment**: Vercel coordinates Next.js (root & pages) and FastAPI (`/api/*`) on the exact same domain.

---

## 3. Directory Map & Source of Truth

| Path | Purpose | Key Files |
|---|---|---|
| `frontend/src/app/` | Next.js App Router | `page.tsx` (Landing), `login/page.tsx`, `dashboard/page.tsx`, `workspace/page.tsx` |
| `frontend/src/components/` | Visual & Neo-Brutalist UI | `SecurityDataField.tsx`, `HeroTerminal3D.tsx`, `Navigation.tsx` |
| `frontend/src/lib/` | Browser Utilities | `supabase.ts` (Client & 14-day inactivity timer), `api.ts` |
| `backend/app/main.py` | FastAPI App Factory | App setup, CORS, router mounts |
| `backend/app/auth.py` | Security Middleware | Supabase JWT verification & dev bypass |
| `backend/app/api/v1/` | REST Routers | `analyses.py`, `replays.py`, `projects.py`, `health.py` |
| `backend/app/services/` | Intelligence Services | `solidity_ast.py`, `retrieval_engine.py`, `foundry_runner.py` |
| `backend/app/models/entities.py` | SQLAlchemy ORM | `Project`, `Contract`, `Analysis`, `Finding`, `Replay` |
| `backend/data/historical_exploits.json` | Exploit Corpus | Real-world incidents (DAO, Euler, Nomad, Cream, etc.) |
| `database/migrations/` | Schema Evolution | `001_initial_schema.sql`, `002_user_profiles.sql` |
| `docs/` | System Documentation | Full suite covering setup, API, security, and engine |

---

## 4. Common Execution Commands

```powershell
# Run backend unit & integration tests
& "backend\venv\Scripts\pytest.exe" backend\tests -v

# Run frontend build verification
cd frontend; npm run build

# Start backend server locally
cd backend; .\venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
