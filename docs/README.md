# ExploitReplay — Complete Documentation Suite

Welcome to the official technical documentation for **ExploitReplay**, an AI-assisted historical exploit intelligence and smart contract security regression testing platform.

---

## 📚 Documentation Index

| Document | Topic & Scope | Target Audience |
|---|---|---|
| [**System Architecture**](./architecture.md) | High-level topology, component interaction, service boundary separation, data flow, and technology stack. | Architects, Senior Engineers |
| [**Developer Setup Guide**](./development-setup.md) | Local environment preparation, Node & Python virtual environments, database seeding, environment variables, running dev servers, and troubleshooting. | All Developers |
| [**API Specification & Contract**](./api-contract.md) | Complete REST API specification: request/response schemas, query parameters, Bearer JWT authentication, and status codes. | Frontend & Backend Engineers |
| [**Core Security & Replay Engine**](./core-engine.md) | Solidity AST parser, CEI taint tracking, historical exploit corpus, hybrid BM25 retrieval, Foundry EVM execution sandbox, and comparative patch verification. | Security Researchers, Core Devs |
| [**Database & Storage Architecture**](./database.md) | PostgreSQL / SQLite relational entities, schema migrations (`001`, `002`), Supabase S3 storage buckets, and pooler configuration. | Database Engineers, DevOps |
| [**Security & Threat Model**](./security.md) | Fail-closed Supabase JWT validation, sandboxed EVM execution isolation, 14-day inactivity lifecycle, rate limits, and known security boundaries. | AppSec, Security Auditors |
| [**Vercel Deployment Architecture**](./deployment.md) | Single-project Vercel Services setup, serverless routing rules, environment variables, Supabase connection pool tuning, and post-deployment checklist. | DevOps, Release Engineers |
| [**Design System & UI/UX**](./design-system.md) | Neo-Brutalist visual identity, warm ivory palette, typography stack, interactive security-data background, custom cursor, 3D hero terminal, and App Router structure. | Frontend Engineers, Designers |
| [**Project Roadmap & Gaps**](./roadmap.md) | Audit of verified features, serverless limitations, technical debt, and prioritized future enhancements. | Product Managers, Contributors |
| [**Contributing & Code Standards**](./contributing.md) | Repository organization, git commit practices, code styles, testing requirements (`pytest`, `npm run build`), and PR checklists. | Open Source Contributors |
| [**AI Onboarding Context**](../AI_CONTEXT.md) | Machine-readable orientation guide for Antigravity and AI coding agents: core mental model, constraints, file map, and execution guidelines. | AI Coding Assistants |

---

## 🧭 System Topology Overview

```
                        ┌────────────────────────────────────────────────────────┐
                        │                 Client Browser                         │
                        │     Next.js 16 App Router (React 19, Tailwind)         │
                        │    Monaco Solidity Editor, Canvas Security Field       │
                        └───────────────────────────┬────────────────────────────┘
                                                    │
                                     (HTTP / JSON - Relative API)
                                                    │
                                                    ▼
                        ┌────────────────────────────────────────────────────────┐
                        │             Unified Vercel Service Domain              │
                        │           https://exploitreplay.vercel.app             │
                        └─────────────┬────────────────────────────┬─────────────┘
                                      │                            │
                                      ▼ (/*)                       ▼ (/api/v1/*)
                        ┌──────────────────────────┐ ┌───────────────────────────┐
                        │     Frontend Service     │ │      Backend Service      │
                        │     Next.js Server       │ │      FastAPI (ASGI)       │
                        │    (root: frontend/)     │ │     (root: backend/)      │
                        └──────────────────────────┘ └─────────────┬─────────────┘
                                                                   │
                         ┌─────────────────────────────────────────┼────────────────────────────────────────┐
                         │                                         │                                        │
                         ▼                                         ▼                                        ▼
        ┌──────────────────────────────────┐      ┌──────────────────────────────────┐    ┌──────────────────────────────────┐
        │       Supabase PostgreSQL        │      │       Supabase S3 Storage        │    │    Dedicated EVM Execution       │
        │ - Relational Tables & Migrations │      │ - 'contracts' (Private Bucket)   │    │ - Local Foundry (forge/anvil)    │
        │ - Seeded Exploit Corpus          │      │ - 'reports' (Private Bucket)     │    │ - Or Remote Runner Service       │
        │ - Transaction Pooler (Port 6543) │      │                                  │    │                                  │
        └──────────────────────────────────┘      └──────────────────────────────────┘    └──────────────────────────────────┘
```

---

## ⚡ Quick Start for New Teammates

1. **Clone & Environment Setup:**
   ```bash
   git clone https://github.com/your-org/ExploitReplay.git
   cd ExploitReplay
   cp .env.example .env
   ```
2. **Launch Backend (Python 3.10+):**
   ```bash
   python -m venv backend/venv
   # Windows: backend\venv\Scripts\Activate.ps1 | Linux: source backend/venv/bin/activate
   pip install -r backend/requirements.txt
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
3. **Launch Frontend (Node 18+):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. **Access the App:**
   - Web Platform: `http://localhost:3000`
   - FastAPI Interactive Swagger Documentation: `http://localhost:8000/docs`

