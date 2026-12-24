# ADR-004: Multi-Factor Authentication for BLS-Track

- Status: Implementation in progress; production acceptance pending
- Date: 2026-12-24
- Scope: Web/API authentication for BLS-Track
- Decision owner: Health Directorate system owner

## Context

BLS-Track handles staff accounts and specimen custody events. Password-only authentication is insufficient for privileged accounts. The current flow uses username/password and HttpOnly cookies or bearer tokens. The development branch now contains TOTP cryptographic primitives, persistent MFA records, enrollment and login challenge APIs, one-time recovery codes, and initial UI integration. These changes remain subject to CI, security review, operational acceptance, and production rollout gates.

This ADR records the target contract and the actual implementation state. A backend implementation exists on the isolated development branch; MFA is not yet production-approved.

## Decision

### Initial factor: TOTP (RFC 6238)

- TOTP is implemented directly against RFC 6238 using HMAC-SHA1, 30-second period, 6 digits, and current step ±1; tests include the RFC test vector.
- Generate at least 160 bits of cryptographically random per-user secret.
- Encrypt secrets at rest using authenticated encryption (AES-256-GCM or an equivalently reviewed AEAD construction).
- The dedicated MFA_ENCRYPTION_KEY must come from the deployment secret manager. Never commit it, store it in the database, or derive it from JWT SECRET_KEY.
- Production startup must fail closed if the encryption key is missing, malformed, or cannot decrypt an enrolled secret.
- Never log, return, or persist plaintext secrets beyond the one-time enrollment response.

### Enrollment lifecycle

1. Authenticated user requests enrollment; server creates a short-lived pending challenge and encrypted pending secret.
2. Server returns the provisioning URI/QR payload once over the authenticated TLS session.
3. User submits a valid TOTP code. Server verifies it and only then marks MFA enabled.
4. Enrollment challenges expire after 10 minutes, are single-use, and are invalidated on password reset, account disablement, or replacement enrollment.
5. Re-enrollment requires recent password verification and, when already enrolled, a valid existing factor or audited recovery.

### Login and token issuance

- Password verification alone must not issue normal access/refresh tokens for an MFA-enabled account.
- Successful password verification creates a hashed, five-minute, single-use MFA challenge bound to the user and current token_version; it grants access only to the MFA verification endpoint.
- Challenge lifetime: 5 minutes; store only a hash; enforce strict attempt limits; no privilege claims usable by normal APIs.
- Successful TOTP verification consumes the challenge atomically and only then issues normal session tokens/cookies.
- Refresh must not bypass MFA; refresh tokens are issued only after successful MFA.
- Never trust client-supplied role, organization, MFA state, or challenge identity.

### Controlled administrative MFA recovery (required before production)

Administrative reset is a two-person workflow, not a direct reset endpoint:

1. An authenticated administrator with MFA enabled requests recovery for a different target account. Require recent password re-authentication and a fresh TOTP or unused recovery code, a mandatory reason, and a ticket/incident reference where available.
2. Persist a pending request with requester, target, reason, created/expiry timestamps and immutable request ID. Expire it after 30 minutes; do not expose the target's secret, recovery-code state or challenge material.
3. A second, distinct administrator with MFA enabled and recent re-authentication reviews and approves or rejects the request. The requester, target user, and approver must all be distinct. Self-approval and approval by the target account are forbidden.
4. Approval atomically disables and clears the target's old TOTP factor, pending enrollment secret and all unused recovery codes; consumes outstanding MFA challenges; increments `token_version`; and records the approval/execution audit event. The target must enroll a new factor before accessing privileged operations.
5. Notify the target through an approved channel and record delivery outcome. Do not send recovery codes or provisioning secrets to administrators.
6. Both request and approval are append-only audited with actor IDs, target ID, reason, request ID, timestamps, client address and outcome. Never log OTP values, recovery codes, provisioning URIs, encrypted/plain secrets or raw challenge tokens.

A break-glass exception must be a separate offline, sealed, dual-custodian process with a short expiry, incident declaration and mandatory retrospective review. It must not become a permanent API bypass or shared credential.

### Recovery and backup codes

