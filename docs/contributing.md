# ExploitReplay — Contributing Guidelines

Thank you for contributing to ExploitReplay. This document outlines our development workflow, coding standards, and pull request procedures.

---

## 1. Development Workflow

1. **Fork & Branch**:
   - Create a branch from `main`:
     ```bash
     git checkout -b feat/your-feature-name
     # or: fix/bug-description
     ```
2. **Local Environment**:
   - Set up your local environment following the [Developer Setup Guide](development-setup.md).
   - Ensure backend tests pass:
     ```powershell
     & "backend\venv\Scripts\pytest.exe" backend\tests -v
     ```
   - Ensure frontend builds cleanly:
     ```powershell
     cd frontend
     npm run lint
     npm run build
     ```
3. **Commit Messages**:
   - Follow the Conventional Commits specification:
     - `feat: add reentrancy guard detection rule`
     - `fix: resolve auth redirection loop on public landing`
     - `docs: update deployment architecture guide`
     - `test: add unit test for BM25 retrieval ranking`

---

## 2. Code Standards & Style

### 2.1 Backend (Python)
- **Format & Lint**: Black, isort, and Flake8 / Ruff.
- **Typing**: Use Python 3.10+ type annotations throughout. All service methods and API endpoints must specify parameter types and return schemas.
- **Pydantic**: Use Pydantic v2 conventions (`model_validate`, `field_validator`).
- **SQLAlchemy**: Use 2.0 async syntax (`select()`, `await session.execute()`). Avoid raw non-parameterized SQL strings.

### 2.2 Frontend (TypeScript & Next.js)
- **App Router**: Follow Next.js 16 App Router standards. Keep Client Components marked with `"use client"` minimal and leaf-oriented.
- **Styling**: Tailwind CSS using defined design tokens (`bg-ivory`, `card-parchment`, `ink-charcoal`, `accent-lime`, `accent-red`). Avoid ad-hoc arbitrary hex values where design tokens exist.
- **State Management**: Prefer React hooks and context for shared session state.

---

## 3. Pull Request Checklist

Before submitting your PR, ensure:
- [ ] Backend tests run and pass without failures (`pytest backend/tests`).
- [ ] Frontend build succeeds without TypeScript or ESLint errors (`npm run build`).
- [ ] Any new API endpoints are documented in `docs/api-contract.md`.
- [ ] No hardcoded secrets, API keys, or private tokens are committed.
- [ ] All new features include relevant unit or integration tests.

