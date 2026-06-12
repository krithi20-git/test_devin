"""Shared pytest fixtures, config loading, and network helpers."""
from __future__ import annotations

import os
import re
import socket
import ssl
import datetime as dt
from pathlib import Path
from typing import Any, Optional

import pytest
import requests
import yaml

from boomi_client import BoomiClient, BoomiError

CONFIG_PATH_ENV = "BOOMI_AUTOMATION_CONFIG"
_ENV_REF = re.compile(r"\$\{([^}]+)\}")


def _resolve_env(value: Any) -> Any:
    """Replace ${VAR} references in strings with environment values."""
    if isinstance(value, str):
        return _ENV_REF.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, dict):
        return {k: _resolve_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env(v) for v in value]
    return value


@pytest.fixture(scope="session")
def config() -> dict:
    path = os.environ.get(CONFIG_PATH_ENV)
    if path:
        cfg_file = Path(path)
    else:
        here = Path(__file__).parent
        cfg_file = here / "config.yaml"
        if not cfg_file.exists():
            cfg_file = here / "config.example.yaml"
    with open(cfg_file) as f:
        raw = yaml.safe_load(f) or {}
    return _resolve_env(raw)


@pytest.fixture(scope="session")
def boomi(config: dict) -> Optional[BoomiClient]:
    """AtomSphere client, or None (tests that need it will skip)."""
    atom = config.get("atomsphere", {})
    user = os.environ.get("BOOMI_USER", "")
    password = os.environ.get("BOOMI_PASSWORD", "")
    account = atom.get("account_id") or os.environ.get("BOOMI_ACCOUNT", "")
    base = atom.get("base_url", "https://api.boomi.com")
    if not (user and password and account):
        return None
    try:
        return BoomiClient(base, account, user, password)
    except BoomiError:
        return None


# ----------------------------------------------------------------------
# Network / TLS helpers (used by gateway tests)
# ----------------------------------------------------------------------
def http_get(url: str, verify: bool = True, headers: Optional[dict] = None,
             timeout: int = 20, allow_redirects: bool = True) -> requests.Response:
    return requests.get(
        url, verify=verify, headers=headers or {},
        timeout=timeout, allow_redirects=allow_redirects,
    )


def tcp_open(host: str, port: int, timeout: int = 5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def tls_cert_info(host: str, port: int = 443, timeout: int = 10) -> dict:
    """Returns peer certificate dict for a successful TLS handshake."""
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ssock:
            return ssock.getpeercert()


def tls_protocol_supported(host: str, port: int, protocol: int,
                           timeout: int = 10) -> bool:
    """Try to handshake using a specific TLS protocol version constant."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        ctx.minimum_version = protocol
        ctx.maximum_version = protocol
    except (ValueError, AttributeError):
        return False
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host):
                return True
    except (ssl.SSLError, OSError):
        return False


def host_port_from_url(url: str, default_port: int = 443) -> tuple[str, int]:
    from urllib.parse import urlparse
    p = urlparse(url)
    host = p.hostname or ""
    port = p.port or (443 if p.scheme == "https" else 80)
    return host, port


def utcnow_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# convenience skips ----------------------------------------------------
def require(value: Any, reason: str) -> Any:
    if not value:
        pytest.skip(reason)
    return value