- Generate 10 one-time recovery codes using a cryptographically secure random source.
- Display codes only once; store only a slow password hash of each code.
- Each code is single-use and consumed atomically.
- Administrative MFA reset requires a distinct high-privilege permission, recent re-authentication, mandatory reason, and immutable audit event.
- Recovery/reset invalidates existing sessions and outstanding challenges.
- Do not assume SMS/email is configured or free.

### Privileged-account policy

- admin and supervisor accounts must complete MFA enrollment before accessing operational endpoints.
- Provide a controlled bootstrap path for the first administrator: time-limited, explicitly enabled by deployment configuration, restricted to a trusted management network, and disabled immediately after enrollment.
- No universal bypass, shared recovery code, or permanent break-glass password.
- Other roles may be included in a later enforcement phase; backend policy must support global enforcement.

### Abuse controls and audit

- Login challenges are limited to five attempts; enrollment verification is limited to five failures followed by a 15-minute lockout. Shared per-account/per-endpoint Valkey limits for all MFA actions remain required.
- Track last accepted TOTP time-step per user and reject reuse to prevent replay.
- Audit enrollment, MFA login outcomes, recovery-code consumption, factor reset, and session revocation.
- Audit metadata must exclude OTP values, recovery codes, provisioning URIs, secrets, and raw challenge tokens.
- Return generic login errors that do not reveal whether a username exists or whether MFA is enabled.
- Apply CSRF protection to browser-cookie state-changing endpoints.

### Proposed data model

- user_mfa (one row per user: encrypted secret, enabled flag, last accepted TOTP step, enrollment attempt/lockout state)
- mfa_challenges (user, hashed login challenge, expiry, attempts, consumed_at, token_version)
- mfa_recovery_codes (user, password hash, used_at, created_at)
- mfa_admin_recovery_requests (requester, target, independent approver, reason, ticket reference, status, 30-minute expiry, decision, and manual notification outcome)

Use foreign keys, indexes on lookup/expiry columns, bounded retention/cleanup, and transactional single-use enforcement. Prefer separate tables over JSON blobs.

## Implemented API contract (development branch)

- POST /api/v1/auth/mfa/enroll/start — authenticated and requires current_password reauthentication; returns one-time provisioning URI, QR image, and manual secret.
- POST /api/v1/auth/mfa/enroll/verify — confirm TOTP and issue one-time recovery codes.
- POST /api/v1/auth/mfa/verify-login — complete login MFA challenge and issue session.
- GET /api/v1/auth/mfa/status — return enabled/required state only.
- POST /api/v1/auth/mfa/admin-recovery/requests — create a 30-minute pending recovery request after password plus TOTP/recovery-code re-authentication.
- GET /api/v1/auth/mfa/admin-recovery/requests — list bounded request metadata for MFA-enabled system administrators.
- POST /api/v1/auth/mfa/admin-recovery/requests/{id}/approve — independent administrator approval; clears the target factor/recovery codes, consumes outstanding challenges and increments token_version atomically.
- POST /api/v1/auth/mfa/admin-recovery/requests/{id}/reject — independent rejection with a mandatory reason.
- POST /api/v1/auth/mfa/admin-recovery/requests/{id}/notification-outcome — records a manually completed target notification as delivered or failed; automatic SMS/email/push delivery is not configured.

The two-person workflow is implemented on the isolated branch `security/mfa-admin-recovery-2026-12`; exact-head CI, security review and operational acceptance are pending. MFA disable/re-enrollment remains controlled by the target's own enrollment flow.

Routes and schemas must follow the existing router prefix and must not leak normal access tokens before MFA completion.

## Session revocation

MFA enrollment, factor reset, password reset, account disablement, and recovery must revoke all active sessions. The development branch implements a monotonically increasing user token_version embedded in access and refresh JWTs and checked on authenticated requests and refresh. Password changes, MFA enrollment, recovery-code rotation and security-sensitive account changes increment the version. The token blacklist remains for explicit token revocation. Exact-head multi-worker tests and production acceptance remain required; cookie deletion alone is insufficient.

## Required tests before merge

