# Contributing — BLS-Track and legacy desktop
# المساهمة في BLS-Track وتطبيق سطح المكتب القديم

This repository contains two distinct product tracks:

- **BLS-Track (active):** FastAPI + PostgreSQL backend and Vue PWA for specimen receipt, dispatch, delivery, tracking and chain of custody.
- **Legacy desktop:** PySide6 + SQLite application retained for compatibility. It is not feature-equivalent to BLS-Track.

Read [repository governance](docs/REPOSITORY_GOVERNANCE.md), [documentation index](docs/README.md) and [current release status](docs/BLS_TRACK_CURRENT_RELEASE_STATUS.md) before changing architecture or release policy.

## Prerequisites

| Track | Runtime | Supporting services |
|---|---|---|
| BLS backend | Python 3.12 | PostgreSQL 16, Valkey 9.2 |
| BLS frontend | Node.js 24 | npm lockfile |
| Legacy desktop | Python 3.11+ | SQLite |
| Integration | Docker Compose v2 | PostgreSQL and Valkey containers |

Use the versions in CI. Do not upgrade runtime versions independently in a feature PR.

## Legacy desktop setup

Run from repository root:

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

The desktop client and its local SQLite database are a separate compatibility track. Do not use it as evidence that the BLS PWA/backend is production-ready.

## BLS backend setup

Run from repository root:

```bash
python3.12 -m venv .venv-backend
# Linux/macOS
source .venv-backend/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

Configure a local PostgreSQL database and Valkey service using synthetic data and local-only credentials. Never copy production credentials or patient data into development.

Start the API:

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

## BLS frontend setup

Run from repository root:

```bash
cd frontend
npm ci
npm run dev
```

## Tests and validation

Run from repository root unless the command says otherwise:

```bash
# BLS backend API, security and integration tests
PYTHONPATH=backend python -m pytest backend/tests -q

# Legacy desktop tests
python -m pytest tests/ -q

# Documentation links and path traversal checks
python scripts/check_docs_links.py
python -m pytest tests/test_docs_links.py -q

# Frontend tests and production build
cd frontend
npm ci
npm run test:unit
npm run build
```

For the full release gate, use the repository GitHub Actions workflow. A local unit-test pass does not replace PostgreSQL migration checks, Valkey integration, container builds, security scans, exact-head CI or field acceptance.

## Branch and pull request workflow

1. Check the live branch/PR graph and read [repository governance](docs/REPOSITORY_GOVERNANCE.md).
2. While PR #23 remains open, branch BLS core work from `feature/bls-track-specimen-v2`. Do not branch from `main` for ordinary BLS development.
3. Use `main` for stable history only. No direct development commits.
4. For stacked work, branch from the parent PR head and identify the parent PR in the PR description.
5. Keep one bounded purpose per branch. Do not combine legacy desktop and BLS API/PWA work without a documented contract.
6. Use lowercase branch prefixes: `feature/`, `fix/`, `security/`, `docs/`, `chore/`, `experiment/` or `release/`.
7. Complete the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Include exact head SHA, CI run, tests, tenant/security impact, migration and rollback notes.
8. Keep a PR Draft until exact-head CI and review pass. A green run on an older SHA does not count.
9. Do not delete or force-update shared branches as part of routine cleanup.

## Code and documentation standards

- Python: type hints, focused functions, Ruff-compatible formatting and tests.
- Vue: Composition API, shared components, explicit loading/error/empty states and RTL/LTR parity.
- Authorization: enforce tenant and facility scope on the server; never trust client-supplied organization IDs.
- Custody/audit: append-only events; corrections must be attributable new events.
- Offline: distinguish locally queued work from server-confirmed dispatch/receipt.
- Arabic UX: use clear Arabic labels for Iraqi health-sector users; keep API identifiers and technical commands precise.
- Documentation: maintained documents belong under `docs/`; do not add new certification or readiness reports to repository root.

## Security and data protection

- Use synthetic data only in tests, issues, screenshots and pull requests.
- Never commit patient identifiers, specimen barcodes, real attachments, database dumps, secrets or private keys.
- Report vulnerabilities through the private security advisory link in GitHub, not a public issue.
- Do not weaken authorization to make tests pass.
- Every security fix requires a negative test for the unauthorized case.

## Commit messages

Use conventional prefixes: `feat:`, `fix:`, `security:`, `docs:`, `refactor:`, `test:`, `chore:`.

Include an Arabic explanation when the change affects user-facing Iraqi workflows. Reference the relevant issue or PR when applicable.
