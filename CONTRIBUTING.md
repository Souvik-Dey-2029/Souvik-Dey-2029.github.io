# Contributing to ExploitReplay

First off, thank you for considering contributing to ExploitReplay! It's people like you that make ExploitReplay such a powerful tool for smart contract security research and audit automation.

Following these guidelines helps maintain project quality, consistency, and transparent security standards.

---

## Code of Conduct

We are committed to providing a welcoming, inclusive, and harassment-free experience for everyone. Please be respectful, constructive, and collaborative in all project interactions.

---

## How Can I Contribute?

### 1. Reporting Bugs & Security Findings
- Ensure the bug was not already reported by searching existing GitHub Issues.
- If you're reporting a bug, please include:
  - Clear summary of the issue.
  - Steps to reproduce.
  - Contract code or test scenario used (if applicable).
  - Expected vs actual behavior.
  - OS, Python, and Node versions.

> **Responsible Security Disclosures**: If you discover a critical vulnerability in ExploitReplay itself or its sandbox boundaries, please email the maintainers directly or use private vulnerability reporting rather than opening a public issue.

### 2. Adding Historical Exploit Incidents
When adding historical incidents to the intelligence corpus:
- Ground all facts in official post-mortems and verified on-chain transactions.
- Clearly document attack preconditions (differentiating between directly verified source evidence and heuristic assumptions).
- Provide official source references and incident URLs.
- Include unit tests verifying correlation behavior and false-positive suppression.

### 3. Improving AST Analyzers & Detection Rules
- Keep detectors deterministic and evidence-grounded.
- Avoid heuristic assumptions masquerading as confirmed vulnerabilities.
- Add test cases covering both vulnerable patterns and remediated patterns (Checks-Effects-Interactions, reentrancy guards, proper modifier authorizations).

### 4. Enhancing UI / UX & Frontend
- ExploitReplay uses **Next.js 16 (App Router)**, **React 19**, and **Tailwind CSS**.
- Ensure all components are strictly typed and pass `npm run build` cleanly without TypeScript errors.
- Adhere to the established dark cyber-security design system.

---

## Development Workflow

1. **Fork and Clone** the repository.
2. **Create a Branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Backend Setup**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # Or backend\venv\Scripts\Activate.ps1 on Windows
   pip install -r requirements.txt
   pytest
   ```
4. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
5. **Testing**:
   - Ensure all pytest tests pass: `pytest` in `backend/`.
   - Ensure the Next.js production build succeeds: `npm run build` in `frontend/`.
6. **Submit a Pull Request**:
   - Provide a clear, descriptive PR title and summary.
   - Reference any relevant issues.

---

## Project Structure Overview

```
ExploitReplay/
├── backend/                  # FastAPI security engine, AST analysis & replay runners
├── frontend/                 # Next.js 16 App Router UI & Monaco Editor workspace
├── database/                 # Supabase PostgreSQL schema & migration scripts
├── docs/                     # Architectural specs, API contracts, setup guides
├── LICENSE                   # MIT License
└── CONTRIBUTING.md           # Contribution guidelines
```

---

## Core Contributors & Maintainers

ExploitReplay is maintained by the **ExploitReplay Team** (@The-Lazy-Four).

Thank you for contributing to safer smart contracts and verifiable Web3 security!