- Migration upgrade from empty database and previous schema; document downgrade policy.
- Encryption/decryption, tamper detection, production key-missing startup failure, and key rotation/recovery procedure.
- Enrollment expiry, single-use, wrong code, clock skew, and no secret leakage in API/logs.
- Login issues no normal tokens before MFA; refresh cannot bypass; challenge replay rejected.
- TOTP time-step replay rejected across concurrent workers.
- Recovery codes are hashed, single-use, and atomically consumed.
- Admin/supervisor enforcement covers every protected API route, not only frontend navigation.
- Administrative recovery requires three distinct identities (requester, target and approver), active admin accounts, recent password plus fresh TOTP/unused recovery-code verification, 30-minute expiry, immutable audit, and target session/challenge revocation.
- PostgreSQL guards make request identity/justification immutable, constrain legal status and notification transitions, and reject request DELETE/TRUNCATE.
- Requester self-approval, target approval, duplicate pending requests, expired requests and replayed factors are rejected.
- Notification remains manual; the system must not report delivery until a separately authenticated administrator records an outcome.
- Rate limiting works across API replicas and fails closed on Valkey outage.
- CSRF, CORS, cookie flags, and bearer-client behavior remain correct.
- Existing non-MFA users can sign in during staged rollout; privileged users cannot bypass required enrollment.
- Tests use synthetic accounts only; never real credentials, patient data, or specimen identifiers.

## Rollout

1. Validate the implemented schema and crypto primitives with exact-head CI and synthetic PostgreSQL data.
2. Validate the implemented enrollment/login challenge endpoints and UI, including multi-worker replay and recovery behavior.
3. Enforce MFA for admin/supervisor in staging and conduct recovery drills, including two-person reset and manual target-notification recording.
4. Obtain security-owner approval and train institutional administrators.
5. Enable only after backup/restore rehearsal and documented recovery ownership.
6. Remove the time-limited bootstrap mechanism after first admin enrollment.

## Explicit non-goals

- No SMS/email delivery is authorized or assumed.
- This ADR does not claim WebAuthn/passkeys support.
- This ADR does not authorize production deployment, live-data migration, or a permanent MFA bypass.
- TOTP alone is not phishing-resistant; evaluate WebAuthn/passkeys later.

## Current implementation status (development branches only)

Implemented:
- AES-256-GCM secret encryption with a dedicated Base64 32-byte MFA_ENCRYPTION_KEY; production/staging configuration rejects a missing or malformed key.
- Bounded decryption-only key ring (active key plus up to two previous keys), with new encryptions always using the active key and an explicit dry-run/apply re-encryption utility.
- RFC 6238 TOTP verification, 160-bit secret generation, and RFC test-vector coverage.
- Persistent MFA credential, login-challenge, and recovery-code tables with a forward-only Alembic migration.
- Five-minute hashed login challenges, five-attempt limit, token_version binding, single-use TOTP step enforcement, and one-time hashed recovery codes.
- Authenticated enrollment API requiring current-password re-authentication, locally generated QR code, bilingual login challenge UI, and profile enrollment workflow.
- Recovery-code rotation requires current password plus an unused TOTP step or recovery code; prior codes are replaced atomically, sessions are revoked, and fresh session tokens are issued.
- Pending enrollment secrets expire after 10 minutes and are cleared when expired or successfully activated.
- Persistent per-account MFA login cooldown after repeated failed factors, plus audit events for failed MFA verification and enrollment initiation.
- MFA enforcement for administrator/supervisor protected operations in production/staging.

Not yet implemented / not accepted:
- MFA-specific distributed Valkey rate limits, challenge cleanup/retention, and operational monitoring; current per-account cooldown is persistent but not a substitute for distributed edge limits.
- Exact-head CI and independent security review for the new two-person administrative recovery implementation.
- Automatic target notification integration; current workflow explicitly records `manual_required` until an approved channel is configured and verified.
- Dedicated bootstrap process for the first administrator.
- Execute and rehearse the key-rotation procedure against a sanitized PostgreSQL copy; full security review, multi-worker concurrency tests on PostgreSQL, backup/restore validation, and field acceptance.
- UI modernization branch parity and deployment verification remain to be completed.

The above implementation is not a production authorization. Keep PR #38 and PR #49 in Draft until all required CI, independent review and operational recovery gates pass.
