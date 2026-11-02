# ExploitReplay — Vercel Production Deployment Guide

This guide details the complete procedure for deploying **ExploitReplay** (Next.js frontend + FastAPI backend) as a single project under one domain on **Vercel**.

---

## 1. Architecture Overview on Vercel

```
                        ┌────────────────────────────────────────────────┐
                        │            Vercel Unified Domain               │
                        │        https://exploitreplay.vercel.app        │
                        └───────────────────────┬────────────────────────┘
                                                │
                       ┌────────────────────────┴────────────────────────┐
                       │                                                 │
          /api/v1/* or /api/*                                         /*
                       ▼                                                 ▼
        ┌─────────────────────────────┐                   ┌─────────────────────────────┐
        │   Python Serverless Func    │                   │      Next.js App Router     │
        │       (api/index.py)        │                   │         (frontend/*)        │
        │    FastAPI + SQLAlchemy     │                   │     React 19 + Tailwind     │
        └──────────────┬──────────────┘                   └─────────────────────────────┘
                       │
       ┌───────────────┴───────────────┐
       ▼                               ▼
┌──────────────┐              ┌────────────────┐
│   Supabase   │              │ Supabase S3    │
│  PostgreSQL  │              │    Storage     │
│  (Database)  │              │  (Contracts)   │
└──────────────┘              └────────────────┘
```

* **Frontend:** Next.js 16 (App Router) serving the Neo-Brutalist user interface.
* **Backend:** FastAPI running as a Vercel Serverless Function via `api/index.py` using Python 3.12 runtime.
* **Routing:** `vercel.json` maps all `/api/*` and `/api/v1/*` requests directly to `api/index.py`. The frontend issues relative HTTP requests (`/api/v1/...`), ensuring zero CORS friction and no domain fragmentation.
* **Database & Persistence:** Supabase PostgreSQL with asynchronous connection pooling (`asyncpg`). Contract files are stored in Supabase Storage (`contracts` bucket).

---

## 2. Prerequisites & External Infrastructure

Before deploying to Vercel, ensure you have:

