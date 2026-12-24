# Third-party components and open-source provenance

This register records upstream components deliberately reused by BLS-Track. We prefer maintained packages over copying source files: package-manager provenance, version pinning/lockfiles, upstream security fixes and clear update paths are easier to maintain and audit.

Last reviewed: 2026-12-24.

| Component | Upstream project | Version currently locked / selected | License | Project use | Adoption notes |
|---|---|---:|---|---|---|
| Tesseract.js | https://github.com/naptha/tesseract.js | 7.0.0 | Apache-2.0 | Device-local Arabic/English OCR in the browser | Worker is self-hosted from the installed package; no image/text upload is required by the OCR path. |
| Tesseract.js Core | https://github.com/naptha/tesseract.js-core | 7.0.0 | Apache-2.0 | WebAssembly OCR engine variants | Required SIMD/non-SIMD core assets are copied from the locked package to same-origin static assets. |
| ZXing Browser | https://github.com/zxing-js/browser | 0.1.5 (lockfile) | MIT | Browser camera and barcode/QR decoding | Existing project dependency. Upstream package metadata currently advertises 0.2.1; this is outside the existing ^0.1.5 range and requires a deliberate package + lockfile update and regression testing before adoption. |
| Workbox | https://github.com/GoogleChrome/workbox | 7.4.1 (lockfile) | MIT | PWA service worker, precaching and runtime caching through vite-plugin-pwa | Used for lazy OCR asset caching; authenticated API responses are excluded from shared runtime caches. |
| cryptography | https://github.com/pyca/cryptography | 51.0.1 (backend and desktop requirements) | Apache-2.0 OR BSD-3-Clause | AES-256-GCM authenticated encryption for official administrative-order archive blobs | Pin verified against PyPI 51.0.1; key material is external to the database and file storage. |
| ClamAV | https://github.com/Cisco-Talos/clamav | 1.5.5 (`clamav/clamav:1.5.5-debian-unprivileged`) | GPL-2.0 | Internal server-side malware scanning for administrative-order uploads via clamd INSTREAM | Internal-only service on Docker `data_net`; no published host port; CI verifies real EICAR detection. Preserve GPL obligations for any redistribution of the scanner image or binaries. |

## License and redistribution handling

- Tesseract.js and Tesseract.js Core are Apache-2.0. Preserve the license and any applicable NOTICE material when redistributing worker/core assets.
- ZXing Browser and Workbox are MIT-licensed. Preserve copyright and permission notices in distributed application bundles.
- The frontend prebuild/dev asset preparation step emits `public/THIRD_PARTY_NOTICES.txt` from installed package metadata and license files. Missing license files must be surfaced as explicit SPDX notices, not silently omitted.
- No upstream source file is copied into the application as an untracked fork. Runtime assets are copied from exact lockfile-resolved npm packages during build.
- Before adopting another upstream project, review repository activity, security posture, package release history, license, transitive dependencies, supported runtimes, and compatibility with BLS-Track. Record the upstream URL, exact version, license, changed files and tests.

## Adoption and operational boundaries

- ClamAV is integrated as a separate internal scanner service. It is not exposed through a host port; backend uploads use the INSTREAM protocol, reject scanner outages, and are scanned before persistence. The scanner's signature database requires outbound update access, persistent storage, resource monitoring, and freshness checks.
- ClamAV is a malware screening layer, not a guarantee that a document is safe. PDF structure validation and malware scanning do not equal full PDF sanitization. Production archive uploads remain blocked unless ClamAV and the AES-256-GCM key are configured.
- ClamAV is GPL-2.0. The repository consumes the official container image rather than copying ClamAV source into the application. Review redistribution and deployment obligations before redistributing the image or binaries.
- cryptography 51.0.1 was checked against PyPI metadata and provides the AES-GCM primitive. Keep it pinned and let Dependabot propose later updates; do not auto-merge cryptographic library changes without the encryption regression suite.
