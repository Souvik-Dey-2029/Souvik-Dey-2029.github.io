# Deployment checklist

1. Set the backend and frontend environment variables documented in [MISSING_CONFIG.md](./MISSING_CONFIG.md). Remove the old `development` / `DEV_AUTH_BYPASS=True` production settings.
2. Configure a real Supabase PostgreSQL `DATABASE_URL`; do not deploy production on the relative SQLite URL.
3. Apply all files in `supabase/migrations/`, including `20261112000001_visual_analysis_type.sql`. Confirm `public.analyses` accepts `visual_security_explorer`.
4. Confirm the private `contracts` bucket exists, retains its migration policies, and accepts `text/plain` uploads up to 10 MB. Do not make it public.
5. Deploy both services. Confirm `/api/v1/health` through the deployed frontend origin and inspect backend function logs for startup/database errors.
6. Sign in with a current ES256 Supabase session and upload a Solidity file in Contract Workspace. Confirm object creation, contract retrieval, Slither result, and findings.
7. Upload a Solidity ZIP in Visual Explorer. Confirm contract persistence, analysis completion, graph retrieval, and findings.
8. If any secret was exposed outside its host secret store, rotate it in Supabase and update backend-only hosting secrets.
