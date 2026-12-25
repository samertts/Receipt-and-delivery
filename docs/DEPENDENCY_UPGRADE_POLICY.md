# Dependency and Runtime Update Policy

## Objective

Keep BLS-Track on maintained, security-supported releases without accepting unreviewed major-version changes or breaking the laboratory custody workflow.

## Update controls

- Dependabot proposes weekly updates for backend Python, desktop Python, frontend npm, Docker images, and GitHub Actions.
- CI must pass dependency vulnerability audits, frontend `npm audit --audit-level=high`, Bandit, lint, unit/integration tests, migration checks, and container builds.
- Do not auto-merge dependency PRs. Review changelogs, provenance, compatibility, and the actual CI diff first.
- Group patch/minor updates to reduce review overhead. Major updates remain separate and require an explicit compatibility review.
- Keep exact direct dependency pins. Regenerate package lockfiles with the package manager; never hand-edit lockfile versions.
- Prefer the latest supported maintenance release when a major upgrade would add unnecessary migration risk.

## December 24, 2026 refresh

- FastAPI: 0.141.1 → 0.168.4.
- SQLAlchemy: 2.0.41 → 2.0.59 (latest maintenance release in the 2.0 line; defer 2.1 until separately validated).
- PyJWT: 2.15.0 → 2.15.1; removed the obsolete PYSEC-2026-4140 audit ignore.
- cryptography: 50.0.0 → 51.0.1 in backend and desktop dependency sets.
- PostgreSQL container: 16-alpine → 16.16-alpine.
- Valkey remains 9.2.2-alpine, the current security release at this review.
- Node 24 and Nginx 1.30.9 remain as currently configured.

## Temporary Pillow exception

Pillow 13.0.0 remains temporarily pinned because the upstream advisory has no released patched PyPI version as of this review. The affected API is ImageMath integer division/modulo on mode-I images; the application does not call ImageMath. Do not introduce ImageMath use. Keep strict image input validation and remove the audit exception immediately when an upstream fixed stable release is available. See [security-exceptions.md](security-exceptions.md).

## Release discipline

1. Apply updates on a feature branch.
2. Run full CI and inspect transitive dependency changes.
3. Test migrations from an empty database and from the previous supported schema.
4. Test authentication, RBAC, tenant isolation, specimen custody, offline synchronization, OCR, PDF/barcode/QR generation, and backup/restore.
5. Keep the production release blocked until field acceptance and disaster-recovery drills are completed.
