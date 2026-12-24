# Temporary security exceptions

This file records narrowly scoped vulnerability suppressions used by CI. An exception is not a declaration that the dependency is safe; it documents why the known vulnerable code path is not reachable through the current application and when the exception must be removed.

## GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940 — Pillow

- **Severity:** Moderate (CVSS 5.7).
- **Affected dependency in current lock/pins:** Pillow 13.0.0.
- **Advisory status checked:** 2026-12-24. GitHub Advisory Database reports affected versions `<=13.0.0` and no patched version published at the time of review.
- **Issue:** Pillow `ImageMath` integer division/modulo can raise a hardware exception for a crafted TIFF-derived mode-I pixel value when the operation divides/modulos `INT32_MIN` by `-1`.
- **Reachability review:**
  - Repository search found no use of `PIL.ImageMath`.
  - Administrative-order archive accepts PDF, JPEG and PNG only; Pillow image decode checks that the actual format matches JPEG or PNG.
  - Desktop attachment intake accepts only PDF/JPEG/PNG magic bytes; TIFF is not in the allowlist.
  - The vulnerable ImageMath divide/modulo operation is not used by BLS-Track.
- **CI handling:** The root and backend `pip-audit` commands suppress only the GHSA/CVE identifiers for this one advisory. All other audit findings remain blocking.
- **Residual risk:** Pillow still processes untrusted image bytes, and a future code path could accidentally add TIFF support or ImageMath use. This exception must not be generalized.
- **Required follow-up:** Re-check the official Pillow advisory and fixed release every weekly Dependabot/security review. Upgrade Pillow and remove both ignore flags as soon as a vendor-patched version is published and passes image regression tests. If TIFF support or ImageMath is introduced, remove the exception immediately and redesign input isolation before merging.

References:
- GitHub advisory: https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
- CVE: https://nvd.nist.gov/vuln/detail/CVE-2026-137940
- Affected image intake: `backend/app/api/v1/administrative_orders.py`, `lab_system/app/attachments/manager.py`
