# Third-party components and open-source provenance

This register records maintained upstream components deliberately reused by BLS-Track. We prefer pinned package/image dependencies over copying untracked upstream source into the application.

Last reviewed: 2026-12-24.

| Component | Upstream project | Version currently locked / selected | License | Project use | Adoption notes |
|---|---|---:|---|---|---|
| ClamAV | https://github.com/Cisco-Talos/clamav | 1.5 image feature tag (latest release checked: 1.5.5) | GPL-2.0 | Internal malware scanning for administrative-order uploads | Separate Docker service profile; no ClamAV code is linked into FastAPI. Keep license/source notices when redistributing the image. |
| Tesseract.js | https://github.com/naptha/tesseract.js | 7.0.0 | Apache-2.0 | Device-local Arabic/English OCR | Browser worker/core assets are self-hosted; OCR images and text are not uploaded by this feature. |
| Tesseract.js Core | https://github.com/naptha/tesseract.js-core | 7.0.0 | Apache-2.0 | WebAssembly OCR engine | SIMD/non-SIMD core assets copied from lockfile-resolved npm package at build time. |
| ZXing Browser | https://github.com/zxing-js/browser | 0.1.5 (lockfile) | MIT | Camera barcode/QR decoding | Upstream package metadata reports 0.2.1; upgrade is tracked separately because it falls outside the current ^0.1.5 range. |
| Workbox | https://github.com/GoogleChrome/workbox | 7.4.1 (lockfile) | MIT | PWA precache/runtime caching | Large OCR assets are lazy-cached; authenticated API data is excluded from shared caches. |

## Security and license handling

- Tesseract.js/Core Apache-2.0 license and NOTICE material must accompany redistributed worker/core assets.
- ZXing Browser and Workbox MIT copyright/permission notices are emitted into the frontend public third-party notice file during build.
- ClamAV is a separate GPL-2.0 service. It is not statically or dynamically linked into the FastAPI application.
- Before adopting another upstream project, review repository maintenance, release history, CVEs, license, transitive dependencies, supported runtimes, and compatibility. Record exact version, upstream URL, license and test coverage.
- Do not copy upstream source files into the repository without recording origin, license, changes and update strategy.

## Related security documentation

- [Administrative-order encryption and key management](ADMIN_ORDER_ENCRYPTION.md)
- [ClamAV deployment and operations](CLAMAV_OPERATIONS.md)
- [Temporary security exceptions](SECURITY_EXCEPTIONS.md)
