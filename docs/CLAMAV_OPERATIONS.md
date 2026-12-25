# ClamAV operations for BLS-Track

## Scope and security boundary

ClamAV scans normalized administrative-order PDF/JPEG/PNG bytes before the archive writes them to permanent storage. FastAPI communicates with clamd over a private Docker network using the bounded INSTREAM protocol.

- ClamAV is a separate service; it is not linked into the API process.
- No host port is published for clamd.
- The backend joins the private scanner network; the frontend does not.
- The signature database persists in the `clamav_db` volume.
- Production requires `MALWARE_SCAN_REQUIRED=true`, a configured `CLAMAV_HOST`, and a dedicated archive encryption key.
- The scanner rejects engines older than 1.5.5 and signature databases older than 72 hours. An uninitialized database, invalid/future timestamp, scanner outage, timeout, malformed response, or unsupported engine fails closed with HTTP 503. Malware is rejected with HTTP 422.
- Upload bytes remain in memory until a clean verdict. Infected or unscannable content is never written to permanent storage or to a quarantine directory.
- A clean ClamAV verdict is not PDF sanitization and does not guarantee detection of every malicious document.

## Production image and network

The production Compose file pins the official unprivileged image to `clamav/clamav:1.5.5-debian-unprivileged`. The scanner joins the dedicated egress network for FreshClam signature updates; the API reaches it only over the private container network. Do not publish port 3310 to the host or public network.

The scanner uses the persistent `clamav_db` volume so container recreation does not require downloading the full signature database each time. The service health check runs `clamdscan --ping 3`; uploads must remain disabled until the service is healthy.

## Start and verify

Run database migrations separately, then start the production stack:

```bash
docker compose -f docker-compose.prod.yml --profile migration build
docker compose -f docker-compose.prod.yml --profile migration run --rm migrate
docker compose -f docker-compose.prod.yml up -d
```

Verify the scanner:

```bash
docker compose -f docker-compose.prod.yml ps clamav
docker compose -f docker-compose.prod.yml logs --tail=100 clamav
docker compose -f docker-compose.prod.yml exec clamav clamdscan --ping 3
```

The backend is configured with `MALWARE_SCAN_REQUIRED=true`; it must not be started in a production environment with scanner settings disabled. The API also validates the scanner engine version and signature freshness on every upload, not merely at container startup.

## Signature freshness and disconnected facilities

BLS-Track rejects scan results when the signature database timestamp is older than `MALWARE_SCAN_MAX_SIGNATURE_AGE_HOURS` (72 hours by default). Do not silently extend this window.

Facilities with restricted connectivity need an approved internal FreshClam mirror or a verified offline signature-update procedure. That mirror is not implemented in this change. Until an approved mirror is deployed, prolonged disconnection blocks new administrative-order uploads; existing encrypted archive records remain readable.

Track the mirror as a separate reliability workstream. It must verify upstream integrity, synchronize to the primary and standby sites, expose freshness and replication lag, and fail closed on corrupt or stale bundles.

## Data handling and audit

- Only normalized bytes are sent to clamd; raw uploaded bytes are not written to disk before a clean verdict.
- Successful uploads record the engine version, signature database version/date, content SHA-256, and clean verdict in the append-only audit log.
- Malware detections and scanner-unavailable/stale-signature failures are audited with bounded metadata. Never log document bytes, patient identifiers, passwords, or encryption keys.
- Permanent archive storage uses the separate versioned AES-256-GCM envelope. Scanner approval does not replace encryption or document integrity checks.
- Download authorization, AES-GCM authentication, size and SHA-256 verification, and audit logging remain mandatory.

## Licensing and operational limits

ClamAV is GPL-2.0 and remains a separate internal service. Preserve upstream license/source notices when redistributing the image or deployment bundle. The official image is pinned to the 1.5.5 security release; review upstream patch releases before changing the pin.

The Compose defaults cap ClamAV at 3 GiB RAM and 2 CPUs through `CLAMAV_MEM_LIMIT` and `CLAMAV_CPU_LIMIT`; adjust these only after measuring the target server. Measure memory, CPU, signature-update bandwidth, and scan latency on the target central and standby servers before production. A scan timeout or resource exhaustion must reject the upload rather than bypass scanning. Offline sites require the approved internal signature mirror before they can be accepted as operationally independent.

## Automated verification

The unit tests use a fake clamd protocol server to verify INSTREAM framing, engine-version policy, signature freshness, malware detection, unavailable-service behavior, and bounded payload size. A separate integration test against the official ClamAV image and EICAR signature remains a release gate; a passing fake-server test alone is not proof of a real scanner deployment.

## Failure behavior

| Condition | Upload response | Permanent file created? |
|---|---:|---|
| Clean verdict, approved engine, fresh signatures | 201 | Yes, encrypted |
| Malware signature found | 422 | No |
| Scanner unavailable or timed out | 503 | No |
| Signature database stale or uninitialized | 503 | No |
| Unsupported/old engine or malformed response | 503 | No |
| Invalid document or oversized upload | 4xx | No |

The scanner does not change specimen acceptance, custody transitions, or laboratory result decisions.
