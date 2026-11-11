# Production HTTP 500 root cause

The deployed configuration described for this audit cannot boot safely on Vercel:

- Vercel sets `VERCEL`; the backend therefore treats the runtime as production even when `ENVIRONMENT=development`.
- `DEV_AUTH_BYPASS=True` then makes `Settings` raise during module import. The serverless function returns HTTP 500 before either ingestion route runs.
- `DATABASE_URL=sqlite+aiosqlite:///./exploitreplay.db` is not a durable multi-instance/serverless production database. A Vercel function cannot rely on that relative SQLite file for writes.
- The frontend rewrite previously defaulted to `http://127.0.0.1:8000` when `NEXT_PUBLIC_API_URL` was empty. On Vercel that is not the backend service, so `/api/v1` requests could not reach FastAPI.

There is also a deterministic database defect in the Visual Explorer pipeline: the endpoint writes `analysis_type='visual_security_explorer'`, while the original Supabase `analyses` check constraint accepts only `quick`, `deep`, and `historical_exploit_replay`. PostgreSQL rejects the insert and returns HTTP 500. Migration `20261112000001_visual_analysis_type.sql` fixes it.

## Implemented corrections

- Production no longer receives a localhost Next.js rewrite; the root Vercel rewrite owns same-origin `/api/v1` routing.
- Storage failures are logged and return 503. Production no longer claims a successful upload by silently falling back to ephemeral local disk.
- The Visual Explorer persists a schema-valid terminal status while retaining pipeline diagnostics in its response/artifact.

No Vercel or Supabase log access was available in this workspace, so deployment state, applied migrations, bucket existence, and production credentials remain manual verification items.
