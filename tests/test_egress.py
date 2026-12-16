"""Records every socket connection while the API handles search, compare, occupation and health, and asserts none leaves loopback.

This tests the request paths it exercises against a stub. It does not prove the absence of network access in the build or in the model loader.
"""
from __future__ import annotations

import ipaddress
import socket

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings
from app.state import build_runtime, get_runtime

UNREACHABLE = ("203.0.113.7", 443)  # TEST-NET-3: never a real host


def is_local(family: int, address) -> bool:
    if family == getattr(socket, "AF_UNIX", object()):
        return True
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, bytes):
        host = host.decode("utf-8", errors="replace")
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture
def connections(monkeypatch):
    """Every (family, address) passed to connect or create_connection; non-loopback attempts are refused."""
    seen: list[tuple[int, object]] = []
    real_connect = socket.socket.connect
    real_create = socket.create_connection

    def connect(self, address):
        seen.append((self.family, address))
        if not is_local(self.family, address):
            raise ConnectionRefusedError("blocked by test_egress")
        return real_connect(self, address)

    def create_connection(address, *args, **kwargs):
        seen.append((socket.AF_INET, address))
        if not is_local(socket.AF_INET, address):
            raise ConnectionRefusedError("blocked by test_egress")
        return real_create(address, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    return seen


@pytest.fixture
def client(stub_embedder):
    app.dependency_overrides[get_runtime] = lambda: build_runtime(get_settings(), api=stub_embedder)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_recorder_sees_a_non_loopback_attempt(connections):
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection(UNREACHABLE, timeout=1)
    with pytest.raises(ConnectionRefusedError):
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(UNREACHABLE)
    assert [addr for _, addr in connections] == [UNREACHABLE, UNREACHABLE]
    assert not any(is_local(fam, addr) for fam, addr in connections)


def test_api_paths_open_no_connection_off_the_machine(client, connections, stub_embedder):
    responses = [
        client.post("/api/search", json={"q": "occ:9003.0200", "compare": False}),
        client.post("/api/search", json={"q": "a query nobody cached", "compare": False}),
        client.post("/api/search", json={"q": "occ:9003.0200", "compare": True}),
        client.get("/api/occupation/9002.0300"),
        client.get("/api/health"),
    ]
    assert [r.status_code for r in responses] == [200, 200, 200, 200, 200]
    assert stub_embedder.calls, "the stub embedder was never used, so the cache-miss path was not exercised"
    off_machine = [(fam, addr) for fam, addr in connections if not is_local(fam, addr)]
    assert off_machine == []
