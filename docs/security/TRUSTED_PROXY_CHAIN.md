# Trusted Reverse-Proxy Chain — Production Deployment Contract

## Trust chain

The production topology has two proxy hops:

1. The host-level TLS reverse proxy is the public ingress. It MUST overwrite, not append, `X-Forwarded-For` using its actual TCP peer address. It must set `X-Real-IP` to the same address and `X-Forwarded-Proto` to `https`. A sample configuration is provided in `deploy/nginx/host-proxy.example.conf`.
2. The containerized Nginx frontend trusts forwarded client IP data only from the fixed Docker host gateway `172.29.240.1`. It normalizes the client address and forwards only the normalized `$remote_addr` to FastAPI.
3. FastAPI/Uvicorn trusts proxy headers only from the static frontend container address `172.29.240.10/32`; the backend container uses `172.29.240.20`.

The production Compose `app_net` therefore has a fixed subnet `172.29.240.0/24`, gateway `172.29.240.1`, frontend `.10`, and backend `.20`. If the subnet is changed, update the Nginx trust entry, static container addresses, backend `FORWARDED_ALLOW_IPS` and regression tests together.

## Required host configuration

- Publish the public TLS virtual host on the host reverse proxy only.
- Proxy to `http://127.0.0.1:8080`; do not expose the container port on a public interface.
- Overwrite `X-Forwarded-For`, `X-Real-IP`, and `X-Forwarded-Proto` exactly as shown in the example. Never pass client-supplied values through and never use `$proxy_add_x_forwarded_for` at this trust boundary.
- Do not create a second public path directly to the containerized Nginx.
- Restrict host administration and local access to the published loopback port.

## Validation

The static regression tests assert the trusted gateway, fixed frontend/backend IPs, exact Uvicorn allowlist and overwrite-only forwarding behavior. Before production, additionally run a live ingress test:

1. Send a request with forged `X-Forwarded-For`, `X-Real-IP` and `X-Forwarded-Proto` values.
2. Confirm the API rate-limit key and security log use the actual source address observed by the host reverse proxy, not the forged value.
3. Confirm direct access to the container port from a non-local network is impossible.
4. Confirm the API sees HTTPS for secure-cookie behavior and that browser login/CSRF still succeeds.
5. Repeat with the approved Cloudflare/Tunnel path, if enabled, and explicitly configure the host proxy's trusted Cloudflare source ranges before trusting Cloudflare client-IP headers.

## Important limitation

The fixed Docker gateway address is trusted because the frontend port is published on loopback and the host-level reverse proxy is the only approved ingress. A host administrator or another local process can reach that loopback port; host access is therefore part of the trusted computing base. Do not expose the frontend port beyond loopback or add another proxy without revisiting this trust model.
