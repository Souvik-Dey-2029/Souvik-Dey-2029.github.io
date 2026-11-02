# ExploitReplay — Single Combined Vercel Deployment Guide

This guide describes how to deploy **ExploitReplay** (Next.js frontend + Python FastAPI backend) as **one combined Vercel project on a single domain**.

---

## 1. Architecture: One Combined Vercel Deployment

```
                          ┌────────────────────────────────────────────────────────┐
                          │                 Single Vercel Project                  │
                          │          https://your-exploitreplay.vercel.app         │
                          └───────────────────────────┬────────────────────────────┘
                                                      │
                       ┌──────────────────────────────┴──────────────────────────────┐
                       │                                                             │
         /api/v1/* and /api/*                                                     /*
                       │                                                             │
                       ▼                                                             ▼
        ┌─────────────────────────────┐                               ┌─────────────────────────────┐
        │       Backend Service       │                               │      Frontend Service       │
        │       (root: backend/)      │                               │      (root: frontend/)      │
        │        FastAPI + ASGI       │                               │     Next.js App Router      │
        │      entrypoint: main:app   │                               │     React 19 + Tailwind     │
        └──────────────┬──────────────┘                               └─────────────────────────────┘
                       │
       ┌───────────────┴───────────────┐
       ▼                               ▼
┌──────────────┐              ┌────────────────┐
│   Supabase   │              │ Supabase S3    │
│  PostgreSQL  │              │    Storage     │
│  (Database)  │              │  (Contracts)   │
└──────────────┘              └────────────────┘
```

* **Single Domain:** Both the frontend user interface and the FastAPI backend are served from the exact same domain (e.g., `https://exploitreplay.vercel.app`).
* **Zero CORS Friction:** The Next.js frontend calls the API relatively (`/api/v1/...`).
* **Persistent External Storage:** Contract uploads are stored in Supabase Storage (`contracts` bucket) rather than local serverless filesystems.
* **Database Connection Pooling:** PostgreSQL connectivity uses `asyncpg` configured with small connection pools and recycling to work with Supabase's transaction pooler.

---

## 2. Configuration Strategy: Preferred & Fallback

