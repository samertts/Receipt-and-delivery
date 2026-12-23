# Security exception register

## GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940 — Pillow ImageMath integer overflow

- **Status:** Temporarily accepted with compensating controls; not fixed upstream.
- **Observed:** 2026-12-23.
- **Affected installed version:** Pillow 13.0.0.
- **Upstream patch status:** GitHub Advisory Database listed no patched PyPI version at review time.
- **Why the dependency remains:** The desktop attachment manager uses Pillow Image APIs for image decoding/resizing, and QR/printing uses Pillow-backed image output. Removing Pillow would break existing features.
- **Exposure review:** Repository search found PIL.Image usage but no PIL.ImageMath usage. The advisory concerns ImageMath integer division/modulo on untrusted mode-I images; that API is not called by this application.
- **Required controls:** Do not add ImageMath usage. Treat uploaded images as untrusted; retain extension/MIME/magic-byte and image dimension/size validation. Reject malformed inputs.
- **CI handling:** pip-audit ignores only this advisory ID. All other reported vulnerabilities continue to fail CI.
- **Owner:** BLS-Track maintainers.
- **Review deadline:** 2027-01-23, or immediately when a fixed Pillow release is published.
- **Exit condition:** Upgrade to a fixed Pillow release, remove the ignore entry, and pass the full dependency audit.

This is a documented temporary exception, not a claim that the dependency is patched.