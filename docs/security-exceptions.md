# Security exception register

## GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940 — Pillow ImageMath integer overflow

- **Status:** Temporarily accepted with compensating controls; not fixed upstream.
- **Observed:** 2026-12-23.
- **Affected installed version:** Pillow 13.0.0.
- **Upstream patch status:** As of 2026-12-24, the GitHub Advisory Database lists no patched PyPI version. Pillow 13.1.0 remains marked unreleased upstream; do not install a development build in production.
- **Why the dependency remains:** The desktop attachment manager uses Pillow Image APIs for image decoding/resizing, and QR/printing uses Pillow-backed image output. Removing Pillow would break existing features.
- **Exposure review:** Repository search found PIL.Image usage but no PIL.ImageMath usage. The advisory concerns ImageMath integer division/modulo on untrusted mode-I images; that API is not called by this application.
- **Required controls:** Do not add ImageMath usage. Treat uploaded images as untrusted; retain extension/MIME/magic-byte and image dimension/size validation. Reject malformed inputs.
- **CI handling:** Both desktop and backend pip-audit jobs ignore only the canonical CVE-2026-137940 identifier for this single unpatched issue. All other reported vulnerabilities continue to fail CI.
- **Owner:** BLS-Track maintainers.
- **Review deadline:** 2027-01-23, or immediately when a fixed Pillow release is published.
- **Exit condition:** Upgrade to a fixed Pillow release, remove the ignore entry, and pass the full dependency audit.

This is a documented temporary exception, not a claim that the dependency is patched.

## Resolved: PYSEC-2026-4140 — PyJWT unknown-key refresh amplification

- **Status:** Resolved by dependency update; no longer ignored by CI.
- **Affected range:** PyJWT versions through 2.13.0 for the documented JWKS refresh amplification issue; PyJWT 2.14.0 introduced the fix, and the repository now pins 2.15.1.
- **CI handling:** Removed the vulnerability ignore. Future regressions must fail `pip-audit`.
