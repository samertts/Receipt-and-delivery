# BLS-Track Institutional Onboarding and Expansion

Status: implementation guide and roadmap for the BLS-Track feature branch. This document does not certify production readiness.

## 1. Deployment model

BLS-Track should be operated as one centrally governed, multi-institution platform, not as a separate software fork for every health center. Institutions are represented as nodes in a parent-child organization tree. The same application, API, specimen model, form catalog and audit rules are reused across participating facilities.

A typical Iraqi health-sector hierarchy can be represented as:

- Ministry / national laboratory authority
- Health directorate or governorate-level organization
- Department, sector or specialist laboratory
- Primary health center, hospital laboratory or public health laboratory
- A further child unit only when the operating model requires it

The hierarchy is configurable; it must not be hard-coded to one governorate or one institution.

Each staff account is linked to one active organization. Access to specimens, shipments, reports, forms and users is enforced by the backend using that organization scope and its permitted descendants. The frontend only reflects those permissions; it is not the security boundary.

## 2. Roles and delegated administration

| Role | Intended responsibility | Boundary |
|---|---|---|
| System administrator | National/platform configuration, root organizations, all organizations and system administrators | Very small, named, audited group |
| Supervisor | Manage facilities and staff accounts within the supervisor's assigned organization subtree | Can create or manage employee and auditor accounts only; cannot create system administrators or supervisors, promote users to elevated roles, manage accounts outside scope, or reset passwords through an unverified shortcut |
| User | Receive, register, prepare, dispatch or receive samples according to assigned permissions | Own assigned organization |
| Auditor | Read and inspect permitted records and audit evidence | Read-only operational scope |

The feature branch now allows supervisors to administer user and auditor accounts inside their subtree. Server-side checks enforce the same boundary for list, create, update and deactivation operations. Supervisor role elevation and out-of-scope account changes are denied. These controls are subject to the latest CI results and security review.

## 3. Current onboarding workflow

The current application supports the following controlled workflow:

1. A system administrator creates the root organization and required child organizations, or verifies that those organizations already exist.
2. The administrator creates a named supervisor account and links it to the appropriate directorate, sector or laboratory.
3. The supervisor signs in and creates employee or auditor accounts only for institutions inside the supervisor's organization subtree.
4. Each account is assigned to its actual workplace. An account without a valid organization is not accepted for ordinary non-administrator roles.
5. The employee signs in using the issued username and temporary password. Password changes are available from the profile page.
6. The facility performs a controlled test with synthetic specimens and barcode labels before any real operational records are entered.

Public self-registration is intentionally disabled. Uncontrolled signup is unsuitable for a health-sector chain-of-custody system. The person creating an account must be authorized and the account must be attached to a real institution.

### Existing implementation

- Organization management supports parent-child relationships and scoped access.
- Organization lookup supports server-side search by name or code and paginated results.
- User management supports server-side search, role/status filtering and pagination.
- A system administrator can create accounts and assign organizations.
- A supervisor can create employee and auditor accounts within the supervisor's subtree.
- Newly provisioned accounts are marked to require a password change at first login.
- Until the temporary password is changed, the backend denies permission-protected operational APIs; the profile and password-change endpoints remain available.
- After a successful password change, the mandatory flag is cleared and the application reloads the authenticated profile before allowing normal navigation.
- Login uses the existing backend authentication flow and browser session cookies.
- Role permissions are resolved by the backend; hiding a button in the UI does not grant or revoke server permission.
- Deactivation preserves user identity and historical custody/audit references.

### Implemented on the development branch (not production-certified)

- TOTP MFA enrollment and login challenge for privileged accounts, with AES-256-GCM encrypted secrets.
- One-time hashed recovery codes, replay prevention, bounded challenge attempts and persistent per-account cooldown.
- Session invalidation using the user's token-version after enrollment and security-sensitive account changes.
- MFA login challenge, recovery-code login and enrollment UI flows.

### Still not implemented or not accepted

- A time-limited invitation flow that lets a staff member activate an account without an administrator handing over a reusable temporary password.
- A formally verified password-recovery process.
- A controlled administrative MFA reset workflow with independent approval, reason capture and recovery ownership.
- A dedicated first-administrator bootstrap process.
- MFA-specific distributed rate limits, key rotation/recovery procedure and operational monitoring.
- A complete administrator interface for session/device revocation.
- Bulk import with preview, validation and rollback for large organization and staff directories.
- A one-screen institution activation wizard that validates local settings, printers, barcode formats and specimen workflows.
- Production infrastructure provisioning, second-site disaster recovery, clinical sign-off and field acceptance.

