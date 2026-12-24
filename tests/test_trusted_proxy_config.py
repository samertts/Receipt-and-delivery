"""Regression tests for the production reverse-proxy trust boundary."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nginx_only_accepts_forwarded_client_ip_from_docker_gateway():
    source = (ROOT / "frontend/nginx.conf").read_text(encoding="utf-8")

    assert "set_real_ip_from 172.29.240.1;" in source
    assert "real_ip_header X-Forwarded-For;" in source
    assert "real_ip_recursive on;" in source
    assert "proxy_set_header X-Forwarded-For $remote_addr;" in source
    assert "proxy_set_header X-Real-IP $remote_addr;" in source
    assert "$http_x_forwarded_for" not in source
    assert "$proxy_add_x_forwarded_for" not in source


def test_backend_trusts_only_the_static_frontend_proxy_address():
    source = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")

    assert "FORWARDED_ALLOW_IPS: ${FORWARDED_ALLOW_IPS:-172.29.240.10/32}" in source
    assert "ipv4_address: 172.29.240.10" in source
    assert "ipv4_address: 172.29.240.20" in source
    assert "subnet: 172.29.240.0/24" in source
    assert "gateway: 172.29.240.1" in source


def test_host_proxy_example_overwrites_untrusted_forwarding_headers():
    source = (
        ROOT / "deploy/nginx/host-proxy.example.conf"
    ).read_text(encoding="utf-8")

    assert "proxy_set_header X-Forwarded-For $remote_addr;" in source
    assert "proxy_set_header X-Real-IP $remote_addr;" in source
    assert "proxy_set_header X-Forwarded-Proto https;" in source
    assert "$proxy_add_x_forwarded_for" not in source
