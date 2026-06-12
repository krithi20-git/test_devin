"""Automated Boomi API Gateway verification tests (internal + external).

Maps to the API Gateway test matrix (TC-COM / TC-INT / TC-EXT / TC-SEC).
Endpoints not present in config are skipped. Manual/UI cases are skipped.
"""
from __future__ import annotations

import os
import ssl

import pytest

from conftest import (
    host_port_from_url,
    http_get,
    require,
    tcp_open,
    tls_cert_info,
    tls_protocol_supported,
)

pytestmark = pytest.mark.gateway


_TLS_CONSTS = {
    "TLSv1": getattr(ssl.TLSVersion, "TLSv1", None),
    "TLSv1.1": getattr(ssl.TLSVersion, "TLSv1_1", None),
    "TLSv1.2": getattr(ssl.TLSVersion, "TLSv1_2", None),
    "TLSv1.3": getattr(ssl.TLSVersion, "TLSv1_3", None),
}


# parametrize the common tests across both gateway flavours -------------
def _gw(config, side):
    gw = config.get("gateway", {}).get(side, {})
    base = gw.get("base_url")
    if not base:
        pytest.skip(f"gateway.{side}.base_url not set")
    return gw


def _api_key(side):
    env_name = f"GATEWAY_{side.upper()}_API_KEY"
    return os.environ.get(env_name, "")


SIDES = ["internal", "external"]


# ---- TC-COM-02 : ports / TCP ----------------------------------------
@pytest.mark.parametrize("side", SIDES)
def test_com02_listener_port_open(config, side):
    gw = _gw(config, side)
    host, port = host_port_from_url(gw["base_url"])
    assert tcp_open(host, port), f"{side} gateway {host}:{port} not reachable"


# ---- TC-COM-03 : health endpoint ------------------------------------
@pytest.mark.parametrize("side", SIDES)
def test_com03_health_endpoint(config, side):
    gw = _gw(config, side)
    url = gw["base_url"].rstrip("/") + gw.get("health_path", "/")
    resp = http_get(url, verify=True, allow_redirects=True)
    # any HTTP response means the listener is alive; gateways often 404 on /
    assert resp.status_code < 500, f"health check returned {resp.status_code}"


# ---- TC-COM-04 : TLS handshake + cert matches host ------------------
@pytest.mark.parametrize("side", SIDES)
def test_com04_tls_handshake_valid_cert(config, side):
    gw = _gw(config, side)
    host, port = host_port_from_url(gw["base_url"])
    if port != 443 and gw["base_url"].startswith("http://"):
        pytest.skip("non-TLS endpoint")
    cert = tls_cert_info(host, port)
    assert cert, "No peer certificate returned"
    # validate host present in subjectAltName
    sans = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]
    cn = ""
    for rdn in cert.get("subject", ()):
        for k, v in rdn:
            if k == "commonName":
                cn = v
    names = set(sans) | ({cn} if cn else set())
    matched = any(host == n or (n.startswith("*.") and host.endswith(n[1:]))
                  for n in names)
    assert matched, f"cert names {names} do not match host {host}"


# ---- TC-COM-05 / TC-SEC-07 : weak TLS disabled ----------------------
@pytest.mark.parametrize("side", SIDES)
def test_com05_weak_tls_disabled(config, side):
    gw = _gw(config, side)
    host, port = host_port_from_url(gw["base_url"])
    weak = config.get("gateway", {}).get("common", {}).get(
        "weak_tls_protocols", ["TLSv1", "TLSv1.1"]
    )
    enabled = []
    for proto in weak:
        const = _TLS_CONSTS.get(proto)
        if const is None:
            continue
        if tls_protocol_supported(host, port, const):
            enabled.append(proto)
    assert not enabled, f"Weak TLS protocols still enabled: {enabled}"


# ---- TC-COM-06 : invoke published API -------------------------------
@pytest.mark.parametrize("side", SIDES)
def test_com06_invoke_api(config, side):
    gw = _gw(config, side)
    url = gw["base_url"].rstrip("/") + gw.get("api_path", "/")
    headers = {}
    key = _api_key(side)
    if key:
        headers[gw.get("api_key_header", "Authorization")] = key
    resp = http_get(url, verify=True, headers=headers)
    assert resp.status_code < 400, (
        f"{side} API call returned {resp.status_code}: {resp.text[:200]}"
    )


