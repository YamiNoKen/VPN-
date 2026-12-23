"""Tests for the high-level MiniVPN server controller."""

import time

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.transport import UDPTransport
from network.tun import MemoryTUN
from network.vpn_client import VPNClient
from network.vpn_server import (
    VPNServer,
    VPNServerError,
    VPNServerStatus,
)


def test_server_accepts_client_and_forwards_synthetic_packets():
    server_transport = UDPTransport(timeout=0.05)
    client_transport = UDPTransport(timeout=0.1)
    server_tun = MemoryTUN()
    client_tun = MemoryTUN()
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    server = VPNServer(
        server_transport,
        server_tun,
        {"test-client": client_identity.public_key()},
        server_identity,
        idle_timeout=None,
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

    try:
        server.start()
        assert server.status == VPNServerStatus.LISTENING
        client.connect()

        deadline = time.monotonic() + 2.0
        while server.status != VPNServerStatus.CONNECTED:
            if time.monotonic() >= deadline:
                pytest.fail("Server did not establish the client session.")
            time.sleep(0.01)

        outgoing = b"synthetic packet from client"
        client_tun.inject_packet(outgoing)
        assert server_tun.read_written_packet(timeout=2.0) == outgoing

        incoming = b"synthetic packet from server"
        server_tun.inject_packet(incoming)
        assert client_tun.read_written_packet(timeout=2.0) == incoming

        assert server.health.is_healthy
        assert server.stats.packets_sent == 1
        assert server.stats.packets_received == 1

        client.disconnect()
        server.stop()
        assert server.status == VPNServerStatus.STOPPED
    finally:
        client.disconnect()
        server.stop()
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()


def test_server_rejects_duplicate_start():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    client_identity = Ed25519PrivateKey.generate()
    server = VPNServer(
        transport,
        tun,
        {"test-client": client_identity.public_key()},
        identity,
    )

    try:
        server.start()
        with pytest.raises(VPNServerError, match="already running"):
            server.start()
    finally:
        server.stop()
        transport.close()
        tun.close()


def test_server_can_stop_before_a_client_connects():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    client_identity = Ed25519PrivateKey.generate()
    server = VPNServer(
        transport,
        tun,
        {"test-client": client_identity.public_key()},
        identity,
    )

    try:
        server.start()
        server.stop()
        assert server.status == VPNServerStatus.STOPPED
        assert server.stats is None
    finally:
        transport.close()
        tun.close()


def test_server_rejects_missing_authorized_clients():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()

    try:
        with pytest.raises(VPNServerError, match="authorized client"):
            VPNServer(transport, tun, {}, identity)
    finally:
        transport.close()
        tun.close()


def test_server_rejects_invalid_timing_options():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    identity = Ed25519PrivateKey.generate()
    client_identity = Ed25519PrivateKey.generate()

    try:
        for timeout in (0, -1, True, float("inf")):
            with pytest.raises(VPNServerError):
                VPNServer(
                    transport,
                    tun,
                    {"test-client": client_identity.public_key()},
                    identity,
                    idle_timeout=timeout,
                )

        with pytest.raises(VPNServerError, match="Poll interval"):
            VPNServer(
                transport,
                tun,
                {"test-client": client_identity.public_key()},
                identity,
                poll_interval=0,
            )
    finally:
        transport.close()
        tun.close()


def test_server_rejects_invalid_key_configuration():
    transport = UDPTransport(timeout=0.05)
    tun = MemoryTUN()
    client_identity = Ed25519PrivateKey.generate()

    try:
        with pytest.raises(VPNServerError, match="private key"):
            VPNServer(
                transport,
                tun,
                {"test-client": client_identity.public_key()},
                object(),
            )
    finally:
        transport.close()
        tun.close()


def test_server_restart_accepts_client_after_stale_packets():
    server_transport = UDPTransport(timeout=0.05)
    client_transport = UDPTransport(timeout=0.1)
    server_tun = MemoryTUN()
    client_tun = MemoryTUN()
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    server = VPNServer(
        server_transport,
        server_tun,
        {"test-client": client_identity.public_key()},
        server_identity,
        idle_timeout=None,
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

    try:
        server.start()
        client.connect()

        deadline = time.monotonic() + 2.0
        while server.status != VPNServerStatus.CONNECTED:
            if time.monotonic() >= deadline:
                pytest.fail("Initial client session was not established.")
            time.sleep(0.01)

        client.disconnect()
        server.stop()

        client_transport.send(
            b"stale server response",
            server_transport.local_address,
        )
        server_transport.send(
            b"stale client response",
            client_transport.local_address,
        )

        server.start()
        client.connect()

        deadline = time.monotonic() + 2.0
        while server.status != VPNServerStatus.CONNECTED:
            if time.monotonic() >= deadline:
                pytest.fail("Server did not accept the reconnected client.")
            time.sleep(0.01)

        packet = b"packet after server restart"
        client_tun.inject_packet(packet)
        assert server_tun.read_written_packet(timeout=2.0) == packet
    finally:
        client.disconnect()
        server.stop()
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()
