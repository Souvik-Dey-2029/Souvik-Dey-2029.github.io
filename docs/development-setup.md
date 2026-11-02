# ExploitReplay — Developer Setup Guide

This guide provides instructions for configuring, developing, testing, and debugging the ExploitReplay platform locally.

---

## 1. Prerequisites & System Requirements

Before starting, ensure your system has the following tools installed:

- **Node.js**: `v18.18.0` or higher (Node `v20+` recommended)
- **Python**: `3.10`, `3.11`, `3.12`, or `3.13`
- **Package Managers**: `npm` (bundled with Node) and `pip`
- **Git**: For version control
- **Foundry (Optional for local EVM execution)**:
  - Install via `foundryup`:
    ```bash
    curl -L https://foundry.paradigm.xyz | bash
    foundryup
    ```
  - Verify with: `forge --version`

---

## 2. Repository Setup

Clone the repository and enter the project directory:

```bash
git clone https://github.com/your-org/ExploitReplay.git
cd ExploitReplay
```

---

## 3. Backend Setup

The backend is built with FastAPI and SQLAlchemy 2.0.

### 3.1 Create and Activate a Virtual Environment

On Windows (PowerShell):
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

On Linux / macOS (bash/zsh):
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

### 3.2 Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 Configure Backend Environment Variables

Create `.env` in the `backend/` directory (or use root `.env`):

```bash
cp .env.example .env  # or create manually
```

Required backend variables:

```ini
# Application Environment
ENVIRONMENT=development
LOG_LEVEL=INFO
PORT=8000
HOST=0.0.0.0

# Security & Authentication
# In development, DEV_AUTH_BYPASS=True allows testing without a live Supabase project.
DEV_AUTH_BYPASS=True
JWT_SECRET=dev-secret-key-must-be-at-least-32-chars-long
SUPABASE_JWT_SECRET=your-supabase-jwt-secret-from-dashboard
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-supabase-anon-key

# Database Connection
# Local SQLite fallback (default for rapid local iteration)
DATABASE_URL=sqlite+aiosqlite:///./test.db

# Or PostgreSQL (Supabase connection pooler):
# DATABASE_URL=postgresql+asyncpg://postgres.xxxx:password@aws-0-region.pooler.supabase.com:6543/postgres?ssl=require

# External Execution & AI (Optional)
FOUNDRY_EXECUTION_SERVICE_URL=
GEMINI_API_KEY=
OPENAI_API_KEY=
```

### 3.4 Initialize Database

If using SQLite locally, tables are automatically created on startup via SQLAlchemy metadata reflection.

If using Supabase or PostgreSQL:
Apply the migration files in `database/migrations/`:
1. `001_initial_schema.sql` (Creates core projects, contracts, analyses, findings, and replays tables)
2. `002_user_profiles.sql` (Creates profiles table with auto-provisioning triggers)

### 3.5 Run the Backend Development Server

From the `backend/` directory (with virtual environment active):

```powershell
uvicorn app.main:app --reload --port 8000
```

Verify backend health:
```powershell
curl http://localhost:8000/api/v1/health
# Returns: {"status":"healthy","database":"connected","version":"0.1.0"}
```

API interactive documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 4. Frontend Setup

The frontend is built using Next.js 16 (App Router), React 19, Tailwind CSS, and Framer Motion.

### 4.1 Install Node Dependencies

Open a new terminal window:

```powershell
cd frontend
npm install
```

### 4.2 Configure Frontend Environment Variables

Create `frontend/.env.local`:

```ini
# API Gateway Routing
# In local development, direct requests to the FastAPI development server
NEXT_PUBLIC_API_URL=http://localhost:8000

# Supabase Auth Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
```

### 4.3 Run the Frontend Development Server

```powershell
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 5. Running the Automated Test Suite

### 5.1 Backend Tests (Pytest)

The backend includes test coverage for AST analysis, historical exploit retrieval, Foundry execution simulation, and API routers.

From the repository root or `backend/`:

```powershell
# Using the active virtualenv:
pytest backend/tests -v

# Or directly referencing the virtualenv binary:
& "backend\venv\Scripts\pytest.exe" backend\tests -v
```

Expected output:
```
backend/tests/test_api_endpoints.py::test_health_endpoint PASSED
backend/tests/test_api_endpoints.py::test_create_and_get_project PASSED
backend/tests/test_api_endpoints.py::test_create_analysis PASSED
backend/tests/test_api_endpoints.py::test_list_incidents PASSED
backend/tests/test_exploit_engine.py::test_ast_reentrancy_detection PASSED
backend/tests/test_exploit_engine.py::test_exploit_retrieval_similarity PASSED
backend/tests/test_exploit_engine.py::test_foundry_runner_simulation PASSED
============================== 7 passed in 1.48s ==============================
```

### 5.2 Frontend Build & Lint Verification

```powershell
cd frontend
npm run lint
npm run build
```

---

## 6. Troubleshooting Common Issues

### Issue 1: `DEV_AUTH_BYPASS` in Production
- **Symptom**: `RuntimeError: DEV_AUTH_BYPASS cannot be enabled in production environment` on startup.
- **Fix**: Check your `ENVIRONMENT` variable. In production, `DEV_AUTH_BYPASS` must be `False` or unset, and `SUPABASE_JWT_SECRET` must be set.

### Issue 2: Foundry CLI (`forge`) Not Found
- **Symptom**: Local replays execute via structural AST simulation instead of live EVM execution.
- **Explanation**: This is an intentional graceful degradation. If `forge` is not installed or detected in `PATH`, the runner evaluates concrete reentrancy/access-control semantics structurally and returns transparent diagnostic traces.
- **Fix**: To run live bytecode fork replays locally, install Foundry using `foundryup` and verify `forge --version` in your terminal.

### Issue 3: Next.js 16 Cross-Origin Fetch Issues
- **Symptom**: Network error when calling `/api/v1/*` from the browser.
- **Fix**: Ensure `NEXT_PUBLIC_API_URL` is set to `http://localhost:8000` in `frontend/.env.local` and that the backend CORS configuration in `backend/app/main.py` permits requests from `http://localhost:3000`.

### Issue 4: SQLite Database Locked During Concurrent Pytest Runs
- **Symptom**: `sqlite3.OperationalError: database is locked`
- **Fix**: Run pytest without excessive concurrency flags, or configure an in-memory SQLite URL (`sqlite+aiosqlite:///:memory:`) for test runs.
