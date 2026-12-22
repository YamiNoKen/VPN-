"""Tests for the continuous isolated packet-processing loop."""

import threading

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.connection import accept_client, connect_client
from network.packet_loop import PacketLoop, PacketLoopError
from network.transport import UDPTransport
from network.tun import MemoryTUN


def _create_sessions(client_transport, server_transport):
    """Complete a local handshake and return both directional sessions."""
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    server_result = {}

    def run_server_handshake():
        try:
            server_result["connection"] = accept_client(
                server_transport,
                {"client1": client_identity.public_key()},
                server_identity,
            )
        except Exception as error:
            server_result["error"] = error

    server_thread = threading.Thread(target=run_server_handshake)
    server_thread.start()

    client_session = connect_client(
        client_transport,
        server_transport.local_address,
        "client1",
        client_identity,
        server_identity.public_key(),
    )

    server_thread.join(timeout=2.0)
    assert not server_thread.is_alive()
    assert "error" not in server_result

    peer_address, server_session = server_result["connection"]
    return client_session, server_session, peer_address


def _read_packet(tun, timeout=2.0):
    """Wait briefly for a packet without blocking the test indefinitely."""
    return tun.read_written_packet(timeout=timeout)


def test_packet_loops_forward_synthetic_packets_both_ways():
    client_transport = UDPTransport(timeout=0.1)
    server_transport = UDPTransport(timeout=0.1)
    client_tun = MemoryTUN()
    server_tun = MemoryTUN()

    try:
        client_session, server_session, server_peer = _create_sessions(
            client_transport, server_transport
        )
        client_loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        server_loop = PacketLoop(
            server_transport,
            server_tun,
            server_session,
            client_transport.local_address,
        )

        client_loop.start()
        server_loop.start()

        client_tun.inject_packet(b"synthetic client packet")
        server_tun.inject_packet(b"synthetic server packet")

        assert _read_packet(server_tun) == b"synthetic client packet"
        assert _read_packet(client_tun) == b"synthetic server packet"

        client_loop.stop()
        server_loop.stop()

        assert client_loop.error is None
        assert server_loop.error is None
        assert not client_loop.is_running
        assert not server_loop.is_running
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()


def test_packet_loop_rejects_non_loopback_peer():
    with UDPTransport() as transport, MemoryTUN() as tun:
        session = _create_test_session()

        try:
            PacketLoop(
                transport,
                tun,
                session,
                ("192.0.2.1", 9000),
            )
        except PacketLoopError as error:
            assert "loopback" in str(error)
        else:
            raise AssertionError("Expected PacketLoopError")


def test_packet_loop_rejects_invalid_poll_interval():
    with UDPTransport() as transport, MemoryTUN() as tun:
        session = _create_test_session()

        try:
            PacketLoop(
                transport,
                tun,
                session,
                ("127.0.0.1", 9000),
                poll_interval=0,
            )
        except PacketLoopError as error:
            assert "Poll interval" in str(error)
        else:
            raise AssertionError("Expected PacketLoopError")


def test_packet_loop_rejects_starting_twice():
    client_transport = UDPTransport(timeout=0.1)
    server_transport = UDPTransport(timeout=0.1)
    client_tun = MemoryTUN()

    try:
        client_session, _, server_peer = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_peer,
        )
        loop.start()

        try:
            loop.start()
        except PacketLoopError as error:
            assert "already running" in str(error)
        else:
            raise AssertionError("Expected PacketLoopError")
        finally:
            loop.stop()
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def _create_test_session():
    """Create a session with distinct test-only directional keys."""
    from crypto.session import Session

    return Session(b"a" * 32, b"b" * 32)