The MFA implementation is development-branch functionality only. Do not treat it as production authorization until exact-head CI, security review, restore/recovery drills and field acceptance pass.

Do not describe the current login page as open registration or the current setup as one-click production activation.

## 4. Planned low-friction institution activation

The next onboarding increment should be an **Institution Activation Wizard** with a dry-run-first workflow:

1. Select an existing parent organization or request creation of a new one.
2. Import or enter the facility name, code, type, governorate, parent, address and operational contact.
3. Validate duplicate codes, missing parents, inactive parents, hierarchy cycles and out-of-scope assignments before saving.
4. Preview the complete organization tree and the number of affected records.
5. Create or invite the institution supervisor with least-privilege permissions.
6. Configure specimen programs, approved form versions, barcode label layout, printers and receiving destinations.
7. Run a synthetic end-to-end specimen handover and verify both endpoints of each custody transition.
8. Activate the facility only after the authorized owner accepts the checklist.

For larger deployments, organization and staff import must be asynchronous, resumable and idempotent. The system must produce a row-level error report and must never silently skip or partially rewrite existing institutions.

## 5. Security and account lifecycle

Required controls before broad deployment:

- Enforce MFA for system administrators and supervisors; determine the policy for other roles by risk.
- Require a password change on first login and after a verified reset.
- Use short-lived, single-use invitation/activation tokens; store only token hashes and expire unused invitations.
- Rate-limit login, invitation and recovery endpoints across all API replicas.
- Audit account creation, role changes, organization changes, deactivation, reactivation, login failures and session revocation.
- Revoke sessions when an account is disabled, an elevated role changes, or a security incident is confirmed.
- Prohibit shared staff accounts. Every custody event must be attributed to one named person and institution.
- Keep all patient/specimen information out of CI and development fixtures; use synthetic test data.
- Do not send passwords, national identifiers or secret material through GitHub issues or ordinary email.

## 6. Scale and performance validation

The organization tree and account directory must use server-side filtering and pagination. The web client must not download the entire national directory to populate a select box.

Before national rollout, performance testing must cover at least:

- 27,000 organization nodes distributed across realistic parent-child depths.
- Large staff directories with organization-scoped searches and status/role filters.
- Concurrent specimen registration, barcode lookup, shipment dispatch and receipt operations.
- Simultaneous dashboards and reports without exposing cross-organization aggregates.
- Slow and intermittent links from health centers, reconnection and duplicate submissions.
- Database recovery, queue recovery, rate-limit continuity and failover between sites.

Record p50/p95/p99 latency, error rate, database query plans, connection saturation, CPU, memory, storage growth and synchronization backlog. Do not infer national scalability from a successful unit-test run.

## 7. Long-term platform services

The platform should grow through independently deployable modules using the same organization, identity, authorization and audit foundations:

- Specimen and shipment tracking, barcode/QR label management and chain-of-custody evidence.
- Versioned laboratory forms and independently approved clinical templates.
- Laboratory directory, staff registry and facility capability registry.
- Turnaround-time/SLA monitoring, overdue-sample alerts and escalation workflows.
- Equipment, analyzer and printer registry, with approved integrations.
- Data exchange through documented APIs and standards-based integration where approved.
- National and governorate-level operational analytics using appropriately aggregated data.
- Offline registration and, only after cryptographic custody design and field validation, offline handover/receipt.
- Training, support tickets, controlled notices and release management for participating institutions.

Modules must be optional by institution/program, permissioned on the server, auditable, and must not require a separate code fork for each governorate.

## 8. Release gates

Institutional activation in a test environment is not the same as production approval. Production use remains blocked until the release-blocking items in Issue #24 are evidenced, including current CI green on the final commit, MFA, legacy desktop credential containment, encryption decision, distributed rate limiting, approved backup/restore and secondary-site recovery, trusted proxy/network boundaries, approved PHC/NBS/DBS forms, and field acceptance.

No real patient or specimen records should be entered until the data owner approves the deployment and the responsible laboratory/public-health authority signs off the operational forms and procedures.
