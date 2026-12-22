"""Tests for the high-level MiniVPN client controller."""

import threading

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.connection import accept_client
from network.packet_loop import PacketLoop
from network.transport import UDPTransport
from network.tun import MemoryTUN
from network.vpn_client import (
    VPNClient,
    VPNClientError,
    VPNClientStatus,
)


def _start_server(server_transport, client_identity):
    """Accept one authenticated test client in a background thread."""
    server_identity = Ed25519PrivateKey.generate()
    result = {}

    def accept_connection():
        try:
            result["connection"] = accept_client(
                server_transport,
                {"test-client": client_identity.public_key()},
                server_identity,
            )
        except Exception as error:
            result["error"] = error

    thread = threading.Thread(target=accept_connection)
    thread.start()
    return server_identity, result, thread


def test_client_connects_and_forwards_synthetic_packets():
    client_transport = UDPTransport(timeout=0.1)
    server_transport = UDPTransport(timeout=0.1)
    client_tun = MemoryTUN()
    server_tun = MemoryTUN()
    client_identity = Ed25519PrivateKey.generate()

    try:
        server_identity, result, thread = _start_server(
            server_transport,
            client_identity,
        )
        client = VPNClient(
            client_transport,
            client_tun,
            server_transport.local_address,
            "test-client",
            client_identity,
            server_identity.public_key(),
            idle_timeout=None,
        )
        client.connect()

        thread.join(timeout=2.0)
        assert not thread.is_alive()
        assert "error" not in result

        peer_address, server_session = result["connection"]
        assert peer_address == client_transport.local_address
        server_loop = PacketLoop(
            server_transport,
            server_tun,
            server_session,
            client_transport.local_address,
            idle_timeout=None,
        )
        server_loop.start()

        outgoing = b"synthetic packet from client"
        client_tun.inject_packet(outgoing)
        assert server_tun.read_written_packet(timeout=2.0) == outgoing

        incoming = b"synthetic packet from server"
        server_tun.inject_packet(incoming)
        assert client_tun.read_written_packet(timeout=2.0) == incoming

        assert client.status == VPNClientStatus.CONNECTED
        assert client.health.is_healthy
        assert client.stats.packets_sent == 1
        assert client.stats.packets_received == 1

        client.disconnect()
        server_loop.stop()

        assert client.status == VPNClientStatus.DISCONNECTED
        assert client.error is None
        server_session.close()
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()


def test_client_rejects_duplicate_connection():
    client_transport = UDPTransport(timeout=0.1)
    server_transport = UDPTransport(timeout=0.1)
    client_tun = MemoryTUN()
    client_identity = Ed25519PrivateKey.generate()

    try:
        server_identity, result, thread = _start_server(
            server_transport,
            client_identity,
        )
        client = VPNClient(
            client_transport,
            client_tun,
            server_transport.local_address,
            "test-client",
            client_identity,
            server_identity.public_key(),
            idle_timeout=None,
        )
        client.connect()
        thread.join(timeout=2.0)
        assert not thread.is_alive()
        assert "error" not in result

        with pytest.raises(VPNClientError, match="already connected"):
            client.connect()

        client.disconnect()
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def test_client_disconnect_is_safe_before_connecting():
    transport = UDPTransport(timeout=0.1)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    try:
        client = VPNClient(
            transport,
            tun,
            ("127.0.0.1", 9000),
            "test-client",
            identity,
            server_identity.public_key(),
        )

        assert client.status == VPNClientStatus.DISCONNECTED
        assert client.stats is None
        assert client.health is None

        client.disconnect()
        assert client.status == VPNClientStatus.DISCONNECTED
    finally:
        transport.close()
        tun.close()


def test_client_rejects_non_loopback_server():
    transport = UDPTransport(timeout=0.1)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    try:
        with pytest.raises(VPNClientError, match="loopback"):
            VPNClient(
                transport,
                tun,
                ("192.0.2.10", 9000),
                "test-client",
                identity,
                server_identity.public_key(),
            )
    finally:
        transport.close()
        tun.close()


def test_client_rejects_invalid_timing_options():
    transport = UDPTransport(timeout=0.1)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    try:
        for timeout in (0, -1, True, float("inf")):
            with pytest.raises(VPNClientError):
                VPNClient(
                    transport,
                    tun,
                    ("127.0.0.1", 9000),
                    "test-client",
                    identity,
                    server_identity.public_key(),
                    idle_timeout=timeout,
                )

        with pytest.raises(VPNClientError, match="Poll interval"):
            VPNClient(
                transport,
                tun,
                ("127.0.0.1", 9000),
                "test-client",
                identity,
                server_identity.public_key(),
                poll_interval=0,
            )
    finally:
        transport.close()
        tun.close()


def test_client_reports_error_when_handshake_fails():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    try:
        client = VPNClient(
            transport,
            tun,
            ("127.0.0.1", 9000),
            "test-client",
            identity,
            server_identity.public_key(),
        )

        with pytest.raises(VPNClientError, match="establish"):
            client.connect()

        assert client.status == VPNClientStatus.ERROR
        assert client.error is not None
    finally:
        transport.close()
        tun.close()
