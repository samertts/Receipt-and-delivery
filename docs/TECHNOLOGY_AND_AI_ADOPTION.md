# Technology, AI, and Performance Adoption Policy

## Objective

Keep BLS-Track responsive on low-cost Android phones and ordinary clinic computers, resilient to intermittent Iraqi connectivity, inexpensive to operate, and safe for official laboratory custody records.

## Current capabilities already present

- Vue 3 + Vite + Tailwind CSS for a compact responsive interface.
- Pinia for client state and Axios for the API boundary.
- PWA/Workbox precaching for static application assets.
- IndexedDB + AES-GCM device-local encryption for the specimen-create queue and short-lived user-scoped catalog cache.
- Idempotency keys for specimen registration retries.
- ZXing browser decoding for QR/barcodes, keyboard-wedge USB scanners, optional Web NFC, and lazy-loaded Tesseract.js Arabic/English OCR.
- FastAPI, SQLAlchemy, PostgreSQL, Alembic, Valkey, Docker Compose, and CI security/test gates.

## Critical offline boundary

Offline support is deliberately limited to locally queued specimen registration and cached reference catalogs. A local queue entry is not a centrally accepted specimen and must never be presented as a completed handover, dispatch, receipt, acceptance, rejection, or recovery.

Do not enqueue a custody transition for later blind replay. Shipment dispatch/receipt and laboratory decisions require a live server transaction and authoritative custody validation. Expanding offline operations requires a separate design with immutable event IDs, actor/device identity, signed device enrollment, server-side authorization at sync time, conflict quarantine, and reconciliation tests.

Local data is scoped to the account and organization and expires from cache after 24 hours. Device loss, browser storage eviction, clock manipulation, and shared-device use remain operational risks; staff must not treat the browser cache as an official archive.

## AI and automation policy

1. Prefer deterministic validation, barcode decoding, OCR, and rule-based alerts before generative AI.
2. OCR runs locally in the browser and produces editable suggestions only. It must not change a record, identify a patient, decide sample acceptance, or create custody events.
3. Never send patient names, national IDs, phone numbers, specimen identifiers, clinical results, or signed administrative orders to a public AI endpoint.
4. Any future remote AI adapter must be disabled by default, feature-flagged, rate-limited, budget-capped, auditable, and restricted to approved de-identified operational summaries. The service must degrade gracefully when quotas or connectivity are exhausted.
5. AI output is advisory. A named authorized employee must review and confirm every consequential operational action.
6. Keep model/provider credentials server-side. Never embed provider API keys in the PWA or mobile client.

## Technology selection rules

| Area | Preferred choice | Adoption gate |
|---|---|---|
| Static frontend delivery | Cloudflare Pages Free or existing static host | Static files only; API stays on the controlled origin |
| Origin protection | Cloudflare DNS, TLS, WAF Free rules, and Tunnel where appropriate | Keep application authentication and authorization authoritative; verify data path and jurisdiction |
| Private object archive | Self-hosted private storage initially | Encryption, independent backup, restore test, malware quarantine, access logs |
| Local OCR | Existing Tesseract.js lazy import | Keep opt-in, worker lifecycle bounded, and result editable |
| Barcode/QR | Existing ZXing browser integration | Camera permission, keyboard scanner fallback, manual entry |
| Server-side AI | Optional Cloudflare Workers AI or a self-hosted model | Use only for approved de-identified tasks; enforce quotas and no-PHI policy |
| Monitoring | Existing Prometheus/Grafana stack | No patient identifiers in logs or labels |
| Dependencies | Existing maintained libraries first | Pin versions, SBOM/audit, license review, bundle-size and performance checks |

## Cloudflare usage boundaries

Cloudflare Pages is suitable for public static frontend assets and preview builds. It is not the source of truth for laboratory records. Cloudflare Tunnel can publish the controlled origin without exposing inbound ports, but a published hostname is public unless an additional access policy or the application's own authentication protects it. Cloudflare R2 must not become the primary store for official patient or administrative records until data residency, legal authority, encryption/key ownership, retention, backup, and contractual requirements are approved.

Free AI allocations are quota-limited and can be exhausted. No critical workflow may depend on a free external AI quota.

## Performance budgets to validate

- The only currently documented dependency-audit exception is Pillow 13.0.0 / CVE-2026-137940 (medium): no fixed PyPI release is available in the current audit feed. The affected ImageMath divide/modulo API is not used, and TIFF is not accepted by the administrative archive or OCR input paths; continue to pin Pillow, keep this single advisory explicitly ignored, and remove the exception immediately when a fixed release is published. PyJWT is pinned at 2.15.0 and its obsolete PYSEC-2026-4140 ignore was removed.
- Keep the initial interactive route lean; load OCR, camera, charts, and export code only on demand.
- Prefer cursor/page-based server queries and cap list page sizes.
- Avoid caching authenticated API responses in the shared service-worker cache.
- Target a usable first screen on constrained mobile networks; measure bundle size, LCP, INP, and API latency in CI or staging before release.
- Bound upload sizes, image dimensions, queue length, retry count, and per-user request rates.
- Use compressed static assets and avoid adding a library when native browser APIs or existing dependencies suffice.

## Release gates for new technology

Every new dependency, AI provider, Cloudflare binding, or external integration must include:
- purpose and measurable user benefit;
- license and maintenance status;
- cost and quota ceiling;
- data classification and data-flow diagram;
- failure and offline behavior;
- security tests and dependency audit;
- rollback and disable switch;
- explicit confirmation that it does not bypass custody, permissions, or audit rules.


