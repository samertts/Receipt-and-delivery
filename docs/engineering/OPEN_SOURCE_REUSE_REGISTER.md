# Open-Source Reuse Policy and Register

**Project:** BLS-Track — Laboratory Specimen Receipt and Delivery  
**Review date:** 2026-12-24  
**Repository license:** MIT (see the repository root `LICENSE`)

## Mandatory reuse gate

Public source code is a research input, not permission to copy without review. Every proposed reuse must pass all of these checks before code or dependencies enter this repository:

1. **Scope fit:** the component must directly improve specimen identity, chain of custody, receiving/delivery, offline operation, interoperability, security, accessibility, or operational reliability.
2. **License provenance:** record repository, exact path, upstream commit SHA/tag, SPDX license, copyright notices, and whether the proposed use is compatible with this repository's licensing and distribution model.
3. **Source integrity:** prefer official upstream repositories and signed releases/commits; inspect maintainer activity, archived status, release history, issue backlog, and security policy.
4. **Supply-chain review:** inspect transitive dependencies, lockfiles, build scripts, install hooks, container images, action permissions, and vulnerability/advisory history. Pin GitHub Actions to verified full commit SHAs.
5. **Security and privacy:** review authentication, authorization, tenant isolation, auditability, cryptography, data retention, telemetry, and network egress. Never import real patient/sample data, secrets, tokens, or credentials.
6. **Compatibility:** verify Python/Node/PostgreSQL/browser/Windows support, offline behavior, Arabic RTL, low-bandwidth operation, and the existing architecture before adoption.
7. **Validation:** add tests, dependency/license inventory, SBOM/provenance where practical, and a rollback path. Do not add an upstream component directly to production dependencies without passing CI and review.
8. **Attribution:** preserve all required notices and licenses. Mark modified upstream files and record local changes. Never remove upstream copyright or license headers.

## License policy for this MIT-licensed repository

- MIT/BSD/ISC/Apache-2.0 components may be considered after notice, patent, attribution, and dependency checks.
- MPL-2.0 components may be considered only after file-level copyleft obligations are reviewed. Modifications to MPL-covered files must retain MPL terms and notices; do not relabel those files as MIT.
- GPL-2.0/GPL-3.0/AGPL components are **not approved for direct code transplantation** into this repository under its current MIT licensing model. They may be studied for ideas and independently reimplemented without copying protected expression. Any exception requires an explicit project-level licensing decision and legal review.
- A repository being public, popular, or described as open source does not by itself establish a license. No license or unclear provenance means **no code reuse**.
- No dependency is added solely because it is popular or has a high star count.

## Initial upstream review

This is a first-pass review of repository metadata, READMEs, and license files available on 2026-12-24. It is not a full source-code security audit of upstream projects.

