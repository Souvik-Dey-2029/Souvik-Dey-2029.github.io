# ExploitReplay Development Setup Guide

This guide details how to set up, run, and develop the ExploitReplay monorepo locally.

---

## Prerequisites

- **Node.js**: v18.x or higher (v20+ recommended)
- **Python**: 3.10+ (tested on Python 3.14)
- **Git**
- Optional: Supabase account (free tier) for production auth and storage. Local SQLite fallback is included for zero-friction local development.

---

## 1. Repository Setup

Clone and navigate into the project root:

```bash
cd D:\Projects\ExploitReplay
cp .env.example .env
```

---

## 2. Backend Setup (FastAPI)

1. **Create and activate Python virtual environment**:
   ```bash
   python -m venv backend/venv
   
   # Windows PowerShell
   backend\venv\Scripts\Activate.ps1
   # Linux / macOS
   source backend/venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Database Configuration**:
   - For Supabase: run `database/schema/001_initial_schema.sql` in your Supabase SQL Editor, and paste your connection string into `DATABASE_URL` in `.env`.
   - For Local Dev: If `DATABASE_URL` is omitted or points to SQLite (`sqlite+aiosqlite:///./exploitreplay.db`), the backend auto-creates SQLite tables for testing.

4. **Start the FastAPI Server**:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
   Interactive Swagger docs are accessible at: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 3. Frontend Setup (Next.js)

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment Variables**:
   In `frontend/.env.local` (or root `.env`):
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
   NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
   ```
   *Note: If Supabase keys are not set, ExploitReplay enters Development Mode, enabling full navigation and workspace exploration without an account.*

3. **Start Next.js Development Server**:
   ```bash
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 4. Supabase Setup (Optional for Cloud Integration)

1. Create a project at [supabase.com](https://supabase.com).
2. Go to **SQL Editor** -> paste and execute `database/schema/001_initial_schema.sql`.
3. Go to **Storage** -> create two private buckets:
   - `contracts`
   - `reports`
4. Copy `Project URL`, `anon key`, `service_role key`, and `JWT secret` into `.env`.