## Administrative-order archive security gate

- Uploads are scanned in memory through ClamAV's TCP INSTREAM protocol before any persistent write. Scanner timeout, connection failure, malformed response, or unavailable scanner rejects the upload; a detected signature returns a rejection and no file is persisted.
- Production/staging archive uploads require both `CLAMAV_HOST` and a dedicated `ARCHIVE_ENCRYPTION_KEY`. The production Compose stack connects ClamAV and the backend through a dedicated backend-only bridge so FreshClam can refresh signatures; the frontend is not attached to that network and port 3310 is not published to the host. PostgreSQL and Valkey remain isolated on the separate internal data network.
- Archive blobs use AES-256-GCM authenticated encryption at rest. The key is a URL-safe base64 encoding of exactly 32 random bytes. The ciphertext is authenticated with a storage-name-specific AAD; metadata SHA-256 and size continue to describe the decrypted normalized document.
- Generate a key offline with `python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"`. Store it in a secret manager/Vault, not in Git, CI logs, the database, or the same backup as the encrypted blobs.
- Back up the key separately with restricted access and tested recovery. Losing the key makes archived orders permanently unreadable. Rotation requires a controlled decrypt/re-encrypt migration with an audited rollback and verified backups; do not simply replace the key.
- Existing plaintext development/test files are accepted only outside production. Production download rejects unencrypted legacy blobs. Before production activation, migrate any existing archive through a separately reviewed and tested re-encryption procedure.
- ClamAV signatures must remain current. The service health check gates backend startup; runtime scanner errors fail closed. Its backend-only bridge permits FreshClam signature updates while preventing the frontend container from reaching clamd. ClamAV is a malware screening layer, not a guarantee that a document is safe.

## Device-local OCR implementation

- The specimen registration screen exposes an opt-in camera/image OCR panel. It accepts JPEG, PNG, and WebP images; PDF is not parsed by Tesseract.js.
- Arabic and English recognition runs in one browser Web Worker. A single worker is intentional: it avoids multiplying memory use on low-cost Android phones and shared clinic PCs while keeping the UI thread responsive.
- Image dimensions are checked (30 megapixel ceiling) and downscaled using browser device-memory and hardware-concurrency hints. The input image is processed in memory and is not uploaded by the OCR component.
- Tesseract.js and language data are loaded only when the employee starts OCR. Tesseract.js caches trained data in browser storage; Workbox also caches the versioned worker/core and Arabic/English language assets for subsequent offline use. First use still requires connectivity to download these public OCR assets.
- OCR output remains editable and is not automatically copied into patient, specimen, order, or custody fields. Staff must verify every digit and field before manual entry. No patient identity matching or acceptance/rejection decision is performed.
- If browser storage is cleared/evicted, the device changes, or the first download did not finish, OCR may require connectivity again. OCR failure must not block manual specimen registration.
- Browser memory/CPU hints are advisory and may be unavailable. The conservative single-worker path is the fallback; no GPU or device-specific hardware acceleration is assumed.
- Validation: image-only input, 10 MiB upload ceiling, 30 megapixel decoded-image ceiling, progress reporting, and no document/network upload path in the OCR service. Add device/browser compatibility and Arabic-form accuracy measurements before enabling OCR as a production-critical dependency.

### OCR hardening and deployment details

- Tesseract.js v7 worker and all four compatible core variants are copied from the locked npm packages into same-origin `/ocr/` assets during both npm `predev` and `prebuild`. This avoids cross-origin worker/core loading under the production Content Security Policy and preserves SIMD/non-SIMD selection.
- The production Nginx CSP permits only the narrowly scoped `'wasm-unsafe-eval'` capability required by WebAssembly compilation; it does not enable general JavaScript `unsafe-eval`.
- The Arabic and English trained-data packages remain lazy-loaded from the official jsDelivr npm data packages. Workbox caches the actual v7 `@tesseract.js-data` URL pattern; local worker/core assets are cached on first use. The first OCR run still requires connectivity unless the trained data was already cached.
- Image MIME types are restricted to JPEG, PNG and WebP. PNG/JPEG/WebP dimensions are parsed from file headers before pixel decode; images above 30 megapixels are rejected before `createImageBitmap`. The browser decoder is asked to downscale to a device-adaptive target before returning the bitmap.
- A single worker is retained and reused. This reduces repeated initialization and memory pressure. OCR stays optional and manual specimen entry remains available.
- The persistent worker routes progress through a mutable operation-scoped dispatcher, so updates bind to the currently mounted OCR panel after navigation/remounts.
- Large OCR worker/core files are excluded from the initial Workbox precache manifest; they are fetched and cached on first OCR use so users who never use OCR do not pay the initial download cost.
- The production build now verifies the required Tesseract core variants exist before emitting assets. Third-party license notices are copied alongside OCR assets.
- The same asset-copy script runs as both npm `predev` and `prebuild`, so fresh developer checkouts serve `/ocr/worker.min.js` and WASM cores through Vite without a separate manual setup step.
- OCR image-header, file-size and pre-decode megapixel guard tests live under `frontend/tests/` so the existing Vitest discovery pattern executes them in CI.
- OCR field suggestions use deterministic Arabic/English label rules only: local reference, order reference, known program/priority codes, collection date/time, collector code, and exact catalog matches for specimen type and originating organization. They are previewed and applied only after an explicit staff action; patient names and national IDs are never extracted into fields. Displayed match scores are heuristic, not recognition accuracy guarantees.