| Upstream project | Observed license/status | Relevant learning | Reuse decision |
|---|---|---|---|
| [OpenELIS Global 2](https://github.com/DIGI-UW/OpenELIS-Global-2) | MPL-2.0; active public repository; Java/Spring and React; FHIR and clinical/public-health laboratory focus | Laboratory workflow separation, analyzer integration, FHIR interoperability, national/reference-lab deployment, CI decomposition | **Architecture reference.** No direct code copied. Consider isolated MPL files only after exact file/commit review and compatibility/legal review. |
| [SENAITE Core](https://github.com/senaite/senaite.core) | GPL-2.0; active 2.x line; Plone-based LIMS | Sample lifecycle, catalog/search behavior, enterprise LIMS data modeling, performance and upgrade practices | **Design reference only.** GPL-2.0 source is not approved for direct transplantation into the current MIT project. |
| [iSkyLIMS](https://github.com/BU-ISCIII/iskylims) | GPL-3.0; active public repository; genomics/NGS workflow; Django and external data storage | Traceable sample/project workflows, role separation, protected deployment configuration, operational install/upgrade practices | **Design reference only.** Its genomics scope and GPL-3.0 license make direct code reuse unsuitable here. |
| [Baobab LIMS](https://github.com/BaobabLims/baobab.lims) | GPL-3.0; repository's latest push observed in 2022 | Historical LIMS concepts and workflow patterns | **Do not transplant.** Stale maintenance signal and GPL-3.0 obligations. |
| [Bika LIMS legacy](https://github.com/bikalims/bika.lims.legacy) | Archived repository | Historical implementation reference only | **Do not adopt.** Archived legacy code is not an acceptable production dependency. |

### Project-specific conclusions

- BLS-Track is a specimen receipt/delivery and chain-of-custody system, not a replacement for a full national LIS/LIMS. Reuse research must preserve this boundary while keeping future Ministry of Health interoperability possible.
- OpenELIS Global 2 is the strongest domain reference in this initial review. Its MPL-2.0 license is materially different from the repository's MIT license; no source files have been copied from it.
- SENAITE, iSkyLIMS, and Baobab LIMS contain potentially useful workflow ideas, but their GPL licenses prevent casual code transplantation into this repository.
- The first direct reuse in this workstream is GitHub-native automation configuration (Dependabot and CodeQL), not copied clinical application code.

## GitHub-native free automation

The project should use available GitHub free capabilities wherever the repository/account plan permits:

- Dependabot version updates for backend Python, desktop Python, frontend npm, Docker, and GitHub Actions.
- Dependabot security alerts and security update PRs where enabled by repository settings.
- CodeQL scans for Python, JavaScript/TypeScript, and GitHub Actions.
- OpenSSF Scorecard on the default branch for supply-chain and repository security posture checks.
- GitHub Actions for CI, security checks, build validation, and release evidence, with least-privilege permissions and pinned action SHAs.
- Secret scanning and push protection where available for this public repository.
- Issues, pull requests, labels, milestones, and Projects for traceable engineering work.
- Release artifacts and SBOM/provenance evidence for reviewed releases.

Some security features are controlled by repository or organization settings and cannot be enabled by adding a workflow file alone. Verify their actual state in GitHub Settings → Code security and analysis. Do not store production secrets in repository variables or files; use protected GitHub Actions secrets/environments only when a deployment workflow is explicitly approved.

## Adoption record

No upstream clinical application code was copied as part of this initial review. The CodeQL workflow pins verified upstream action commit SHAs rather than mutable version tags. The CI workflow also pins checkout, setup-python, setup-node, and upload-artifact to verified release commit SHAs; artifact upload was moved to v7 to avoid the deprecated Node 20 runtime. OpenSSF Scorecard is pinned to its verified v2.6.0 commit. Dependabot configuration enables automated update proposals; updates remain subject to CI, compatibility review, and human approval before merge.


## Existing barcode and QR libraries already used by BLS-Track

These are existing dependencies in the repository, not newly copied source files:

| Upstream project | Project dependency | License observed | Role |
|---|---|---|---|
| [python-barcode](https://github.com/WhyNotHugo/python-barcode) | `python-barcode==0.15.1` | MIT | Linear barcode generation |
| [python-qrcode](https://github.com/lincolnloop/python-qrcode) | `qrcode==8.2` | BSD-3-Clause | QR generation |
| [zxing-js/browser](https://github.com/zxing-js/browser) | `@zxing/browser ^0.1.5` | MIT | Browser camera decoding |

The MIT/BSD terms are compatible with the repository's MIT distribution model when required notices are retained. Keep regression tests for barcode readability, Arabic labels, print quality, low-end Android cameras, and offline operation before upgrading these libraries.

## Additional GitHub security automation and provenance

| Upstream action | Pinned release | License / provenance | Use |
|---|---|---|---|
| [actions/checkout](https://github.com/actions/checkout) | v7.0.1 | MIT; verified commit SHA | CI and release checkout |
| [actions/setup-python](https://github.com/actions/setup-python) | v7.1.0 | MIT; verified commit SHA | Reproducible Python setup |
| [actions/setup-node](https://github.com/actions/setup-node) | v7.2.0 | MIT; verified commit SHA | Frontend CI |
| [actions/upload-artifact](https://github.com/actions/upload-artifact) | v7.0.2 | MIT; verified commit SHA | CI and release artifacts; Node 24 runtime |
| [github/codeql-action](https://github.com/github/codeql-action) | v4.39.7 | MIT; verified commit SHA | CodeQL analysis and SARIF upload |
| [ossf/scorecard-action](https://github.com/ossf/scorecard-action) | v2.6.0 | Apache-2.0; verified commit SHA | Repository supply-chain posture |
| [anchore/sbom-action](https://github.com/anchore/sbom-action) | v0.24.4 | Apache-2.0; verified commit SHA | CycloneDX SBOM and dependency snapshot |
| [actions/attest](https://github.com/actions/attest) | v4.2.2 | MIT; verified commit SHA | Signed release provenance and SBOM attestations |

### Branch protection boundary

The connected GitHub integration returned HTTP 403 when reading the `main` branch-protection endpoint. This work did **not** verify or change repository rulesets. The repository owner must confirm a ruleset for `main` that requires pull requests and the CI/CodeQL checks, blocks force-pushes and branch deletion, and limits bypass rights. If a second maintainer is available, require an independent approval; do not configure a review rule that makes a single-maintainer repository permanently unmergeable.

### Workflow cleanup

- Removed the lock-refresh workflow that granted `contents: write` and pushed generated lockfile changes directly into `feature/bls-track-specimen-v2`. Dependabot now proposes dependency changes as reviewable pull requests rather than writing into another developer's branch.
- Removed two unused GitHub Pages starter workflows. One uploaded the repository root as a Pages site, while the other deployed a Jekyll site; neither was an approved BLS-Track deployment path.
- The Windows release workflow now pins its actions, audits the documented Pillow exception only, generates a CycloneDX SBOM, and attaches signed provenance/SBOM attestations to tagged releases.
