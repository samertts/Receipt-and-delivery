# Administrative-order encryption at rest

## Security boundary

Administrative-order files are encrypted before they are written to the storage volume. The backend uses AES-256-GCM from the existing cryptography dependency.

- Each file gets a fresh random 96-bit nonce.
- The authenticated envelope begins with the BLSA magic/version header, key ID and nonce.
- Additional authenticated data binds the ciphertext to the immutable document ID, target type and target ID. Moving ciphertext between employees/organizations or changing the document identity makes decryption fail.
- The database stores the SHA-256 and byte size of the plaintext. Download decrypts the exact file bytes, verifies the GCM authentication tag, then verifies plaintext size and SHA-256 before returning the attachment.
- Storage files use a generated .enc name and private filesystem permissions. Plaintext is held in process memory only; no plaintext temporary file is created.
- Missing keys return HTTP 503. Modified, truncated or context-mismatched ciphertext returns HTTP 409. There is no plaintext fallback.

## Keyring configuration

Use a JSON object mapping stable key IDs to base64-encoded 32-byte keys:

```bash
openssl rand -base64 32
```

Example shape only — never use this placeholder as a real key:

```dotenv
ADMIN_ORDER_ENCRYPTION_KEYS='{"v1":"REPLACE_WITH_BASE64_32_BYTE_KEY"}'
ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID=v1
```

Production Compose requires both variables. Store the real keyring in Vault or an approved secret manager and inject it into the backend and one-shot migration process. Do not commit keys to Git, store them in the database, or put them in application logs.

## Key rotation

The envelope stores a key ID. The keyring can contain multiple keys:
- New uploads use ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID.
- Existing documents continue to decrypt with the key ID stored in their envelope.
- During rotation, add the new key to the keyring and switch the active ID. Keep all old keys available until every file encrypted with them has been re-encrypted and verified.
- **Do not remove an old key.** The automated bulk re-encryption/retirement utility is not implemented yet; track it in [issue #53](https://github.com/samertts/Receipt-and-delivery/issues/53).

## Backup and recovery

- Back up encrypted archive files and database metadata together.
- Back up the encryption keyring separately using the approved secret-management and disaster-recovery process.
- Test restoration with both the encrypted storage snapshot and the corresponding keyring. A database/file backup without the correct keys is not recoverable.
- Rotate/restore keys only with a documented change, two-person review and an audited maintenance window.

## Metadata and remaining limitations

This protects file contents at rest. Metadata such as order number, issuing authority, target employee/organization IDs, timestamps and audit events remains in PostgreSQL and requires database access controls, encrypted disks/backups and least-privilege roles.

ClamAV scanning occurs before encryption and before permanent storage. It does not sanitize PDFs or guarantee detection of every malicious file. See [ClamAV operations](CLAMAV_OPERATIONS.md).

Existing plaintext archive files from any earlier deployment are not automatically accepted by this version. Do not add a plaintext fallback. If legacy production files exist, stop rollout and prepare a separately reviewed one-time migration with backup, audit and post-migration verification.