### Preferred: Vercel Services (`vercel.json`)
The repository root [`vercel.json`](file:///d:/Development/Projects/TEAM%20PROJECTS/ExploitReplay/vercel.json) uses the official Vercel Services specification (available in Beta across Hobby, Pro, and Enterprise tiers):
```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "services": {
    "frontend": {
      "root": "frontend/",
      "framework": "nextjs"
    },
    "backend": {
      "root": "backend/",
      "framework": "fastapi",
      "entrypoint": "main:app"
    }
  },
  "rewrites": [
    {
      "source": "/api/v1/:path*",
      "destination": { "service": "backend" }
    },
    {
      "source": "/api/:path*",
      "destination": { "service": "backend" }
    },
    {
      "source": "/(.*)",
      "destination": { "service": "frontend" }
    }
  ]
}
```

### Fallback: Python API Functions (`vercel.serverless-fallback.json`)
If your Vercel account cannot use Services, the repository also includes a tested fallback:
* Entrypoint: `api/index.py` (which wraps `backend/app/main.py`).
* Dependencies: root `requirements.txt`.
* To activate: rename `vercel.serverless-fallback.json` to `vercel.json`.

---

## 3. Environment Variables Configuration

Set these variables in your **Vercel Project Settings > Environment Variables** (applied to Production & Preview):

| Variable Name | Required | Example / Recommended Value | Description |
|---|---|---|---|
| `ENVIRONMENT` | Yes | `production` | Enables strict production fail-closed security. |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres.[REF]:[PASS]@aws-0-[REGION].pooler.supabase.com:6543/postgres?ssl=require` | Supabase Transaction Pooler connection string (Port 6543). |
| `SUPABASE_URL` | Yes | `https://[REF].supabase.co` | Supabase project API URL. |
| `SUPABASE_ANON_KEY` | Yes | `eyJhbGciOi...` | Supabase public anonymous client key. |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | `eyJhbGciOi...` | Supabase service-role key for backend storage uploads. |
| `SUPABASE_JWT_SECRET` | Yes | `your-jwt-secret` | Strictly validates user session JWTs. Fails closed if missing. |
| `STORAGE_BUCKET_CONTRACTS` | Yes | `contracts` | Supabase Storage bucket for Solidity source files. |
| `STORAGE_BUCKET_REPORTS` | Yes | `reports` | Supabase Storage bucket for audit reports. |
| `DEV_AUTH_BYPASS` | Yes | `False` | Must remain `False` in production. |
| `NEXT_PUBLIC_SUPABASE_URL` | Yes | `https://[REF].supabase.co` | Supabase URL for client-side authentication. |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | `eyJhbGciOi...` | Anonymous key for client-side authentication. |
| `NEXT_PUBLIC_API_URL` | Yes | *(Leave Empty)* | Leave empty so all frontend requests use relative paths (`/api/v1/...`). |
| `FOUNDRY_EXECUTION_SERVICE_URL` | Optional | `https://runner.yourdomain.com` | External runner URL for dynamic EVM replays. |
| `FOUNDRY_EXECUTION_SERVICE_API_KEY` | Optional | `your-secret-token` | Auth key for external Foundry runner service. |
| `PAYPAL_CLIENT_ID` | Optional | `A...` | PayPal REST API client ID. |
| `PAYPAL_CLIENT_SECRET` | Optional | `E...` | PayPal REST API secret. |
| `PAYPAL_ENVIRONMENT` | Optional | `sandbox` | PayPal mode (`sandbox` or `live`). |

---

## 4. Vercel Dashboard Settings (Step-by-Step)

1. Open [vercel.com/new](https://vercel.com/new) and import your Git repository (`ExploitReplay`).
2. **Project Name:** `exploitreplay` (or your chosen project name).
3. **Framework Preset:** Select **Next.js** or leave as **Other** (Vercel Services automatically detects `frontend/` as Next.js and `backend/` as FastAPI from `vercel.json`).
4. **Root Directory:** Keep as `./` (the root of the repository). **Do NOT** change it to `frontend` or `backend`.
5. **Build & Output Settings:** Leave all switches default (managed automatically by `vercel.json`).
6. **Environment Variables:** Paste all required variables listed above.
7. Click **Deploy**.

---

## 5. Critical Foundry Limitation & Architectural Handling

### The Constraint
Vercel serverless environments have read-only filesystems (except `/tmp`), short execution timeouts (max 30s–60s), and lack the toolchain to compile or bundle native Foundry (`forge` / `anvil`) binaries.

### The Solution Implemented in Code
1. **Delegation to External Worker:** If `FOUNDRY_EXECUTION_SERVICE_URL` is set, `backend/app/services/foundry_runner.py` sends the contract and synthesized harness to your external runner (e.g. on Railway, AWS ECS, or Render) and returns the verified result.
2. **Deterministic Diagnostic Mode:** If no external runner is configured, the backend performs static AST verification and returns a clear, transparent status notice:
   ```
   Target Contract: VaultRouter.sol
   Vulnerability Class: Reentrancy (CEI Pattern Violation)
   Execution Mode: Structural AST Taint Verification (Foundry CLI absent in serverless host)
   ```
   **The platform never simulates fake forge execution or fabricates exploit success.**

---

## 6. Verification Checklist

1. **Health Check:**
   `GET https://[YOUR-DOMAIN]/api/v1/health`
   Returns HTTP 200 with `status: "healthy"`.

2. **Public Landing Page:**
   `GET https://[YOUR-DOMAIN]/`
   Renders the Neo-Brutalist landing page with the interactive security-data background.

3. **User Authentication:**
   Sign in or register at `/login` or `/register`.
   Validates JWT token and creates a session that persists across refreshes with a 14-day inactivity timeout.

4. **AST Contract Analysis:**
   Upload `VaultRouter.sol` or enter Solidity code at `/analyses/new`.
   Verifies that AST analysis parses the contract and populates security findings.

5. **Historical Exploit Retrieval:**
   Browse `/knowledge-base` to query the seeded incident corpus.
