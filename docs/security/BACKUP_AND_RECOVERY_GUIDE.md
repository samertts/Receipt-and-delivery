# BLS-Track Backup, Recovery and Disaster-Recovery Runbook

**Status:** Operational design and acceptance checklist only. This document does not install, enable, or prove a backup service.
**Applies to:** BLS-Track PostgreSQL data, WAL, uploaded attachments, configuration metadata and encryption-key recovery.
**Authority:** The Iraqi Ministry of Health / Directorate service owner must approve custodians, retention, RPO/RTO and the secondary-site location before production.

## 1. Recovery objectives

| Objective | Initial target | Evidence required |
|---|---:|---|
| RPO after declared site disaster | **TBD — requires service-owner approval** | Measured WAL replay/archive lag during a witnessed exercise |
| RTO for central-site failover | **TBD — no numerical target approved; previous 60-minute and 2-hour proposals superseded** | Timed fencing, promotion, application validation and service restoration |
| Full backup freshness | 24 hours maximum | Monitored successful base backup |
| WAL archive | Continuous | No unarchived WAL gap; alert on archive failure and lag |
| Restore exercise | Monthly | Isolated restore report with database and attachment checks |
| DR exercise | Quarterly | Signed exercise report, observed RPO/RTO and corrective actions |

The RPO/RTO values are intentionally unapproved. The previous 60-minute and 2-hour examples are superseded and must not be treated as commitments. The Iraqi service owner must approve one target only after site/network/storage capacity is measured and a witnessed recovery drill demonstrates it. No numerical RPO/RTO is a guarantee until signed and demonstrated.

## 2. Required architecture

1. Primary PostgreSQL instance at the approved Iraqi primary site.
2. Separate recovery site with a dedicated PostgreSQL standby and independent storage/power/network.
3. Encrypted base backups and continuous WAL archives copied to the recovery site or approved immutable repository.
4. Attachments and other file objects backed up consistently with database metadata. Use a versioned/snapshot-capable storage method; a database backup alone is incomplete.
5. Backup credentials separate from application runtime credentials. The application role must not be able to delete or overwrite backup repositories.
6. Encryption keys escrowed separately from backup data under dual custody. Never store the only decryption key beside the encrypted backup.
7. Immutable/offline recovery copy protected from primary-site administrator and ransomware credentials.

Use an approved PostgreSQL physical backup/PITR tool (for example, pgBackRest or an equivalent reviewed solution) for base backups and WAL archiving. Logical `pg_dump` exports may supplement portability but do not replace physical PITR and WAL continuity for the site-recovery objective.

## 3. Provisioning gates

Do not enable backup automation until all gates pass:

- [ ] Primary and secondary site owners and named custodians approved.
- [ ] Private network/VPN path, firewall rules and TLS identity verified.
- [ ] Dedicated least-privilege backup and replication roles created; no application superuser credentials.
- [ ] Repository encryption enabled and keys escrowed outside the repository.
- [ ] Immutable retention policy and deletion protection tested.
- [ ] PostgreSQL base backup and WAL archive succeed from a clean staging environment.
- [ ] Attachment/object backup and database snapshot consistency are demonstrated.
- [ ] Monitoring covers last successful backup, WAL archive lag, replica replay lag, repository capacity and failed jobs.
- [ ] Isolated restore and application validation pass.
- [ ] Service owner signs RPO/RTO acceptance and recovery ownership.

Keep `AUTO_BACKUP_ENABLED=false` until the actual backup agent is deployed, configured and restore-tested. Do not enable it merely to make a health check pass.

## 4. Backup policy

