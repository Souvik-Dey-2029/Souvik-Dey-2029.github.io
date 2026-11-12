# ExploitReplay — Centralized Environment Configuration Guide

This document details the centralized environment variable architecture for ExploitReplay across local development and production deployments (Vercel / Cloud).

---

## 1. Architecture Overview

ExploitReplay uses a **single root-level `.env` file** as the canonical local configuration source for all monorepo components:

- **Frontend (`frontend/`)**: Next.js 15 App Router (`next.config.ts` reads the root `.env` via `dotenv` with `override: false`).
- **Backend (`backend/`)**: FastAPI application (`backend/app/core/config.py` loads `REPO_ROOT_DIR / ".env"` via Pydantic `SettingsConfigDict`).
- **Database & Auth**: Supabase PostgreSQL and Supabase Auth with JWKS / HMAC verification.
- **Payment & Integrations**: PayPal Orders v2 Sandbox/Live and Tavily search integration.

```
ExploitReplay/
├── .env                  # Canonical local secrets (GIT-IGNORED)
├── .env.example          # Comprehensive template with documentation
├── frontend/
│   └── next.config.ts    # Reads root .env, exposes only NEXT_PUBLIC_* to browser
└── backend/
    └── app/core/config.py # Reads root .env via Pydantic Settings
```

---

## 2. Environment Variable Inventory

| Variable Name | Consumer | Required | Scope / Sensitive | Purpose & Default |
| :--- | :--- | :--- | :--- | :--- |
| `ENVIRONMENT` | Backend | Optional | Safe | Runtime mode: `development`, `staging`, or `production`. Default: `development`. |
| `PORT` | Backend | Optional | Safe | FastAPI server listening port. Default: `8000`. |
| `DEV_AUTH_BYPASS` | Backend | Optional | High Risk in Prod | Allows mock developer authentication during local testing. **Enforced `False` in production.** |
| `FRONTEND_URL` | Backend | Optional | Safe | Frontend URL for CORS configuration. Default: `http://localhost:3000`. |
| `NEXT_PUBLIC_API_URL` | Frontend | **Required** | Public | Backend base URL for API requests. Local: `http://localhost:8000`. |
| `SUPABASE_URL` | Backend | Recommended | Safe | Supabase project endpoint (e.g. `https://<ref>.supabase.co`). |
| `NEXT_PUBLIC_SUPABASE_URL` | Frontend | Recommended | Public | Public Supabase project endpoint for client auth. |
| `SUPABASE_ANON_KEY` | Backend | Recommended | Public/Restricted | Supabase anon key for public row-level operations. |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY`| Frontend | Recommended | Public | Supabase anon key for browser authentication. |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend | Optional | **Secret** | Supabase service role key (bypasses RLS). **Never expose to browser.** |
| `SUPABASE_JWT_SECRET` | Backend | Optional | **Secret** | Supabase HMAC JWT signing secret for legacy HS256 tokens. **Never expose to browser.** |
| `DATABASE_URL` | Backend | Optional | **Secret** | PostgreSQL direct connection string (Supabase connection pooler or direct). |
| `STORAGE_BUCKET_CONTRACTS` | Backend | Optional | Safe | Supabase Storage bucket name for contracts. Default: `contracts`. |
| `PAYPAL_CLIENT_ID` | Backend | Optional | Public/Safe | PayPal REST App Client ID (Sandbox or Live). |
| `PAYPAL_CLIENT_SECRET` | Backend | Optional | **Secret** | PayPal REST App Client Secret. **Never expose to browser.** |
| `PAYPAL_ENVIRONMENT` | Backend | Optional | Safe | PayPal environment: `sandbox` or `live`. Default: `sandbox`. |
| `TAVILY_API_KEY` | Backend | Optional | **Secret** | Tavily search API key for external intelligence lookups. |
| `GEMINI_API_KEY` | Backend | Optional | **Secret** | Google Gemini API key for AI-assisted audit summaries. |
| `FOUNDRY_EXECUTION_SERVICE_URL`| Backend | Optional | Safe | URL of remote Foundry runner service. |

---

## 3. Security Guarantees

1. **Zero Secret Leakage to the Client**:
   - Next.js strictly filters environment variables at compile-time and runtime.
   - Only variables prefixed with `NEXT_PUBLIC_` (`NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`) are bundled into client-side JS.
   - `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `PAYPAL_CLIENT_SECRET`, and `TAVILY_API_KEY` are backend-only.

2. **Production Fail-Closed Enforcement**:
   - If `ENVIRONMENT=production` and `DEV_AUTH_BYPASS=True`, the backend refuses to start and raises a `ValueError` in `Settings.model_post_init`.
   - In production, missing or malformed JWTs will result in strict `401 Unauthorized` responses rather than silently bypassing auth.

3. **Startup Diagnostics (Redacted)**:
   - On server startup, `Settings.get_diagnostics()` logs feature statuses (e.g. `supabase_configured: True`, `jwt_secret_configured: True`) without printing secret values or keys.

---

## 4. Local Development Setup

1. Copy `.env.example` to root `.env`:
   ```bash
   cp .env.example .env
   ```
2. Populate the values with your local or Supabase credentials.
3. Start backend:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
4. Start frontend:
   ```bash
   cd frontend
   npm run dev
   ```

---

## 5. Production (Vercel) Deployment

In the Vercel Project Dashboard:
1. Navigate to **Settings** → **Environment Variables**.
2. Add the frontend variables:
   - `NEXT_PUBLIC_API_URL` (e.g. `https://your-domain.vercel.app` or custom backend URL)
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
3. Add backend serverless variables (if running FastAPI on Vercel or external PaaS):
   - `ENVIRONMENT=production`
   - `DEV_AUTH_BYPASS=false`
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_JWT_SECRET`
   - `DATABASE_URL`
   - `PAYPAL_CLIENT_ID`
   - `PAYPAL_CLIENT_SECRET`
   - `PAYPAL_ENVIRONMENT=live`
   - `TAVILY_API_KEY`

