# BLS-Track UI Modernization Standard

## Scope

This standard governs the Vue 3 Progressive Web App used for BLS-Track specimen registration, shipment custody, receipt, forms, organization administration, reporting and device workflows. It does not change laboratory acceptance rules, specimen state transitions, authorization policy, or clinical form content.

## Design principles

1. Arabic-first RTL with complete English LTR parity; layout must use logical CSS properties where practical.
2. Operational clarity before decoration. Critical specimen state, custody owner, pending synchronization and exception status must be visible without relying on color alone.
3. Mobile-first responsive behavior for phones, tablets and desktop workstations, including low-resolution institutional displays.
4. Accessible controls: semantic landmarks, visible keyboard focus, programmatic labels, adequate contrast, reduced-motion support and touch targets of at least 44 CSS pixels for primary actions.
5. Resilient states: loading, empty, error, offline, pending sync, permission denied and retry states must be explicit.
6. No clinical decision or custody confirmation may be implied by a purely visual state. Server confirmation remains authoritative.

## Semantic tokens

The canonical tokens live in `frontend/src/styles/main.css`.

- Brand: `--bls-brand-950` through `--bls-brand-50`.
- Status: `--bls-success`, `--bls-warning`, `--bls-danger`, `--bls-info` and their background tokens.
- Surfaces: `--bls-surface`, `--bls-surface-subtle`, `--bls-border-strong`.
- Shape and elevation: `--bls-radius-*`, `--bls-shadow-card`, `--bls-shadow-floating`.
- Focus: `--bls-focus-ring`.

Prefer semantic tokens over one-off hex values in new components. Existing Tailwind classes remain supported during gradual migration; do not mass-rewrite stable pages without visual and regression testing.

## Shared component classes

- `.bls-panel`: neutral surface panel.
- `.bls-page-header`, `.bls-page-title`, `.bls-page-description`: page hierarchy.
- `.bls-table-wrap`, `.bls-table`: horizontally resilient data tables with sticky headers.
- `.bls-status` with `--success`, `--warning`, `--danger`, `--info`, or `--neutral`: textual status indicator.
- Existing `.gov-card`, `.gov-btn`, `.gov-input`, `.gov-select` remain supported and are progressively aligned to the token system.

## Page-level requirements

### Dashboard
- Show only actionable KPIs in the first viewport.
- Distinguish specimen totals, shipment totals and exception queues.
- Include date range and last successful refresh time.
- Empty and stale-data states must be explicit.

### Specimens and shipments
- Keep specimen identity and current custody organization visible.
- Preserve audit chronology and server-authoritative state.
- Tables must support small screens without hiding critical fields; use cards or deliberate horizontal scrolling.
- Offline queue entries must be visually distinct from server-confirmed records.

### Form templates
- Distinguish draft, published and retired versions.
- Show template version and approval state.
- Never imply clinical approval for draft forms.
- Do not permit unsafe HTML or script-driven fields.

### Organizations, users and security
- Show the user's current scope and effective permissions.
- Destructive or security-sensitive actions require explicit confirmation and audit.
- MFA and device trust indicators must not be represented as active until backend enforcement exists.

### Reports
- Label date ranges, filters, timezone and data freshness.
- Provide accessible chart summaries and tabular alternatives.
- Exports must respect the same server-side authorization scope.

## Quality gates

Every UI pull request must pass:

- `npm ci --ignore-scripts`
- `npm run test:unit`
- `npm run build`
- `npm audit --audit-level=high`
- Manual RTL and LTR review at 320, 375, 768, 1024 and 1440 CSS-pixel viewport widths.
- Keyboard-only navigation and visible-focus review.
- Reduced-motion and high-contrast checks.
- Regression review for offline queue, specimen state display, permissions and error handling.

Targets: Lighthouse Accessibility >= 95 and Performance >= 90 on a documented reference device/network profile. These are targets, not claims of current measured results.

## Rollout sequence

1. Establish semantic tokens and shared page primitives.
2. Improve global shell and navigation, including responsive behavior.
3. Modernize dashboard and specimen/shipment workflows.
4. Modernize dynamic forms, organization/user administration and reports.
5. Complete device-specific, offline and accessibility verification.
6. Promote only after CI and product-owner review; this UI work does not authorize production deployment or clinical form approval.
