# ExploitReplay — Database & Storage Architecture

ExploitReplay uses an asynchronous persistence model with PostgreSQL (via Supabase) in production and SQLite (`aiosqlite`) during local development.

---

## 1. Entity-Relationship Model

```mermaid
erDiagram
    PROFILES ||--o{ PROJECTS : owns
    PROJECTS ||--o{ CONTRACTS : contains
    PROJECTS ||--o{ ANALYSES : runs
    CONTRACTS ||--o{ ANALYSES : inspects
    ANALYSES ||--o{ FINDINGS : yields
    ANALYSES ||--o{ REPLAYS : verifies
    ANALYSES ||--o{ REPORTS : compiles
    HISTORICAL_INCIDENTS ||--o{ FINDINGS : references

    PROFILES {
        uuid id PK
        string email
        string full_name
        string role
        timestamp last_active_at
        timestamp created_at
    }

    PROJECTS {
        uuid id PK
        uuid user_id FK
        string name
        string description
        timestamp created_at
        timestamp updated_at
    }

    CONTRACTS {
        uuid id PK
        uuid project_id FK
        string name
        text source_code
        string compiler_version
        string contract_address
        int chain_id
        timestamp created_at
    }

    ANALYSES {
        uuid id PK
        uuid project_id FK
        uuid contract_id FK
        string status
        text summary
        int findings_count
        timestamp created_at
    }

    FINDINGS {
        uuid id PK
        uuid analysis_id FK
        string title
        string severity
        string swc_id
        string cwe_id
        int line_number
        text code_snippet
        text remediation
        json metadata
    }

    REPLAYS {
        uuid id PK
        uuid analysis_id FK
        string status
        string execution_mode
        int fork_block
        int gas_consumed
        json execution_trace
        json state_diff
        text diagnostics
        timestamp created_at
    }

    REPORTS {
        uuid id PK
        uuid analysis_id FK
        string format
        string content_url
        timestamp created_at
    }

    HISTORICAL_INCIDENTS {
        string id PK
        string name
        string category
        decimal amount_stolen_usd
        text attack_vector
        json metadata
    }
```

---

## 2. Table Specifications & Schemas

### 2.1 `profiles`
Tracks user account metadata and inactivity session timestamps.
- `id` (UUID, PK): References Supabase `auth.users.id`.
- `email` (TEXT, NOT NULL): User email.
- `role` (TEXT, DEFAULT 'auditor'): Access role (`auditor`, `admin`, `team_lead`).
- `last_active_at` (TIMESTAMPTZ): Used by frontend/backend to enforce 14-day inactivity invalidation.

### 2.2 `projects`
Organizational workspaces for security assessments.
- `id` (UUID, PK): Auto-generated UUID.
- `user_id` (UUID, FK): Owner of the project.
- `name` (VARCHAR(255), NOT NULL): Project display name.
- `description` (TEXT): Audit scope and notes.

### 2.3 `contracts`
Source files and compilation artifacts under assessment.
- `id` (UUID, PK): Contract ID.
- `project_id` (UUID, FK): Project workspace relationship.
- `name` (VARCHAR(255), NOT NULL): File or contract name (e.g., `LendingVault.sol`).
- `source_code` (TEXT, NOT NULL): Solidity source content.
- `compiler_version` (VARCHAR(50)): Target solc version.

### 2.4 `analyses`
Execution sessions of static analysis and exploit matching.
- `id` (UUID, PK): Analysis run ID.
- `contract_id` (UUID, FK): Evaluated contract.
- `status` (VARCHAR(50)): `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`.
- `findings_count` (INTEGER): Summary count of detected vulnerabilities.

### 2.5 `findings`
Individual detected vulnerabilities or security warnings.
- `severity` (VARCHAR(20)): `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFORMATIONAL`.
- `swc_id` (VARCHAR(50)): Smart Contract Weakness Classification identifier.
- `cwe_id` (VARCHAR(50)): Common Weakness Enumeration identifier.
- `line_number` (INTEGER): Location in source code.

### 2.6 `replays`
Foundry EVM execution results and transaction traces.
- `status` (VARCHAR(50)): `REPRODUCED`, `UNVERIFIED`, `FAILED`, `INCONCLUSIVE`.
- `execution_mode` (VARCHAR(50)): `SANDBOX_FORK`, `REMOTE_WORKER`, `STRUCTURAL_SIMULATION`.
- `execution_trace` (JSONB): Call tree, opcodes, memory/storage diffs.

---

## 3. Migrations & Versioning

Database migrations reside in `database/migrations/`:

1. **`001_initial_schema.sql`**:
   - Creates extensions (`uuid-ossp`).
   - Declares `projects`, `contracts`, `analyses`, `findings`, `replays`, and `reports` tables with indexes on foreign keys.
2. **`002_user_profiles.sql`**:
   - Declares `profiles` table.
   - Configures PostgreSQL row-level triggers to auto-create profile rows when a new user signs up via Supabase Auth.

---

## 4. Object Storage (Supabase S3)

Non-relational artifacts are stored in Supabase Storage buckets:
- **`contract-sources`**: Original uploaded `.sol` files and multi-file zip bundles.
- **`foundry-traces`**: Raw execution logs and call traces exceeding 1MB.
- **`audit-reports`**: Exported PDF, HTML, and Markdown report artifacts.

