# Environment audit

The checked-in code uses a FastAPI backend, Next.js frontend, Supabase Auth/Storage, and SQLAlchemy. SQLite is supported for local development/tests only; production code already verifies non-SQLite connectivity rather than creating tables.

Production needs a Supabase PostgreSQL URL compatible with `asyncpg`. The backend normalizes `postgres://` and `postgresql://` to `postgresql+asyncpg://`, uses SSL, and disables prepared-statement caching for Supabase transaction poolers. Apply the repository migrations with Supabase CLI/dashboard before deployment; the app does not apply PostgreSQL migrations at startup.

Authentication supports ES256 through JWKS and legacy HS256 through a real shared secret. It never accepts a KID as a secret. `DEV_AUTH_BYPASS` is rejected in a Vercel/production process.

The `contracts` bucket migration creates a private 10 MB bucket and user-folder RLS policies. Backend uploads use the service-role key after route ownership checks, so the bucket must remain private and the service role must be available only to the backend.
