# Cloudflare Deployment Profile for BLS-Track
# ملف نشر Cloudflare لنظام BLS-Track

**Status:** Proposed deployment profile; no Cloudflare account or production zone has been configured by this change.  
**Scope:** Static Vue/PWA delivery and secure HTTP ingress to the Iraqi-hosted FastAPI origin.  
**Date:** 2026-12-24

## 1. Decision

Use Cloudflare selectively as an edge layer. Keep FastAPI, PostgreSQL, Valkey, audit records, specimen records, document storage and backup/DR under the approved Iraqi hosting authority.

Preferred pilot topology:

- `app.<approved-domain>`: Vue 3/PWA static assets, optionally deployed on Cloudflare Pages after build reproducibility and security review.
- `api.<approved-domain>`: FastAPI served from the Iraqi primary site through a remotely managed Cloudflare Tunnel.
- Private LAN users: access the approved internal application/API route directly; do not force local traffic through Cloudflare.
- PostgreSQL and Valkey: private container/network interfaces only; never publish them through public DNS, Tunnel or Access.
- Secondary site: separate recovery endpoint/tunnel. Do not attach primary and standby application instances as equal backends to one tunnel while the standby database is read-only.

This is a proposal. The real domain, zone ownership, DNS authority, public-sector approval and origin addresses must be supplied by the deployment operator before configuration.

## 2. Free-plan fit and limits

| Capability | Proposed use | Constraint / decision |
|---|---|---|
| DNS | Public app/API hostnames | Use only after domain and zone ownership are verified. |
| CDN / static assets | Vue build output | Cache versioned static assets only. |
| TLS | Browser-to-edge encryption | Enforce HTTPS and secure cookies. |
| DDoS protection | Edge network protection | Helpful layer; not a substitute for origin hardening. |
| Cloudflare Tunnel | Publish API without inbound origin ports | Available on all plans; outbound connector; no public origin IP required. |
| Pages | Host static PWA | Free limits include 500 builds/month, one concurrent build, 20-minute build timeout, 20,000 files/site and 25 MiB per asset. Static asset requests are free and unlimited. |
| Workers | Optional lightweight edge logic only | Free plan: 100,000 requests/day and 10 ms CPU per invocation. Do not proxy heavy API work or implement core business logic here. |
| Turnstile | Optional anti-automation challenge | Free plan supports up to 20 widgets; server-side token verification is mandatory. It is not MFA or authentication. |

Official references:
- https://developers.cloudflare.com/pages/platform/limits/
- https://developers.cloudflare.com/pages/functions/pricing/
- https://developers.cloudflare.com/workers/platform/limits/
- https://developers.cloudflare.com/tunnel/
- https://developers.cloudflare.com/turnstile/plans/

Limits and plan terms can change; re-check before go-live.

## 3. Security requirements

### API and browser

1. Use exact hostnames and explicit CORS origins. Do not use wildcard origins with credentialed requests.
2. Keep browser cookies Secure, HttpOnly and appropriately SameSite; preserve the application's CSRF protections.
3. Set `Cache-Control: no-store` for authenticated APIs, specimens, forms, user profiles, reports, attachments and all sensitive responses.
4. Add an explicit Cache Rule to bypass cache for `/api/*`, authentication, WebSocket and private document routes. Verify with response headers and cache tests.
5. Do not expose API documentation, detailed health output, metrics, admin routes or debug endpoints publicly.
6. Configure FastAPI trusted proxy headers only for the actual proxy path and trusted source ranges. Never trust arbitrary `X-Forwarded-For` values.
7. The current BLS trusted-proxy profile is designed for a host-level TLS proxy that overwrites forwarding headers and a frontend container that trusts only the fixed Docker gateway. Cloudflare Tunnel is NOT automatically compatible with this chain. Before enabling Tunnel, place a controlled host proxy in front of the container ingress, validate Cloudflare's connecting IP and client-IP header against maintained Cloudflare ranges, overwrite XFF at that host proxy, and run spoofed-header tests end-to-end. Do not broaden Uvicorn's trusted proxy list to all Cloudflare ranges or all private subnets.
7. Preserve the application's distributed Valkey-backed rate limiter. Do not rely on a Cloudflare Free-plan feature as the only API abuse control.
8. Turnstile, if enabled, must be verified server-side and must not replace MFA, rate limiting or account security.

