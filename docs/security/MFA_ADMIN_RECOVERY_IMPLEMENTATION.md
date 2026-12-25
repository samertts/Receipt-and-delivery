# Administrative MFA recovery — implementation status

**Status:** Implemented in Draft PR #49, stacked on Draft PR #38. Not merged and not approved for production.  
**Scope:** Recovery of an active privileged BLS-Track account whose TOTP authenticator is unavailable. This is not a general password reset, account unlock or clinical workflow.

## Implemented workflow

1. An active system administrator with MFA enabled creates a request for a different active privileged account.
2. The requester re-authenticates with their current password and either a fresh TOTP step or an unused recovery code.
3. The request expires after 30 minutes. Only one unexpired pending request may exist per target.
4. A second active system administrator, distinct from both requester and target, reviews the reason and ticket reference.
5. The approver re-authenticates with current password plus fresh TOTP or an unused recovery code.
6. Approval atomically:
   - clears the target's encrypted TOTP secret and disables the old factor;
   - deletes the target's old recovery codes;
   - consumes all outstanding MFA login challenges;
   - increments the target's token version, revoking existing access/refresh sessions;
   - requires the target to enroll a new MFA factor before protected operations.
7. Rejection requires a reason. Expired, rejected and approved requests are terminal decisions.
8. After the target is contacted through an approved institutional channel, an administrator re-authenticates and records the notification outcome as delivered or failed.

The requester, target and approver must be three distinct people. The target cannot request or approve their own recovery. A target cannot attest that they personally received their own notification.

## API

All paths are under `/api/v1/auth`:

| Method | Path | Purpose |
|---|---|---|
| POST | `/mfa/admin-recovery/requests` | Create a recovery request |
| GET | `/mfa/admin-recovery/requests` | List up to 100 requests; optional status filter |
| POST | `/mfa/admin-recovery/requests/{request_id}/approve` | Approve and invalidate the target's old factor/session state |
| POST | `/mfa/admin-recovery/requests/{request_id}/reject` | Reject with a mandatory reason |
| POST | `/mfa/admin-recovery/requests/{request_id}/notification-outcome` | Record manual notification outcome |

Endpoints require an active system administrator with MFA enabled. State-changing requests require CSRF validation and fresh password/factor re-authentication. Responses set no-store headers and never return TOTP secrets, recovery codes, passwords or challenge tokens.

## Data integrity and security controls

- Forward-only Alembic migration adds `mfa_admin_recovery_requests`.
- Database constraints enforce distinct requester/target identities, valid statuses, non-negative notification attempts and expiry after creation.
- PostgreSQL triggers make request identity and justification immutable, constrain legal status/notification transitions, enforce a distinct approver, and reject DELETE/TRUNCATE.
- Failed re-authentication increments the persistent per-account MFA failure counter; five failures cause a 15-minute lockout. TOTP steps cannot be replayed; recovery codes are single-use and consumed in the same transaction as the action.
- Audit events reference the request ID and action/outcome. Free-text reasons and notification notes are not copied into audit details to reduce accidental disclosure; the request record retains the justification.
- The target's old challenges and sessions are revoked in the same database transaction as the factor reset and audit event.

## Verification added

- API tests cover three-person separation, self-target/self-approval/target-approval denial, duplicate and expired requests, wrong-password handling, target token/challenge revocation, recovery-code deletion/consumption, re-enrollment requirement, and manual notification attestation.
- `backend/scripts/verify_mfa_admin_recovery_guards.py` exercises the PostgreSQL trigger state machine, identity immutability, notification attestation, and DELETE/TRUNCATE protection.
- CI runs this verifier after the empty-database Alembic migration and drift check.

**Current CI:** Exact-head CI for PR #49 is pending. A previous run exposed malformed dollar-quoting in the PostgreSQL trigger migration; it was corrected to named `$mfa$` delimiters and must pass on the new head. Do not treat an earlier CI run as evidence for the current head.

## Explicitly not complete

- No automatic SMS, email, push or WhatsApp delivery is configured. `manual_required` means a person must use an approved channel and record the result; it is not proof of delivery.
- Shared Valkey per-account/per-endpoint rate limits for all MFA actions are not implemented. The persistent database lockout is not a substitute for distributed edge limits.
- First-administrator break-glass remains an offline dual-custodian procedure; no permanent bypass API exists.
- No supervised three-person recovery drill, multi-worker production rehearsal, or institutional sign-off has been completed.
- No production credentials, live user MFA factors or patient/specimen data were used.

## Release gates

1. Exact-head CI green, including PostgreSQL migration, drift check, trigger verifier, backend tests, lint/security scans, frontend and container checks.
2. Independent security review of the state machine, lock ordering, token revocation and audit evidence.
3. Implement shared Valkey MFA action limits and monitor lockouts/abuse.
4. Define and approve the target-notification channel, delivery ownership and evidence-retention policy.
5. Conduct a supervised recovery drill with three distinct synthetic administrators and verify re-enrollment and session revocation.
6. Validate backup/restore and key escrow before any production use.

Until all gates are closed, this implementation remains a Draft development change and must not be used to reset MFA for real institutional accounts.
