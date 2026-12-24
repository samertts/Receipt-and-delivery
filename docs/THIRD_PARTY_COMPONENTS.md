# Third-party components and open-source provenance

This register records upstream components deliberately reused by BLS-Track. We prefer maintained packages over copying source files: package-manager provenance, version pinning/lockfiles, upstream security fixes and clear update paths are easier to maintain and audit.

Last reviewed: 2026-12-24.

| Component | Upstream project | Version currently locked / selected | License | Project use | Adoption notes |
|---|---|---:|---|---|---|
| Tesseract.js | https://github.com/naptha/tesseract.js | 7.0.0 | Apache-2.0 | Device-local Arabic/English OCR in the browser | Worker is self-hosted from the installed package; no image/text upload is required by the OCR path. |
| Tesseract.js Core | https://github.com/naptha/tesseract.js-core | 7.0.0 | Apache-2.0 | WebAssembly OCR engine variants | Required SIMD/non-SIMD core assets are copied from the locked package to same-origin static assets. |
| ZXing Browser | https://github.com/zxing-js/browser | 0.1.5 (lockfile) | MIT | Browser camera and barcode/QR decoding | Existing project dependency. Upstream package metadata currently advertises 0.2.1; this is outside the existing ^0.1.5 range and requires a deliberate package + lockfile update and regression testing before adoption. |
| Workbox | https://github.com/GoogleChrome/workbox | 7.4.1 (lockfile) | MIT | PWA service worker, precaching and runtime caching through vite-plugin-pwa | Used for lazy OCR asset caching; authenticated API responses are excluded from shared runtime caches. |
| ClamAV | https://github.com/Cisco-Talos/clamav | 1.5 image feature tag (latest release checked: 1.5.5) | GPL-2.0 | Internal malware scanning for administrative-order uploads | Separate optional Docker service profile; INSTREAM scan occurs before permanent storage, with fail-closed behavior and a 72-hour signature freshness limit. No ClamAV code is linked into FastAPI. |

## License and redistribution handling

- Tesseract.js and Tesseract.js Core are Apache-2.0. Preserve the license and any applicable NOTICE material when redistributing worker/core assets.
- ZXing Browser and Workbox are MIT-licensed. Preserve copyright and permission notices in distributed application bundles.
- The frontend prebuild/dev asset preparation step emits `public/THIRD_PARTY_NOTICES.txt` from installed package metadata and license files. Missing license files must be surfaced as explicit SPDX notices, not silently omitted.
- No upstream source file is copied into the application as an untracked fork. Runtime assets are copied from exact lockfile-resolved npm packages during build.
- Before adopting another upstream project, review repository activity, security posture, package release history, license, transitive dependencies, supported runtimes, and compatibility with BLS-Track. Record the upstream URL, exact version, license, changed files and tests.

## Operational limitations

- ClamAV scanning is active only when the production Compose stack is started with the `malware-scan` profile. The backend requires scanning in production and rejects archive uploads when the scanner is not reachable or its signatures are older than 72 hours.
- ClamAV detects known malware signatures; it does not sanitize PDFs or guarantee detection of all malicious content.
- See `docs/CLAMAV_OPERATIONS.md` for startup, health checks, signature freshness and offline-site requirements.
