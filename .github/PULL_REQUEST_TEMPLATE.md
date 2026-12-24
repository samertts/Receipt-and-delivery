## Purpose
<!-- One sentence describing the problem and intended outcome. -->

## Scope
- [ ] BLS-Track specimen workflow
- [ ] Legacy desktop compatibility
- [ ] Security / privacy
- [ ] Infrastructure / deployment
- [ ] Documentation only

## Change summary
<!-- List the important code, schema, configuration and documentation changes. -->

## Validation
- [ ] Backend tests
- [ ] Frontend tests and production build
- [ ] Ruff / Bandit / pip-audit / npm audit
- [ ] Database migration and drift checks (if applicable)
- [ ] Docker Compose / container validation (if applicable)
- [ ] Cross-organization authorization tests (if applicable)
- [ ] Exact head SHA and CI run recorded below

**Head SHA:**
**CI run:**
**Test environment:**

## Data and security impact
- [ ] No real patient/specimen data or secrets included
- [ ] Tenant/facility scope checked server-side
- [ ] Attachments, exports, logs and background jobs reviewed
- [ ] Audit and custody immutability preserved
- [ ] Offline/idempotency/replay behavior reviewed
- [ ] New dependencies and advisories reviewed

## Database and operations
- [ ] Migration is backward-compatible or has an approved maintenance plan
- [ ] Backup and restore implications documented
- [ ] Rollback/recovery steps documented
- [ ] No production configuration or secret changed implicitly
- [ ] Clinical form changes have named laboratory owner approval

## Parallel development
**Base branch:**
**Parent PR (if stacked):**
**Files intentionally shared with other branches:**

- [ ] No unrelated changes
- [ ] No force-push to shared branches
- [ ] No branch was deleted as part of this PR

## Release status
- [ ] This PR does not claim production readiness without field evidence
- [ ] Remains Draft until all required checks and reviews pass
