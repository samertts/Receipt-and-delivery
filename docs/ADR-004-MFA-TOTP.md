# ADR-004: Multi-Factor Authentication for BLS-Track

- Status: Proposed for implementation
- Date: 2026-12-24
- Scope: Web/API authentication for BLS-Track
- Decision owner: Health Directorate system owner

## Context

BLS-Track handles staff accounts and specimen custody events. Password-only authentication is insufficient for privileged accounts. The current flow uses username/password and HttpOnly cookies or bearer tokens. No verified TOTP enrollment or challenge flow exists in the current branch.

This ADR defines the implementation contract. It does not claim MFA is implemented or production-approved.

## Decision

### Initial factor: TOTP (RFC 6238)

- Use a maintained, pinned TOTP library; 30-second period, 6 digits, and a narrow clock-skew window (current step ±1).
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
- Successful password verification creates a short-lived, single-use MFA challenge bound to the user and login attempt; it grants access only to the MFA verification endpoint.
- Challenge lifetime: 5 minutes; store only a hash; enforce strict attempt limits; no privilege claims usable by normal APIs.
- Successful TOTP verification consumes the challenge atomically and only then issues normal session tokens/cookies.
- Refresh must not bypass MFA; refresh tokens are issued only after successful MFA.
- Never trust client-supplied role, organization, MFA state, or challenge identity.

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

- Rate-limit enrollment, verification, recovery, and reset endpoints using the shared Valkey limiter; fail closed when unavailable in production.
- Track last accepted TOTP time-step per user and reject reuse to prevent replay.
- Audit enrollment, MFA login outcomes, recovery-code consumption, factor reset, and session revocation.
- Audit metadata must exclude OTP values, recovery codes, provisioning URIs, secrets, and raw challenge tokens.
- Return generic login errors that do not reveal whether a username exists or whether MFA is enabled.
- Apply CSRF protection to browser-cookie state-changing endpoints.

### Proposed data model

- users.mfa_enabled (boolean, default false)
- users.mfa_secret_ciphertext (nullable ciphertext; never plaintext)
- users.mfa_last_accepted_step (nullable integer)
- mfa_enrollment_challenges (user, hashed challenge, encrypted pending secret, expiry, consumed_at, created_at)
- mfa_login_challenges (user, hashed challenge, expiry, attempts, consumed_at, created_at)
- mfa_recovery_codes (user, password hash, consumed_at, created_at)

Use foreign keys, indexes on lookup/expiry columns, bounded retention/cleanup, and transactional single-use enforcement. Prefer separate tables over JSON blobs.

## Proposed API contract

- POST /api/v1/auth/mfa/enrollment — start enrollment; authenticated; recent password verification.
- POST /api/v1/auth/mfa/enrollment/confirm — confirm TOTP; consumes enrollment challenge.
- POST /api/v1/auth/mfa/verify — complete login MFA challenge and issue session.
- POST /api/v1/auth/mfa/recovery — consume one recovery code to complete login.
- POST /api/v1/auth/mfa/disable — self-service disable only after password and current factor; policy may forbid self-disable.
- POST /api/v1/users/{id}/mfa/reset — privileged audited reset with reason and re-authentication.
- GET /api/v1/auth/mfa/status — return enabled/enrollment-required state only; never return secrets or codes.

Routes and schemas must follow the existing router prefix and must not leak normal access tokens before MFA completion.

## Session revocation

MFA enrollment, factor reset, password reset, account disablement, and recovery must revoke all active sessions. The current token blacklist is token-specific. Introduce a user token_version embedded in JWT claims and checked on every authenticated request, or a dedicated server-side session registry. Select one approach and test revocation across all workers. Cookie deletion alone is insufficient.

## Required tests before merge

- Migration upgrade from empty database and previous schema; document downgrade policy.
- Encryption/decryption, tamper detection, production key-missing startup failure, and key rotation/recovery procedure.
- Enrollment expiry, single-use, wrong code, clock skew, and no secret leakage in API/logs.
- Login issues no normal tokens before MFA; refresh cannot bypass; challenge replay rejected.
- TOTP time-step replay rejected across concurrent workers.
- Recovery codes are hashed, single-use, and atomically consumed.
- Admin/supervisor enforcement covers every protected API route, not only frontend navigation.
- Reset requires permission, re-authentication, reason, audit, and session revocation.
- Rate limiting works across API replicas and fails closed on Valkey outage.
- CSRF, CORS, cookie flags, and bearer-client behavior remain correct.
- Existing non-MFA users can sign in during staged rollout; privileged users cannot bypass required enrollment.
- Tests use synthetic accounts only; never real credentials, patient data, or specimen identifiers.

## Rollout

1. Implement schema and crypto primitives behind a feature flag; test with synthetic data.
2. Implement enrollment and login challenge endpoints, then UI.
3. Enforce MFA for admin/supervisor in staging and conduct recovery drills.
4. Obtain security-owner approval and train institutional administrators.
5. Enable only after backup/restore rehearsal and documented recovery ownership.
6. Remove the time-limited bootstrap mechanism after first admin enrollment.

## Explicit non-goals

- No SMS/email delivery is authorized or assumed.
- This ADR does not claim WebAuthn/passkeys support.
- This ADR does not authorize production deployment, live-data migration, or a permanent MFA bypass.
- TOTP alone is not phishing-resistant; evaluate WebAuthn/passkeys later.
