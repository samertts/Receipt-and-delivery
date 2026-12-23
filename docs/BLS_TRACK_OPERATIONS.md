# BLS-Track Operations and Reliability Controls

## Service topology

- Primary PostgreSQL and FastAPI service in the directorate data centre.
- Separate DR site with replicated database/WAL and encrypted backup repository.
- TLS reverse proxy, restricted database network, centralized monitoring and audited administrative access.
- Facilities use the PWA over internet or directorate LAN. A registered local client queue supports temporary disconnection.
- Optional sector relay nodes are deployed only after a connectivity survey and load test.

## Data correctness

- Each physical specimen has one stable ID, one printed specimen number and one opaque barcode token.
- Each physical movement is a shipment with expected items and sender/receiver organizations.
- Dispatch is blocked unless an active sender-to-receiver route is configured.
- Partial receipt is allowed and remains open until all items have an outcome.
- A missing item remains at its last confirmed custody location and is marked missing; the system must not claim receipt at the destination.
- A damaged or temperature-excursion item is quarantined, not silently accepted.
- Acceptance/rejection is a separate authorized decision.
- Idempotency keys are required for client specimen registration, shipment dispatch and form submissions. Reuse with a different payload is a conflict.
- All date-times from clients must include timezone information; the backend normalizes event times to UTC and also stores server commit timestamps.

## Privacy and security

- Barcode/QR contains an opaque token only.
- Use patient reference codes, not names or national identity numbers, in transport labels and generic metadata.
- BLS APIs require organization assignment for non-admin accounts and restrict access to the user's organization subtree.
- No public specimen lookup by sequential specimen number.
- Restrict form-builder, route, specimen-type and user administration to authorized roles.
- Keep audit/custody logs append-only; correct errors by a new correction event.
- TLS, secure cookies/CSRF, rate limits, request size limits, secret rotation and OS-level file permissions remain mandatory deployment controls.

## Offline sync invariants

1. Offline commands are written to a durable local queue before the UI reports local success.
2. Every command has a globally unique idempotency key and device ID.
3. Queue order is preserved per specimen and per shipment.
4. Server receipt time is separate from client event time.
5. A duplicate command with an identical payload is acknowledged without a second effect.
6. The same key with different payload is rejected and quarantined.
7. Conflicting custody state never resolves through last-writer-wins.
8. Offline state is displayed distinctly from server-confirmed state.

## Monitoring and restore

Alert on repeated 4xx/5xx, high P95 latency, queue age, unresolved sync conflicts, shipment overdue, missing specimens, temperature excursions, disk watermark, replication lag and backup age. Keep health/readiness endpoints minimal and protect dependency diagnostics.

A backup is not considered valid until restore to an isolated environment succeeds and row counts, migration head, integrity checks, and recent custody-chain samples are validated.
