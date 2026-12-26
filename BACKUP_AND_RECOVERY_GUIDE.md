# Backup and Recovery Guide

## Overview

The sections below describe the legacy desktop SQLite backup workflow only. They do not represent an implemented BLS-Track PostgreSQL backup service. The BLS production profile currently has no provisioned backup agent, WAL archive, replication, second-site recovery, or proven restore process. Do not treat this guide as evidence of production backup readiness.

## Desktop Application Backups

### Location

Backups are stored in:
- Windows: `%LOCALAPPDATA%/LabReceiptSystem/database/backups/`
- Linux: `~/Documents/LabReceiptSystem/database/backups/`

### Creating Backups

#### Manual Backup

1. Navigate to Backup page
2. Click "Create Backup"
3. Backup file is created with timestamp

#### Automated Backup

Enable in Settings:
1. Go to Settings page
2. Set `backup.auto_enabled` to `true`
3. Configure `backup.path` for custom location
4. Set `backup.retention_max` for maximum backups

### Backup Format

Backups are SQLite database files with naming format:
```
backup_YYYYMMDD_HHMMSS.db
```

### Verifying Backups

1. Navigate to Backup page
2. Click "Verify" on a backup
3. System checks:
   - File integrity (SQLite PRAGMA integrity_check)
   - WAL mode status
   - Table existence
   - Index existence

### Restoring Backups

1. Navigate to Backup page
2. Click "Restore" on desired backup
3. Confirm restoration
4. Application restarts with restored data

**Warning:** Restoration replaces the current database entirely.

## Web Backend Backups

### PostgreSQL Backup

```bash
# Create backup
pg_dump -U lab_user -d lab_txn > backup_$(date +%Y%m%d).sql

# Restore backup
psql -U lab_user -d lab_txn < backup_YYYYMMDD.sql
```

### Docker Backup

```bash
# Backup volume
docker run --rm -v pgdata:/data -v $(pwd):/backup alpine \
  tar czf /backup/pgdata_backup_$(date +%Y%m%d).tar.gz -C /data .

# Restore volume
docker run --rm -v pgdata:/data -v $(pwd):/backup alpine \
  tar xzf /backup/pgdata_backup_YYYYMMDD.tar.gz -C /data
```

## Recovery Procedures

### Database Corruption

1. Run startup diagnostics (automatic)
2. If corruption detected:
   a. Navigate to Backup page
   b. Find most recent valid backup
   c. Click "Restore"
   d. Verify data integrity

### Accidental Data Loss

1. Stop the application immediately
2. Locate backup before the loss
3. Restore from backup
4. Verify data
5. Re-enter any lost transactions

### System Failure

1. Reinstall application if needed
2. Copy backup file to backup directory
3. Restore from backup
4. Verify all data

## Backup Retention Policy

### Default Settings

| Setting | Value |
|---------|-------|
| Auto-backup | Disabled |
| Retention max | 30 backups |
| Backup path | Default storage |

### Recommended Settings

| Environment | Retention | Frequency |
|-------------|-----------|-----------|
| Development | 7 days | Daily |
| Staging | 14 days | Daily |
| Production | 30 days | Daily |

## Monitoring Backup Health

### Dashboard Indicators

- Green: All backups valid
- Yellow: Some backups invalid
- Red: No backups or all invalid

### Manual Verification

```python
from lab_system.app.services.recovery_service import verify_backup, list_backups

# List all backups
backups = list_backups()

# Verify each
for b in backups:
    result = verify_backup(b["path"])
    print(f"{b['path']}: {'Valid' if result['valid'] else 'Invalid'}")
```

## Best Practices

1. **Regular Backups:** Enable automated backups
2. **Verify Backups:** Regularly verify backup integrity
3. **Offsite Storage:** Copy backups to external storage
4. **Test Restoration:** Periodically test backup restoration
5. **Monitor Retention:** Ensure old backups are cleaned up
6. **Document Procedures:** Keep recovery procedures documented

## Troubleshooting

### Backup Creation Fails

1. Check disk space
2. Verify write permissions
3. Check database is not locked

### Restore Fails

1. Verify backup file integrity
2. Check disk space
3. Ensure no other process is using the database
4. Check file permissions

### Backup Verification Fails

1. Check SQLite version compatibility
2. Verify backup file is not corrupted
3. Check for incomplete backups


## PostgreSQL production backup and disaster recovery

The SQLite backup instructions above apply only to the legacy desktop application. They are not a production backup plan for BLS-Track.

### Minimum PostgreSQL protection

