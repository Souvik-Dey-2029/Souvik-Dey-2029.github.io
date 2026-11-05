# ExploitReplay — Database & Storage Architecture

ExploitReplay uses an asynchronous persistence model with **Supabase PostgreSQL 17** via `asyncpg` and SQLAlchemy 2.0.

---

## 1. Database Configuration & Pooling

- **Engine:** `postgresql+asyncpg`
- **Pooler:** Supabase Connection Pooler (`aws-0-ap-south-1.pooler.supabase.com:6543/postgres`)
- **Mode:** Transaction pooling with `NullPool` (ensures event-loop isolation in serverless and async FastAPI workloads)
- **Prepared Statement Caching:** Disabled (`statement_cache_size=0`, `prepared_statement_cache_size=0`) as required by PgBouncer transaction mode
- **SSL:** `ssl="require"`
- **Schema Management:** Deployed Supabase SQL migrations (no destructive `create_all` in production)

---

## 2. Entity-Relationship Model

```mermaid
erDiagram
    AUTH_USERS ||--o{ PROFILES : identity
    AUTH_USERS ||--o{ PROJECTS : owns
    AUTH_USERS ||--o{ CONTRACTS : uploads
    AUTH_USERS ||--o{ ANALYSES : triggers
    PROJECTS ||--o{ CONTRACTS : contains
    PROJECTS ||--o{ ANALYSES : runs
    CONTRACTS ||--o{ ANALYSES : inspects
    ANALYSES ||--o{ FINDINGS : yields
    ANALYSES ||--o{ TEST_EXECUTIONS : verifies
    ANALYSES ||--o{ REPORTS : compiles
    FINDINGS ||--o{ TEST_EXECUTIONS : targets
    EXPLOIT_INCIDENTS ||--o{ TEST_EXECUTIONS : informs
    TEST_EXECUTIONS ||--o{ PATCH_VERIFICATIONS : evaluates
    AUTH_USERS ||--o{ PAYMENT_TRANSACTIONS : pays

    PROJECTS {
        uuid id PK
        uuid user_id FK
        text name
        text description
        text repository_url
        text default_branch
        text language
        timestamptz created_at
        timestamptz updated_at
    }

    CONTRACTS {
        uuid id PK
        uuid project_id FK
        uuid user_id FK
        text contract_name
        text file_name
        text storage_path
        text solidity_version
        text source_hash
        bigint source_size
        text source_code
        timestamptz uploaded_at
        timestamptz updated_at
    }

    ANALYSES {
        uuid id PK
        uuid project_id FK
        uuid contract_id FK
        uuid user_id FK
        text status
        text analysis_type
        text summary
        text error_message
        timestamptz started_at
        timestamptz completed_at
        timestamptz created_at
    }

    FINDINGS {
        uuid id PK
        uuid analysis_id FK
        uuid contract_id FK
        uuid user_id FK
        text title
        text vulnerability_type
        text severity
        text description
        text source_location
        int line_start
        int line_end
        text evidence
        text recommendation
        float confidence
        timestamptz created_at
    }

    EXPLOIT_INCIDENTS {
        uuid id PK
        text incident_id UK
        text name
        text protocol
        text vulnerability_type
        text attack_description
        text root_cause
        text affected_contract
        text transaction_hash
        text impact_summary
        text loss_amount_usd
        text exploit_preconditions
        text vulnerable_code_snippet
        text fixed_code_snippet
        text mitigation
        text test_harness_template
        text reference_urls
        text harness_status
        timestamptz created_at
    }

    TEST_EXECUTIONS {
        uuid id PK
        uuid analysis_id FK
        uuid finding_id FK
        uuid incident_id FK
        uuid user_id FK
        text execution_status
        text execution_environment
        text execution_trace
        bigint gas_used
        text error_message
        timestamptz started_at
        timestamptz completed_at
        timestamptz created_at
    }

    PATCH_VERIFICATIONS {
        uuid id PK
        uuid test_execution_id FK
        uuid finding_id FK
        uuid user_id FK
        uuid original_contract_id FK
        uuid patched_contract_id FK
        text verification_status
        bool exploit_prevented
        bool legitimate_behavior_preserved
        text verification_evidence
        text error_message
        timestamptz created_at
    }

    REPORTS {
        uuid id PK
        uuid user_id FK
        uuid project_id FK
        uuid analysis_id FK
        text report_type
        jsonb report_data
        text storage_path
        timestamptz created_at
    }

    PAYMENT_TRANSACTIONS {
        uuid id PK
        uuid user_id FK
        text paypal_order_id UK
        text paypal_capture_id
        text amount
        text currency
        text status
        text entitlement_type
        int credits_granted
        text raw_payload
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## 3. Row-Level Security (RLS) Policy Architecture

All application tables enforce PostgreSQL Row-Level Security policies tied to `auth.users(id)`:

- **SELECT / UPDATE / DELETE:** `WHERE user_id = auth.uid()`
- **INSERT:** `WITH CHECK (user_id = auth.uid())`
- **Exploit Incidents:** Public read-only access for all authenticated users; administrative mutations restricted.
- **Storage Buckets:**
  - `contracts`: Private bucket (`authenticated` read/write access scoped to `${user_id}/*`).
  - `reports`: Private bucket (`authenticated` read/write access scoped to `${user_id}/*`).
