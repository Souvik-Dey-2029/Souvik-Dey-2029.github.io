# ExploitReplay Architecture Overview

ExploitReplay is a smart-contract security investigation platform engineered to analyze Solidity contracts by coupling static analysis, historical exploit intelligence, Retrieval-Augmented Generation (RAG), and controlled security testing.

## System Topology

```
+-------------------------------------------------------------+
|                        Client Browser                       |
|   Next.js 14+ App Router, Monaco Editor, Tailwind, shadcn   |
+------------------------------+------------------------------+
                               |
            +------------------+------------------+
            | (Auth Tokens & File Upload)         | (REST API Calls)
            v                                     v
+-----------------------+              +----------------------+
|    Supabase Cloud     |              |   FastAPI Backend    |
| - Supabase Auth (JWT) |              | - Auth Validation    |
| - Private Storage     |              | - Contract Logic     |
| - PostgreSQL & RLS    |              | - Analysis Pipeline  |
| - pgvector (Future)   |              | - Job Coordinator    |
+-----------------------+              +----------+-----------+
                                                  |
                                       +----------v-----------+
                                       |  Security Engine     |
                                       |  (Modular Execution) |
                                       | - Slither AST Parser |
                                       | - Exploit Corpus     |
                                       | - Foundry / Anvil    |
                                       | - LLM Investigation  |
                                       +----------------------+
```

## Key Principles & Guardrails

1. **Independent Deployability**:
   - **Frontend**: Next.js deployed on Vercel or similar static/SSR host.
   - **Backend**: Python FastAPI deployed on Render, Fly.io, or AWS ECS via Docker.
   - **Database**: Supabase PostgreSQL with strict Row Level Security (RLS).
2. **Zero-Trust Backend**:
   - The FastAPI backend never trusts user IDs passed in query parameters or request bodies.
   - FastAPI decodes and verifies the Supabase-issued JWT Bearer token on every protected endpoint and resolves the user ID directly from the token `sub` claim.
3. **No Untrusted Execution on Web Host**:
   - Contract source code is treated as untrusted data.
   - Slither analysis runs through isolated subprocesses. Future execution tests (Foundry/Anvil) run in sandboxed, disposable environments with network egress restricted.
   - Live mainnet/testnet transactions are never executed with user contract code.
4. **Asynchronous Analysis Workflow**:
   - High-depth static analysis and exploit replay may exceed typical HTTP request timeouts.
   - The platform uses an asynchronous job lifecycle: `queued` -> `processing` -> `completed` / `failed`.
   - The frontend polls or listens for status changes and displays progress gracefully.

## Data Layer Separation

- **PostgreSQL**: Stores relational metadata (users, profiles, projects, contracts, analyses, jobs, findings).
- **Private Storage**: Holds uploaded Solidity files and generated report artifacts. Never exposed publicly; served via short-lived signed URLs or backend streaming.
- **Vector Database (Supabase pgvector)**: Reserved for embedding historical exploit writeups, vulnerability patterns, and post-mortems for RAG retrieval.

