# ExploitReplay — Roadmap, Known Limitations & Technical Debt

This document tracks verified completed features, current operational limitations, and planned future milestones for ExploitReplay.

---

## 1. Verified & Implemented Capabilities

- [x] **Static AST Inspection Engine (`solidity_ast.py`)**:
  - Checks-Effects-Interactions (CEI) state mutation after external call violation detection.
  - Access control and privileged function modifier validation.
  - `tx.origin` anti-pattern flagging.
  - Basic price oracle spot reserve dependency warnings.
- [x] **Historical Exploit Retrieval Engine (`retrieval_engine.py`)**:
  - BM25 text-similarity scoring across curated real-world Web3 incidents (`historical_exploits.json`).
  - Structural vulnerability pattern weighting.
  - Match confidence scoring and ranking.
- [x] **Foundry Replay Execution Dispatcher (`foundry_runner.py`)**:
  - Automated test harness generation.
  - Local `forge` invocation when CLI binary is detected.
  - Remote Foundry service proxying via `FOUNDRY_EXECUTION_SERVICE_URL`.
  - Deterministic structural replay fallback with transparent diagnostics.
- [x] **Authentication & Session Lifecycle**:
  - Fail-closed Supabase JWT token verification in production.
  - Configurable 14-day inactivity session invalidation.
  - Unauthenticated access to public landing page (`/`), with authenticated redirection flows.
- [x] **Refined Neo-Brutalist UI**:
  - Interactive Canvas cursor-reveal security background (`SecurityDataField.tsx`).
  - 3D interactive hero terminal with tilt response (`HeroTerminal3D.tsx`).
  - Monaco Editor integration for Solidity auditing.
- [x] **Single-Project Vercel Deployment Architecture**:
  - Dual-service configuration via `vercel.json`.
  - Serverless Python fallback adapter in `api/index.py`.

---

## 2. Known Limitations & Constraints

### 2.1 Foundry Execution in Serverless Environments
- **Limitation**: Native Foundry binaries (`forge`, `anvil`) cannot be packaged directly inside lightweight serverless functions on Vercel due to zip bundle size constraints (50MB uncompressed limit) and missing system dependencies (glibc/musl).
- **Current Behavior**: When deployed serverlessly without an external worker, the platform uses deterministic structural simulation and marks results with `execution_mode: "STRUCTURAL_SIMULATION"`.
- **Planned Solution**: Deployment of a managed worker pool running on AWS Fargate or Fly.io that consumes replay tasks via `FOUNDRY_EXECUTION_SERVICE_URL`.

### 2.2 AST Parser Coverage for Complex Multi-File Contracts
- **Limitation**: `solidity_ast.py` relies on lightweight lexical parsing and regex-based AST emulation rather than a full tree-sitter or native `solc` AST compiler pass. As a result, cross-file inheritance trees and custom assembly (`assembly { ... }`) memory taint tracking are partially analyzed.
- **Planned Solution**: Introduce tree-sitter-solidity WASM parser for full syntax tree fidelity.

### 2.3 Historical Corpus Size
- **Limitation**: The current dataset contains a curated set of prominent Web3 incidents (The DAO, Euler Finance, Cream Finance, Nomad Bridge, etc.).
- **Planned Solution**: Automated synchronization pipeline indexing Immunefi and Rekt.news post-mortems.

---

## 3. Future Roadmap

### Phase 1: Core Precision (Next Sprint)
- [ ] Tree-sitter Solidity syntax parsing.
- [ ] Slither / Aderyn static analyzer export connector.
- [ ] Multi-contract compilation artifact ingestion (Hardhat & Foundry artifact JSONs).

### Phase 2: Execution & Verification
- [ ] Dedicated containerized Foundry worker cluster on AWS / Fly.io.
- [ ] Automated RPC state caching for common mainnet fork blocks.
- [ ] Symbolic execution integration (Halmos / Mythril).

### Phase 3: Enterprise & Collaboration
- [ ] Team collaboration workspaces and multi-auditor comments.
- [ ] Automated PDF audit report export with custom branding and cryptographic signatures.
- [ ] Webhook triggers on new contract deployments to monitor protocol upgrades.

