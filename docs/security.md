# ExploitReplay — Security Architecture & Threat Model

Security is fundamental to ExploitReplay. Because the platform ingests, processes, and simulates untrusted smart contract code and exploit vectors, rigorous isolation and fail-closed authentication are applied across every layer.

---

## 1. Threat Model & Boundaries

```mermaid
flowchart TD
    subgraph Untrusted["Untrusted External Zone"]
        MaliciousActor["Adversary / Untrusted Input"]
        HostileCode["Hostile Solidity / Exploit Payload"]
    end

    subgraph DefenseLayer["Edge & Perimeter Defense"]
        RateLimit["Rate Limiting & CORS Filtering"]
        JWTCrypto["Cryptographic JWT Validation\n(Supabase HS256/RS256)"]
        SessionCheck["14-Day Inactivity Enforcement"]
    end

    subgraph AppBoundary["Application Boundary (FastAPI)"]
        ParserSanitization["Regex / Lexer AST Sanitization"]
        DBParam["Parameterized SQL Queries (SQLAlchemy 2.0)"]
    end

    subgraph SandboxedExecution["Execution Boundary"]
        LocalSandbox["Ephemeral Foundry Directory\n(No Network / Isolated Filesystem)"]
        ExternalRunner["Remote Worker Sandbox\n(Ephemeral Container / MicroVM)"]
    end

    MaliciousActor --> RateLimit
    HostileCode --> RateLimit
    RateLimit --> JWTCrypto
    JWTCrypto --> SessionCheck
    SessionCheck --> AppBoundary
    AppBoundary --> DBParam
    AppBoundary --> SandboxedExecution
```

---

## 2. Authentication & Session Lifecycles

### 2.1 Fail-Closed Supabase JWT Verification
Authentication logic is enforced in `backend/app/auth.py`:
- In production (`ENVIRONMENT=production`), the backend verifies the token against `SUPABASE_JWT_SECRET`.
- If the token signature is invalid, claims are expired, or `sub` is absent, the request is immediately rejected with HTTP 401.
- `DEV_AUTH_BYPASS` is an explicit development toggle that is guarded: if `ENVIRONMENT=production` and `DEV_AUTH_BYPASS=True`, the application refuses to start up.

### 2.2 14-Day Inactivity Session Termination
The frontend tracks user activity (clicks, keypresses, mouse movement) and checks against `last_active_at`:
- If 14 continuous days elapse without activity, client-side session tokens are cleared, and the user is redirected to `/login`.
- The backend stores and updates `last_active_at` on authenticated requests.

---

## 3. EVM & Replay Execution Sandboxing

Executing untrusted Solidity exploit code presents specific attack vectors:

1. **Host System Escape**:
   - Compiling and executing contracts via `forge test` occurs inside ephemeral directories with restricted process permissions.
   - Foundry configuration flags (`--no-storage-caching`, `--rpc-url` isolation) prevent cross-tenant disk contamination.

2. **Network DoS & RPC Exhaustion**:
   - Replay fork requests are throttled and restricted to approved public/private RPC providers.
   - Gas limits (`gas_limit: 30000000`) prevent runaway execution loops from consuming server CPU resources.

3. **Serverless Portability & Zero-Execution Risk**:
   - On platforms like Vercel where native compilation binaries are untrusted or unsupported, execution is either routed to a dedicated containerized runner (`FOUNDRY_EXECUTION_SERVICE_URL`) or evaluated using deterministic AST structural simulation.
   - Replay results clearly identify the `execution_mode`, preventing false confirmation of live execution when running structurally.

---

## 4. Code & Data Protection

- **Database Protection**: All database queries are executed via SQLAlchemy 2.0 async ORM with parameterized inputs, eliminating SQL injection.
- **Tenant Isolation**: All queries for projects, contracts, and analyses filter by `user_id` derived from the cryptographically verified JWT, preventing Cross-User Insecure Direct Object References (IDOR).
- **Environment Separation**: Secrets (`JWT_SECRET`, `SUPABASE_KEY`, `GEMINI_API_KEY`) are loaded via environment variables and never exposed to the client bundle. Only `NEXT_PUBLIC_*` variables are bundled into frontend assets.

