# Trusted Proxy Chain — Production Contract

## Required request path

1. The host-level TLS reverse proxy is the only public ingress.
2. It MUST overwrite `X-Forwarded-For` and `X-Real-IP` with its actual TCP peer address. It must set `X-Forwarded-Proto: https`. A reference Nginx configuration is in `deploy/nginx/host-proxy.example.conf`.
3. The frontend container trusts forwarded client-IP headers only from Docker gateway `172.29.240.1`. It normalizes the address and forwards only `$remote_addr` to FastAPI.
4. Uvicorn trusts proxy headers only from frontend address `172.29.240.10/32`. The backend address is `172.29.240.20`.

## Fixed Docker network

Production Compose reserves `172.29.240.0/24` for `app_net`, with gateway `.1`, frontend `.10`, and backend `.20`. PostgreSQL and Valkey remain on the isolated `data_net`.

**Deployment preflight is mandatory:** verify that `172.29.240.0/24` does not overlap the host LAN, VPN, other Docker networks, Kubernetes networks, or routed institutional subnets. If it overlaps, choose a non-overlapping private subnet and update all four addresses, Uvicorn's allowlist, Nginx trust, and regression tests together. Do not deploy with a partially changed address plan.

## Cloudflare / Tunnel caveat

This contract describes a host-level TLS proxy as the public ingress. It does not automatically trust Cloudflare source ranges or a Cloudflare Tunnel container. If Cloudflare is placed in front, the host proxy must first validate and normalize Cloudflare's client-IP header using maintained Cloudflare IP ranges, then overwrite XFF for the container frontend. Never add all Cloudflare ranges or an entire private network to Uvicorn's trusted proxy list as a shortcut. A tunnel container connected directly to `app_net` requires a separately designed and tested trust chain.

## Operational validation before production

- Run `docker compose -f docker-compose.prod.yml config` with production-like environment variables.
- Run `nginx -t` inside the built frontend image.
- Confirm the frontend and backend static IPs and the actual source address observed by frontend Nginx.
- Send a forged X-Forwarded-For value from an untrusted client and verify the application audit/logging records the actual client IP, not the forged value.
- Verify direct access to the frontend is unavailable from public interfaces; Compose publishes it only on loopback.
- Re-run these checks after any proxy, Docker, Cloudflare, VPN, or network topology change.

Static tests do not replace live ingress validation. This change is not production certification.
