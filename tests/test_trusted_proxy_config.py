"""Regression tests for the trusted reverse-proxy boundary."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_frontend_trusts_forwarded_client_ip_only_from_host_gateway():
    source = (ROOT / "frontend/nginx.conf").read_text(encoding="utf-8")

    assert "set_real_ip_from 172.29.240.1;" in source
    assert "real_ip_header X-Forwarded-For;" in source
    assert "real_ip_recursive on;" in source
    assert "proxy_set_header X-Forwarded-For $remote_addr;" in source
    assert "proxy_set_header X-Real-IP $remote_addr;" in source
    assert "proxy_set_header X-Forwarded-Proto https;" in source
    assert "$http_x_forwarded_for" not in source
    assert "$http_x_real_ip" not in source
    assert "$proxy_add_x_forwarded_for" not in source


def test_backend_trusts_only_the_static_frontend_proxy_address():
    source = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")

    assert "FORWARDED_ALLOW_IPS: ${FORWARDED_ALLOW_IPS:-172.29.240.10/32}" in source
    assert "ipv4_address: 172.29.240.10" in source
    assert "ipv4_address: 172.29.240.20" in source
    assert "subnet: 172.29.240.0/24" in source
    assert "gateway: 172.29.240.1" in source
    assert '"127.0.0.1:8080:80"' in source


def test_host_proxy_overwrites_forwarding_headers():
    source = (
        ROOT / "deploy/nginx/host-proxy.example.conf"
    ).read_text(encoding="utf-8")

    assert "proxy_set_header X-Forwarded-For $remote_addr;" in source
    assert "proxy_set_header X-Real-IP $remote_addr;" in source
    assert "proxy_set_header X-Forwarded-Proto https;" in source
    assert "$proxy_add_x_forwarded_for" not in source


def test_attachment_upload_proxy_limit_allows_backend_maximum_with_multipart_overhead():
    source = (ROOT / "frontend/nginx.conf").read_text(encoding="utf-8")
    location = source.split("location ~ ^/api/(v1/)?attachments/upload/?$ {", 1)[1].split("}", 1)[0]

    assert "client_max_body_size 51M;" in location
    assert "proxy_pass http://backend:8000;" in location


def test_host_proxy_upload_limit_allows_attachment_multipart_overhead():
    source = (ROOT / "deploy/nginx/host-proxy.example.conf").read_text(encoding="utf-8")

    assert "client_max_body_size 51M;" in source
