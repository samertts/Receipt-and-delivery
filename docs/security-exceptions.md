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

- **Status:** CLOSED on 2026-12-24.
- **Original affected component:** `PyJWKClient` refresh behavior for unknown `kid` values.
- **Upstream fix:** PyJWT 2.14.0 added a refresh cooldown; the project now pins PyJWT 2.15.1.
- **Exposure review:** Repository code search found no use of `PyJWKClient` or `PyJWKSet`. The backend validates locally issued HS256 tokens with a single configured algorithm and a server-held secret; it does not fetch external JWKS endpoints.
- **CI handling:** Removed the stale `PYSEC-2026-4140` ignore from pip-audit. Any recurrence now fails the dependency audit.
- **Reopening condition:** Reconsider only if JWKS client functionality is introduced or a new advisory affects the deployed PyJWT release.

## Starlette 0.47.3 — 12 dependency advisories

- **Status:** CLOSED on 2026-12-24 after dependency upgrade and clean audit.
- **Affected dependency chain:** The device bridge's FastAPI 0.116.1 dependency resolved to Starlette 0.47.3, which triggered 12 pip-audit advisory findings.
- **Remediation:** Upgraded the device bridge FastAPI requirement to 0.141.1, allowing the resolver to select a patched compatible Starlette release; no direct Starlette pin was added.
- **Validation:** The device bridge dependency audit and `device_bridge/test_app.py` passed in GitHub Actions run `51611406417`.
- **CI handling:** Device bridge dependency auditing is now part of the backend CI job. No Starlette advisory is ignored.
- **Reopening condition:** Reopen if the dependency resolver selects an affected Starlette release or a future audit reports a new advisory.

This closure is limited to the dependency set audited in the referenced CI run; it is not a blanket claim that all project dependencies are vulnerability-free.