### Origin and tunnel

- Run `cloudflared` as a restricted service account/container.
- Allow outbound connectivity required by Tunnel; close unsolicited inbound WAN access to the origin.
- Route only the required HTTP hostname to the local reverse proxy/API.
- Never publish PostgreSQL, Valkey, Docker socket, SSH, internal dashboards or backup endpoints.
- Store Tunnel credentials outside Git and outside public CI logs; rotate them under an approved procedure.
- The origin must reject direct untrusted traffic and accept forwarded client identity only from the trusted proxy chain.
- Do not assume Tunnel provides end-to-end application authorization; BLS authentication and authorization remain mandatory.

### Data sovereignty and privacy

Before any sensitive traffic is routed through Cloudflare, the responsible Iraqi authority must review the applicable data classification, processing terms, metadata exposure, jurisdiction and approval requirements. Minimize edge-visible metadata and never send patient identifiers, specimen payloads or documents to Workers, analytics or third-party challenge telemetry unless explicitly authorized.

## 4. Local continuity and disaster recovery

Cloudflare is not a dependency for internal operations:

- Facilities on the Directorate LAN use the internal service route when public Internet or Cloudflare is unavailable.
- The PWA may serve its installed shell and approved offline workflows, but local queue entries remain pending until acknowledged centrally.
- The standby site remains non-writable until the primary is fenced and the approved promotion runbook is executed.
- Do not place both primary and standby application origins behind one active tunnel configuration that could send writes to a read-only or stale standby.
- After promotion, switch the API hostname/tunnel route using the documented recovery runbook and validate database role, schema, authentication and custody operations.
- A DNS or tunnel route switch is not a substitute for database fencing, replication validation or recovery testing.

Cloudflare Tunnel documentation: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/

## 5. Rollout sequence

1. Verify domain ownership, zone control and public-sector authorization.
2. Create a staging hostname and a dedicated staging Tunnel.
3. Deploy a sanitized staging dataset only.
4. Deploy the static frontend to Pages from a protected deployment branch after CI.
5. Configure API Tunnel to the staging reverse proxy; do not route directly to PostgreSQL or Valkey.
6. Verify TLS, cookies, CSRF, CORS, cache bypass, trusted proxy handling, login/MFA and rate limits.
7. Simulate Cloudflare outage and public Internet outage; confirm LAN operations remain available.
8. Simulate origin loss and validate the separately managed DR process.
9. Record evidence, approve the production change and only then promote the release.

## 6. Explicit non-goals

- No migration of FastAPI to Workers.
- No migration of PostgreSQL to D1.
- No public exposure of private databases or internal services.
- No reliance on Cloudflare for local LAN continuity, authoritative identity, audit history, backups or disaster recovery.
- No production deployment or DNS change from this document.

## 7. Acceptance checklist

- [ ] Domain and DNS ownership verified.
- [ ] Iraqi data-governance approval recorded.
- [ ] Static assets only are cached.
- [ ] All authenticated and sensitive responses bypass cache.
- [ ] HTTPS, secure cookies and CSRF tests pass.
- [ ] CORS is explicit and credential-safe.
- [ ] Trusted proxy configuration is restricted.
- [ ] Tunnel credentials are protected and rotation documented.
- [ ] Database and Valkey have no public route.
- [ ] LAN remains functional with Cloudflare/public Internet unavailable.
- [ ] DR failover is tested independently of Cloudflare.
- [ ] Monitoring, logs and incident ownership are documented.

**Current status:** proposed only. No zone, Tunnel, Pages project, DNS record or production origin has been created or changed by this document.