- Take an initial full base backup, then use the approved full/differential/incremental schedule based on measured database growth and backup windows.
- Archive WAL continuously and alert immediately on archive failure or growing lag.
- Keep at least 30 daily recovery points and 12 monthly recovery points, subject to the approved Iraqi records-retention schedule.
- Keep a second immutable/offline copy at a separate site.
- Back up attachment/object storage and relevant non-secret configuration; never back up live secrets into an unprotected archive.
- Record backup ID, start/end time, database timeline/LSN, repository, checksums, encryption-key identifier/fingerprint, and operator.
- Run a checksum/manifest verification after each backup. A successful command exit alone is not proof of recoverability.

## 5. Controlled restore test

1. Open a change record and select an isolated restore host/network with no route to production writes.
2. Verify backup manifest, checksums, WAL continuity and key escrow access using two authorized custodians.
3. Restore to a new isolated PostgreSQL data directory. Never overwrite the production data directory during a drill.
4. Replay WAL to the requested recovery point and record the recovered timeline/LSN and observed data-loss window.
5. Restore attachment/object data to an isolated location and verify referenced object counts and hashes.
6. Run schema/migration checks, database integrity checks, role/privilege checks and application smoke tests.
7. Verify sample registration, barcode lookup, shipment dispatch/receipt, custody event immutability, report scope and attachment access.
8. Record elapsed time, RPO, RTO components, missing objects, errors and remediation owner.
9. Destroy the isolated test environment securely after evidence is retained under the approved records policy.

## 6. Site-disaster failover (manual; no automatic promotion)

1. Declare the incident and obtain the designated service owner's authorization.
2. Fence the primary: stop application writers and prevent the former primary from accepting writes. Confirm fencing independently.
3. Confirm standby health, last replayed WAL position, archive completeness and measured RPO.
4. If the RPO cannot be met, record explicit incident authorization for the actual recovery point; never conceal the gap.
5. Promote exactly one standby using the approved PostgreSQL procedure.
6. Apply only approved pending migrations after validating schema compatibility and backup availability.
7. Start the application against the promoted database with production secrets and the correct runtime role.
8. Validate authentication/MFA, organization isolation, specimen registration, custody append-only enforcement, shipment receipt, reports, attachments, monitoring and audit.
9. Switch the approved API ingress only after application and data validation.
10. Keep the former primary fenced. Rebuild it as a replica after root-cause review; never allow two writable primaries.
11. Record total elapsed time, data loss (if any), RPO/RTO, operator actions and approvals.

A DNS, Cloudflare or Tunnel route switch is not database fencing and is not a failover procedure.

## 7. Key and secret recovery

- Store PostgreSQL backup encryption keys, MFA encryption keys, Tunnel credentials and application secrets in an approved secret manager or protected offline escrow with separate access controls.
- Maintain at least two authorized custodians for key recovery. Test key retrieval without exposing key material in logs or tickets.
- Record key identifiers and fingerprints only; never record secret values.
- Test restoration with the currently approved keys before rotating or retiring old keys.
- If a required key is lost, treat the affected backup as unrecoverable; do not claim successful recovery based on encrypted files alone.

## 8. Monitoring and incident thresholds

At minimum alert on:
- No successful base backup within 24 hours.
- WAL archive failure or archive/replay lag threatening the approved RPO.
- Standby replication disconnected or replay lag exceeds the approved operational threshold.
- Repository capacity below 30 days of forecast retention.
- Backup checksum/manifest verification failure.
- Restore drill overdue or failed.
- Unexpected deletion, retention-policy change, or backup credential use from an unapproved host.

## 9. Current implementation truth

At the current BLS development baseline:
- Production Compose sets `AUTO_BACKUP_ENABLED=false`.
- No backup agent, scheduled pgBackRest service, continuous WAL archive target, secondary-site replication, immutable repository or verified restore drill is proven by this repository.
- PostgreSQL configuration has `wal_level=replica`, but this alone does not configure replication or backup.
- RPO/RTO values are not approved and must not be treated as service commitments.

Therefore BLS-Track is **not DR-certified** and must not receive live health data on the assumption that backup or failover is operational. Production acceptance requires evidence from the actual Iraqi hosting environment.
