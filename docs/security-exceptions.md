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

## PYSEC-2026-4140 — PyJWT JWKS unknown-key refresh amplification

- **Status:** Temporarily accepted for an unused library feature; reassess on every PyJWT upgrade.
- **Observed:** 2026-12-23 in the backend dependency audit of PyJWT 2.13.0.
- **Affected component:** `PyJWKClient` refresh behavior for unknown `kid` values.
- **Exposure review:** Repository code search found no use of `PyJWKClient` or `PyJWKSet`. The backend validates locally issued HS256 tokens with a single configured algorithm and a server-held secret; it does not fetch external JWKS endpoints.
- **Compensating controls:** Production now rejects any JWT algorithm other than HS256 and requires a secret of at least 32 UTF-8 bytes. Do not add JWKS client functionality without a separate threat review and removal of this exception.
- **CI handling:** pip-audit ignores only this advisory ID until a PyJWT release with a confirmed fix is available.
- **Review deadline:** 2027-01-23, or immediately when upstream publishes a fix.
- **Exit condition:** Upgrade to a fixed PyJWT release and remove this ignore entry.
