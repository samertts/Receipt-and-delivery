# Dependency Risk Acceptance — Pillow

**Advisory:** GHSA-rr9w-vmjp-9cg9  
**Pinned version:** Pillow 13.0.0  
**Status:** Temporary, narrowly scoped exception  
**Review date:** 2026-12-23

## Reason for exception

At the review date, the advisory has no patched PyPI release. The repository pins the latest available Pillow release and the CI vulnerability scan ignores only this exact advisory identifier. The exception does not suppress other Pillow advisories or other package findings.

## Repository exposure review

A GitHub code search of this repository for `ImageMath` returned no matches. The application uses Pillow for image decoding/resizing paths; it does not evaluate user-supplied ImageMath expressions. This reduces the directly reachable attack surface but does not establish that the dependency is risk-free.

## Required compensating controls

1. Do not add `PIL.ImageMath` or `ImageMath.eval` usage without a new security review.
2. Do not accept or execute image-processing expressions or code supplied by users.
3. Keep upload size, image dimensions, MIME/content validation and processing time limits enabled wherever image uploads are accepted.
4. Process untrusted images with least privilege and without access to application secrets.
5. Monitor the upstream advisory and remove the CI ignore as soon as a patched release is available.
6. Reassess this exception weekly and whenever Pillow publishes a new release.

## Release rule

This is an explicit risk acceptance for one dependency advisory, not a clean bill of health. Any newly reachable ImageMath execution path, broader image-processing exposure, or additional high/critical dependency finding blocks release until reviewed and resolved.
