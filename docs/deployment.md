# ExploitReplay — Vercel Deployment Guide

ExploitReplay is designed to deploy frontend and backend as a unified application under **one Vercel project, one deployment, and one domain**.

---

## 1. Unified Deployment Strategy

Two deployment strategies are supported:

### 1.1 Strategy A: Vercel Services (`vercel.json`) — Recommended
When your Vercel organization supports Vercel Services (multi-service monorepos), the repository-level `vercel.json` coordinates two parallel services:
1. **Frontend Service**: Compiles and serves the Next.js 16 application from `frontend/`.
2. **Backend Service**: Deploys the FastAPI backend from `backend/` using Python runtime.
3. **Domain Routing**: All `/api/*` traffic automatically routes to the FastAPI service; all other paths route to Next.js.

### 1.2 Strategy B: Serverless Python Function Fallback (`vercel.serverless-fallback.json`)
If deploying under standard Vercel accounts without multi-service support:
- `api/index.py` acts as the serverless adapter exporting the FastAPI `app`.
- Vercel rewrites in `vercel.json` map `/api/(.*)` to `/api/index.py`.
- Next.js is built from the root or frontend directory.

---

## 2. Configuration Files

### `vercel.json` (Vercel Services Configuration)
```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "cleanUrls": true,
  "trailingSlash": false,
  "rewrites": [
    {
      "source": "/api/v1/:path*",
      "destination": "/api/v1/:path*"
    },
    {
      "source": "/api/:path*",
      "destination": "/api/:path*"
    }
  ]
}
```

### `api/index.py` (Serverless Function Adapter)
```python
import sys
from pathlib import Path

# Add backend directory to sys.path for resolution of app modules
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app
```

---

## 3. Environment Variables for Production

In your Vercel Project Settings > **Environment Variables**, configure:

| Variable Name | Required | Description | Example |
|---|---|---|---|
| `ENVIRONMENT` | Yes | Set runtime mode | `production` |
| `DEV_AUTH_BYPASS` | Yes | Must be `False` in prod | `False` |
| `SUPABASE_URL` | Yes | Supabase project URL | `https://xxxx.supabase.co` |
| `SUPABASE_KEY` | Yes | Supabase anon key | `eyJhbGci...` |
| `SUPABASE_JWT_SECRET` | Yes | Supabase JWT Secret | `super-secret-jwt-key` |
| `DATABASE_URL` | Yes | PostgreSQL connection string (Supabase pooler) | `postgresql+asyncpg://...` |
| `NEXT_PUBLIC_API_URL` | Yes | Frontend API base URL | Leave blank or set to `/` (same domain) |
| `NEXT_PUBLIC_SUPABASE_URL`| Yes | Frontend Supabase URL | `https://xxxx.supabase.co` |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | Frontend Supabase Anon Key | `eyJhbGci...` |
| `FOUNDRY_EXECUTION_SERVICE_URL` | Optional | External Foundry runner worker URL | `https://runner.internal...` |
| `GEMINI_API_KEY` | Optional | Google Gemini API key for AI synthesis | `AIzaSy...` |

> [!IMPORTANT]
> Because Supabase uses PgBouncer in transaction mode on port 6543, ensure your connection string includes `?ssl=require` and uses the pooler endpoint to avoid connection starvation in serverless environments.

---

## 4. Verification After Deployment

Once deployment completes:
1. **Health Check**: Visit `https://your-domain.vercel.app/api/v1/health`. Ensure `status: "healthy"` and `database: "connected"`.
2. **Landing Page**: Visit `https://your-domain.vercel.app/`. Ensure the Neo-Brutalist landing page and interactive canvas render.
3. **Authentication**: Test login via `/login` and verify that the session persists and redirects back to `/`.
4. **Analysis Pipeline**: Submit a Solidity contract in `/workspace` and verify that findings and similar exploits populate.

