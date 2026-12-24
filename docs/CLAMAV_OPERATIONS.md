# ClamAV operations for BLS-Track

## Scope and trust boundary

The ClamAV service scans administrative-order PDF/JPEG/PNG uploads before the application writes them to permanent storage. The FastAPI process sends normalized bytes to clamd over the private Docker network using the bounded INSTREAM protocol.

- The scanner is a separate service; ClamAV is not linked into the FastAPI process.
- No host port is published for clamd.
- The scanner joins data_net for backend access and a dedicated egress network for FreshClam signature updates.
- The signature database persists in the clamavdb volume to avoid re-downloading the complete database after container recreation.
- Production configuration enforces scanning. If the scanner is absent, unreachable, returns an error, has an uninitialized database, or signatures are older than 72 hours, the upload is rejected with HTTP 503. An infected file is rejected with HTTP 422.
- The upload bytes are held in memory only until a clean verdict is returned; infected or unscannable bytes are never written to a quarantine directory or permanent storage. A clean payload is then AES-256-GCM encrypted before it is written to the storage volume.
- A clean ClamAV verdict is not PDF sanitization and does not guarantee detection of every malicious document.

## Start the production stack

Build the migration and application images, apply the database migration separately, then start the stack with the scanner profile:

```bash
docker compose --profile migration --profile malware-scan -f docker-compose.prod.yml build
docker compose --profile migration --profile malware-scan -f docker-compose.prod.yml run --rm migrate
docker compose --profile malware-scan -f docker-compose.prod.yml up -d
```

Do not start the production backend without the malware-scan profile. The backend will start with scanning mandatory, but administrative-order uploads will fail closed until ClamAV is reachable and healthy.

## Verify scanner health

```bash
docker compose -f docker-compose.prod.yml ps clamav
docker compose -f docker-compose.prod.yml logs --tail=100 clamav
docker compose -f docker-compose.prod.yml exec clamav clamdscan --ping 3
```

The service health check uses the same clamdscan --ping mechanism. Wait for the health check to pass before accepting archive uploads.

## Signature freshness and offline sites

BLS-Track rejects scan results when the signature database timestamp is older than 72 hours. This is deliberate: an offline scanner with stale definitions must not silently certify new official documents as clean.

For facilities with restricted internet access, deploy an approved internal FreshClam mirror or centrally distribute verified signature updates. That mirror workflow is not implemented yet; track it in [issue #47](https://github.com/samertts/Receipt-and-delivery/issues/47). Until it exists, prolonged disconnection will block new administrative-order uploads; existing archived documents remain readable.

## Encryption key requirement

The production backend and migration process also require a valid AES-256-GCM keyring. Configure ADMIN_ORDER_ENCRYPTION_KEYS and ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID through Vault or an approved secret manager before startup. See [archive encryption and key management](ADMIN_ORDER_ENCRYPTION.md). The scanner verdict is not a substitute for encryption at rest.

## Resource and licensing notes

- The official image tag is clamav/clamav:1.5; upstream recommends feature-version tags so patch updates within the feature line can be pulled.
- Upstream latest release checked 2026-12-24: ClamAV 1.5.5.
- ClamAV is GPL-2.0. Keep it as a separate service and preserve upstream license/source notices when redistributing the image or deployment bundle.
- The service has a 3 GiB memory limit and 2 CPU limit. Measure actual use and adjust to the central server capacity before production.
- The backend rejects ClamAV engines older than 1.5.5 and refuses scan results when the signature database is older than 72 hours.
- No scanner logs should contain patient identifiers, specimen identifiers or document contents.

## Automated integration test

A weekly and manually triggerable GitHub Actions workflow starts the official ClamAV image and checks a clean synthetic document plus the standard EICAR test signature. This validates the real clamd protocol in addition to the deterministic fake-server unit tests.

## Failure handling

| Condition | Upload response | Permanent file created? |
|---|---:|---|
| Clean, fresh signature database | 201 | Yes |
| Malware signature found | 422 | No |
| Scanner unreachable or timeout | 503 | No |
| Signature database stale/uninitialized | 503 | No |
| Invalid document or oversize upload | 4xx | No |

The scanner does not change specimen acceptance, custody transitions, or laboratory result decisions.
