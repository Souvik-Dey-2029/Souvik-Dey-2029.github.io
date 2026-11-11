# Missing production configuration

No local `.env` files or authorized deployment logs were present. Configure values in the scope that consumes them; never copy secret values into this repository.

## Backend hosting / Vercel backend service

| Variable | Required value / purpose |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DEV_AUTH_BYPASS` | `False` |
| `DATABASE_URL` | Actual Supabase PostgreSQL async connection URL, e.g. `postgresql+asyncpg://…`; include the real password only in host secrets. |
| `SUPABASE_URL` | Project URL |
| `SUPABASE_ANON_KEY` | Current publishable/anon key (only if backend features need it) |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only secret for Storage; never prefix it `NEXT_PUBLIC_` |
| `CORS_ORIGINS` | Comma-separated deployed frontend origins if cross-origin; same-origin routing does not need localhost |
| `STORAGE_BUCKET_CONTRACTS` | `contracts` |
| `STORAGE_BUCKET_REPORTS` | `reports` |

For current ECC P-256 tokens, leave `SUPABASE_JWT_SECRET` empty: the backend verifies ES256 tokens from `${SUPABASE_URL}/auth/v1/.well-known/jwks.json`. The supplied ECC and legacy HS256 values are KIDs, not secrets. Only configure the real legacy shared signing secret if HS256 tokens are intentionally still issued.

## Frontend Vercel service

| Variable | Required value |
| --- | --- |
| `NEXT_PUBLIC_SUPABASE_URL` | Project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Current publishable/anon key |
| `NEXT_PUBLIC_API_URL` | Omit/empty for this repository's same-origin Vercel rewrite. Do not use `localhost`. |

Do not set `DATABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, or `SUPABASE_JWT_SECRET` in the frontend service.