1. **A Supabase Account & Project:**
   - Create a project at [supabase.com](https://supabase.com).
   - Navigate to **Project Settings -> Database** to copy the PostgreSQL connection URI.
   - Navigate to **Project Settings -> API & Auth** to copy the Project URL, Anon Key, Service Role Key, and JWT Secret.
   - Navigate to **Storage** and create a bucket named `contracts` (Private).
   - In Supabase SQL Editor, run both schema migrations from the repository:
     * `database/schema/001_initial_schema.sql`
     * `database/schema/002_exploit_replay_and_payments.sql`

2. **A Vercel Account:**
   - Connect your GitHub repository to Vercel at [vercel.com/new](https://vercel.com/new).

---

## 3. Environment Variables Configuration

Set the following environment variables in your **Vercel Project Settings -> Environment Variables**:

| Variable Name | Environment | Example / Format | Purpose |
|---|---|---|---|
| `ENVIRONMENT` | Production | `production` | Enables strict production fail-closed security. |
| `DATABASE_URL` | Production | `postgresql+asyncpg://postgres.[REF]:[PASS]@aws-0-[REGION].pooler.supabase.com:6543/postgres?ssl=require` | Supabase connection string (use Transaction pooler port 6543 for serverless). |
| `SUPABASE_URL` | Production | `https://[REF].supabase.co` | Supabase API URL. |
| `SUPABASE_ANON_KEY` | Production | `eyJhbGciOi...` | Supabase public client anonymous key. |
| `SUPABASE_SERVICE_ROLE_KEY` | Production | `eyJhbGciOi...` | Supabase backend admin key (for storage uploads & admin operations). |
| `SUPABASE_JWT_SECRET` | Production | `your-supabase-jwt-secret` | Verifies user bearer tokens strictly (fails closed if missing). |
| `STORAGE_BUCKET_CONTRACTS` | Production | `contracts` | Bucket for Solidity contract uploads. |
| `STORAGE_BUCKET_REPORTS` | Production | `reports` | Bucket for generated audit reports. |
| `DEV_AUTH_BYPASS` | Production | `False` | Must remain `False` in production. |
| `CORS_ORIGINS` | Production | `https://yourdomain.com,https://your-project.vercel.app` | Allowed CORS origins. |
| `NEXT_PUBLIC_SUPABASE_URL` | Production | `https://[REF].supabase.co` | Used by frontend Supabase client auth. |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Production | `eyJhbGciOi...` | Frontend Supabase anonymous key. |
| `NEXT_PUBLIC_API_URL` | Production | *(Leave empty)* | When empty, frontend makes relative requests (`/api/v1/...`) to the same domain. |
| `FOUNDRY_EXECUTION_SERVICE_URL` | Optional | `https://runner.yourdomain.com` | External runner URL for dynamic EVM replays. |
| `FOUNDRY_EXECUTION_SERVICE_API_KEY` | Optional | `secret-token` | Auth key for external Foundry runner service. |
| `PAYPAL_CLIENT_ID` | Optional | `A...` | PayPal REST API client ID. |
| `PAYPAL_CLIENT_SECRET` | Optional | `E...` | PayPal REST API secret. |
| `PAYPAL_ENVIRONMENT` | Optional | `sandbox` or `live` | PayPal gateway mode. |

---

## 4. Vercel Deployment Steps

### Option A: Via Vercel Web Dashboard (Recommended)

1. Push your latest code to your GitHub repository.
2. In Vercel, click **Add New -> Project**, then import your `ExploitReplay` repository.
3. Keep the **Root Directory** as `./` (the repository root).
4. Vercel automatically detects `vercel.json` and configures the builds.
5. In the **Environment Variables** section, paste all variables from the table above.
6. Click **Deploy**.

### Option B: Via Vercel CLI

```bash
# 1. Install Vercel CLI
npm install -g vercel

# 2. Login to Vercel
vercel login

# 3. Deploy to preview
vercel

# 4. Deploy to production
vercel --prod
```

---

## 5. Execution Environment & Foundry Replay Capabilities

### What Runs Natively on Vercel
- **Solidity AST Parsing & Control Flow:** 100% functional inside Python 3.12 serverless function via `solidity_ast.py`.
- **Checks-Effects-Interactions (CEI) & Low-Level Call Detection:** 100% functional.
- **Historical Exploit Intelligence & Hybrid BM25 Retrieval:** 100% functional.
- **Authentication & Authorization:** 100% functional with strict Supabase JWT verification.
- **Contract Upload & Storage:** 100% functional with Supabase Storage buckets.
- **Reports & Dashboard:** 100% functional.
- **PayPal Order Creation & Entitlements:** 100% functional.

### Foundry Replay Execution (EVM Simulation)
* **Vercel Constraint:** Vercel Serverless Functions have read-only filesystems (except `/tmp`), execution timeouts (max 30-60s), and do not include the Rust/C++ toolchain to bundle native Foundry (`forge` / `anvil`) binaries.
* **Handled Behavior:**
  1. If `FOUNDRY_EXECUTION_SERVICE_URL` is configured, the backend delegates EVM test execution to your dedicated runner.
  2. If running without an external runner, the backend performs deterministic structural AST verification and returns a transparent diagnostic notice:
     ```
     Target Contract: VaultRouter.sol
     Vulnerability Class: Reentrancy (CEI Pattern Violation)
     Execution Mode: Structural AST Taint Verification (Foundry CLI absent in serverless host)
     ```
  3. The platform **never simulates fake forge execution** or claims successful exploit reproduction without verified proof.

---

## 6. Post-Deployment Verification Checklist

Once deployed, verify the critical pathways:

1. **Service Health Check:**
   Visit `https://[YOUR-VERCEL-DOMAIN]/api/v1/health`
   Expected response:
   ```json
   {
     "status": "healthy",
     "version": "1.0.0",
     "environment": "production",
     "database": "connected"
   }
   ```

2. **Frontend UI Loading:**
   Visit `https://[YOUR-VERCEL-DOMAIN]`
   - Verify warm ivory Neo-Brutalist theme renders with interactive security data field.
   - Confirm 3D hero terminal and custom cursor function smoothly.

3. **User Authentication:**
   - Sign up or log in via `/register` or `/login`.
   - Verify JWT token is generated and attached to API calls.

4. **Contract Upload & AST Security Scan:**
   - Go to `/analyses/new`.
   - Upload `VaultRouter.sol` or paste vulnerable reentrancy source code.
   - Confirm analysis completes and discovers reentrancy CEI pattern findings.

5. **Historical Exploit Corpus Retrieval:**
   - Go to `/knowledge-base`.
   - Confirm vetted incidents (The DAO, Cream Finance, Parity Multisig) are retrieved from database.