# ---- TC-COM-07 : auth enforcement -----------------------------------
@pytest.mark.parametrize("side", SIDES)
def test_com07_auth_enforced(config, side):
    gw = _gw(config, side)
    secured = gw.get("secured_api_path")
    if not secured:
        pytest.skip(f"gateway.{side}.secured_api_path not set")
    url = gw["base_url"].rstrip("/") + secured
    resp = http_get(url, verify=True)  # no creds
    assert resp.status_code in (401, 403), (
        f"Unauthenticated call returned {resp.status_code}, expected 401/403"
    )


# ---- TC-EXT-06 : HTTP -> HTTPS redirect (external) ------------------
def test_ext06_http_redirects_to_https(config):
    gw = _gw(config, "external")
    https_base = gw["base_url"].rstrip("/")
    if not https_base.startswith("https://"):
        pytest.skip("external base_url is not https")
    http_url = "http://" + https_base[len("https://"):] + gw.get("api_path", "/")
    try:
        resp = http_get(http_url, verify=True, allow_redirects=False, timeout=15)
    except Exception:
        pytest.skip("Plain HTTP not reachable (acceptable: HTTP disabled)")
    assert resp.status_code in (301, 302, 307, 308) or resp.status_code >= 400, (
        f"HTTP did not redirect/refuse; got {resp.status_code}"
    )
    if resp.status_code in (301, 302, 307, 308):
        assert resp.headers.get("Location", "").startswith("https://")


# ---- TC-EXT-07 : security headers (external) ------------------------
def test_ext07_security_headers(config):
    gw = _gw(config, "external")
    url = gw["base_url"].rstrip("/") + gw.get("health_path", "/")
    resp = http_get(url, verify=True)
    assert any(h.lower() == "strict-transport-security" for h in resp.headers), (
        "HSTS header (Strict-Transport-Security) missing on external endpoint"
    )


# ---- TC-EXT-12 : admin endpoints not exposed externally -------------
def test_ext12_admin_endpoints_blocked(config):
    gw = _gw(config, "external")
    forbidden = gw.get("forbidden_admin_paths") or []
    if not forbidden:
        pytest.skip("No external.forbidden_admin_paths configured")
    base = gw["base_url"].rstrip("/")
    exposed = []
    for path in forbidden:
        try:
            resp = http_get(base + path, verify=True, timeout=15)
        except Exception:
            continue  # unreachable == good
        if resp.status_code < 400:
            exposed.append((path, resp.status_code))
    assert not exposed, f"Admin paths reachable externally: {exposed}"


# ---- TC-EXT-05 : only allowed ports open externally -----------------
def test_ext05_only_allowed_ports(config):
    gw = _gw(config, "external")
    host, _ = host_port_from_url(gw["base_url"])
    allowed = set(gw.get("allowed_external_ports", [443]))
    # probe a small set of sensitive ports that should NOT be open externally
    sensitive = [22, 80, 8080, 9090, 9988]  # 80 may be allowed for redirect
    open_unexpected = [
        p for p in sensitive
        if p not in allowed and p != 80 and tcp_open(host, p, timeout=3)
    ]
    assert not open_unexpected, (
        f"Unexpected open ports externally: {open_unexpected}"
    )


# ---- TC-SEC-05 : unknown route returns 404 --------------------------
@pytest.mark.parametrize("side", SIDES)
def test_sec05_unknown_route_404(config, side):
    gw = _gw(config, side)
    url = gw["base_url"].rstrip("/") + "/__definitely_not_a_real_path__xyz"
    resp = http_get(url, verify=True)
    assert resp.status_code in (401, 403, 404), (
        f"Unknown route returned {resp.status_code}"
    )


# ---- Manual / environment-specific checks ---------------------------
@pytest.mark.manual
@pytest.mark.skip(reason="Manual/infra: WAF behaviour validated in non-prod with security team")
def test_ext04_waf_manual():
    """TC-EXT-04: WAF/DMZ inspection — validate with security team in non-prod."""


@pytest.mark.manual
@pytest.mark.skip(reason="Manual: developer portal listing is a visual/UI check")
def test_ext09_dev_portal_manual():
    """TC-EXT-09: External developer portal lists only intended APIs."""