- Use PostgreSQL physical base backups plus continuous WAL archiving for point-in-time recovery (PITR); a daily logical dump alone cannot meet a short, tightly controlled RPO.
- Use a maintained tool such as pgBackRest or an equivalently reviewed backup system. Store encrypted backups and WAL archives in a separate Iraqi-controlled site or approved storage account, not on the same disk or Docker host as the primary.
- Also take periodic logical dumps (`pg_dump -Fc`) for portability and selective recovery.
- Protect credentials and encryption keys outside the repository and outside the backup bucket.
- Monitor backup completion, archive continuity, storage capacity, and replication lag.
- Retain at least one immutable/offline recovery copy to reduce ransomware and administrator-error risk.

### MFA encryption key protection and recovery

- `MFA_ENCRYPTION_KEY` is a separate 256-bit Base64 key used to decrypt enrolled TOTP secrets. It is not part of the PostgreSQL backup and must never be committed to Git or stored in the database.
- Store it in the deployment secret manager and maintain a separately controlled, encrypted recovery copy under dual custody. The primary and standby BLS-Track sites must receive the same approved key through the secret-management process before failover.
- Include a key-retrieval check in every disaster-recovery rehearsal. A database restore without the matching MFA key restores encrypted values but cannot restore users' TOTP access.
- Do not rotate or replace the key by simply changing the environment variable: that makes existing MFA secrets undecryptable. Key rotation requires a reviewed re-encryption migration with the old and new keys available in a controlled window, followed by verification and secure retirement of the old key.
- Loss of the key requires a controlled MFA reset/re-enrollment process. Do not bypass MFA or invent a universal recovery credential.

### Restore verification

A backup is not accepted merely because the command succeeded. On a clean isolated recovery host:

1. Restore the base backup and required WAL to a new data directory.
2. Start PostgreSQL without network exposure to production clients.
3. Verify the target recovery timestamp and database consistency.
4. Run Alembic current/check and BLS-Track integrity checks.
5. Verify specimen counts, shipment counts, custody event hash chains, foreign keys, and selected anonymized end-to-end specimen journeys.
6. Record restore duration, recovered timestamp, missing-WAL gaps, and RPO/RTO results.
7. Destroy or securely sanitize the temporary recovery environment after approval.

### Proposed operational objectives

- RPO: TBD; requires a written service-owner target and witnessed measurement of WAL archive/replay lag.
- RTO: TBD; no numerical target is approved. The previous 60-minute and 2-hour examples are superseded until one target is approved and measured.
- Restore test: monthly; failover drill: quarterly.
- Set replication-lag alerts from the approved RPO and measured standby replay behavior; a 24-hour backup-age alert is a proposed ceiling pending owner approval.

No numerical RPO/RTO is currently approved. A standby replica is not a substitute for independent backups. Never restore over the only production copy as a test.


### Controlled MFA encryption-key rotation

The backend supports one active MFA_ENCRYPTION_KEY and up to two temporary previous keys in the comma-separated MFA_ENCRYPTION_KEY_PREVIOUS setting. New TOTP secrets are always encrypted with the active key; decryption tries the active key and then the bounded previous-key ring.

Perform rotation only in a planned maintenance window with a verified database backup and independently escrowed copies of both keys:

1. Deploy the key-ring-capable application to every API instance while retaining the current key as active and leaving the previous-key setting empty. Confirm all instances run the same compatible release.
2. Provision a new independent 32-byte Base64 key as MFA_ENCRYPTION_KEY; move the old active key into MFA_ENCRYPTION_KEY_PREVIOUS on every API and migration container. Restart/roll all instances and verify readiness before proceeding.
3. Run a read-only verification first: python -m scripts.rotate_mfa_encryption_key. It must decrypt every stored TOTP secret successfully, including incomplete pending enrollments. Do not proceed if it exits non-zero.
4. Apply re-encryption once: python -m scripts.rotate_mfa_encryption_key --apply. The operation locks the selected credential rows only during apply, commits all re-encryption in one database transaction, and writes an audit event. A failure rolls back the re-encryption transaction.
5. Run the command again without --apply to verify all records remain decryptable. Then remove the old key from MFA_ENCRYPTION_KEY_PREVIOUS, restart every instance, and verify TOTP login for controlled test accounts.
6. Retain the old key only in the approved encrypted recovery escrow for the organization's recovery-retention period; do not leave it in runtime environment after successful verification. Destroy it only after the data owner approves and the recovery backup retention window has elapsed.

Do not run the rotation command concurrently from multiple operators. It locks enabled MFA credential rows for the transaction; schedule a maintenance window and monitor database lock duration. New enrollment during the rotation is blocked on the affected credential row and will use the new active key after the lock is released. Keep a tested backup of the pre-rotation database and old key until post-rotation validation is accepted.
