"""Tests for the continuous isolated packet-processing loop."""

import threading
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.connection import accept_client, connect_client
from network.packet_loop import (
    PacketLoop,
    PacketLoopError,
    PacketLoopStatus,
)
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


def test_packet_loop_tracks_packet_and_byte_statistics():
    client_transport = UDPTransport(timeout=0.1)
    server_transport = UDPTransport(timeout=0.1)
    client_tun = MemoryTUN()
    server_tun = MemoryTUN()

    try:
        client_session, server_session, _ = _create_sessions(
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

        initial_stats = client_loop.stats
        assert initial_stats.packets_sent == 0
        assert initial_stats.packets_received == 0
        assert initial_stats.bytes_sent == 0
        assert initial_stats.bytes_received == 0
        assert initial_stats.packets_rejected == 0
        assert initial_stats.uptime_seconds == 0
        assert not initial_stats.is_running

        client_loop.start()
        server_loop.start()
        client_packet = b"client statistics packet"
        server_packet = b"server statistics packet"
        client_tun.inject_packet(client_packet)
        server_tun.inject_packet(server_packet)

        assert _read_packet(server_tun) == client_packet
        assert _read_packet(client_tun) == server_packet

        client_loop.stop()
        server_loop.stop()

        client_stats = client_loop.stats
        server_stats = server_loop.stats
        assert client_stats.packets_sent == 1
        assert client_stats.packets_received == 1
        assert client_stats.bytes_sent == len(client_packet)
        assert client_stats.bytes_received == len(server_packet)
        assert client_stats.packets_rejected == 0
        assert client_stats.uptime_seconds > 0
        assert not client_stats.is_running
        assert server_stats.packets_sent == 1
        assert server_stats.packets_received == 1
        assert server_stats.bytes_sent == len(server_packet)
        assert server_stats.bytes_received == len(client_packet)
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()


def test_packet_loop_counts_packets_from_unexpected_peer():
    client_transport = UDPTransport(timeout=0.05)
    server_transport = UDPTransport(timeout=0.05)
    rogue_transport = UDPTransport(timeout=0.05)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        loop.start()
        rogue_transport.send(
            b"untrusted synthetic datagram",
            client_transport.local_address,
        )

        deadline = time.monotonic() + 1.0
        while loop.stats.packets_rejected == 0:
            if time.monotonic() >= deadline:
                raise AssertionError("Unexpected peer packet was not counted.")
            time.sleep(0.01)

        loop.stop()
        assert loop.stats.packets_rejected == 1
        assert loop.error is None
    finally:
        client_transport.close()
        server_transport.close()
        rogue_transport.close()
        client_tun.close()


def test_packet_loop_status_changes_when_started_and_stopped():
    client_transport = UDPTransport(timeout=0.05)
    server_transport = UDPTransport(timeout=0.05)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )

        assert loop.status == PacketLoopStatus.STOPPED
        loop.start()
        assert loop.status == PacketLoopStatus.RUNNING
        assert loop.is_running

        loop.stop()
        assert loop.status == PacketLoopStatus.STOPPED
        assert not loop.is_running
        assert loop.error is None
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def test_packet_loop_stops_when_session_becomes_inactive():
    client_transport = UDPTransport(timeout=0.05)
    server_transport = UDPTransport(timeout=0.05)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        loop.start()
        client_session.close()

        deadline = time.monotonic() + 1.0
        while loop.status != PacketLoopStatus.ERROR:
            if time.monotonic() >= deadline:
                raise AssertionError("Inactive session was not detected.")
            time.sleep(0.01)

        while loop.is_running:
            if time.monotonic() >= deadline:
                raise AssertionError("Packet workers did not stop.")
            time.sleep(0.01)

        assert isinstance(loop.error, Exception)
        assert loop.status == PacketLoopStatus.ERROR
        assert loop.stats.uptime_seconds > 0
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def test_packet_loop_enters_error_state_after_transport_failure():
    client_transport = UDPTransport(timeout=0.05)
    server_transport = UDPTransport(timeout=0.05)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        loop.start()
        client_tun.close()

        deadline = time.monotonic() + 1.0
        while loop.status != PacketLoopStatus.ERROR:
            if time.monotonic() >= deadline:
                raise AssertionError("Worker failure was not detected.")
            time.sleep(0.01)

        while loop.is_running:
            if time.monotonic() >= deadline:
                raise AssertionError("Packet workers did not stop.")
            time.sleep(0.01)

        assert loop.error is not None
        assert loop.status == PacketLoopStatus.ERROR
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def _create_test_session():
    """Create a session with distinct test-only directional keys."""
    from crypto.session import Session

    return Session(b"a" * 32, b"b" * 32)


def test_packet_loop_records_last_successful_activity():
    client_transport = UDPTransport(timeout=0.02)
    server_transport = UDPTransport(timeout=0.02)
    client_tun = MemoryTUN()
    server_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
            idle_timeout=1.0,
        )
        loop.start()
        assert loop.last_activity is None

        client_tun.inject_packet(b"health check packet")
        deadline = time.monotonic() + 1.0
        while loop.last_activity is None:
            if time.monotonic() >= deadline:
                raise AssertionError("Packet activity was not recorded.")
            time.sleep(0.01)

        assert loop.last_activity <= time.time()
        assert loop.status == PacketLoopStatus.RUNNING
        assert loop.error is None
        loop.stop()
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()


def test_packet_loop_becomes_inactive_after_idle_timeout():
    client_transport = UDPTransport(timeout=0.02)
    server_transport = UDPTransport(timeout=0.02)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
            idle_timeout=0.15,
        )
        loop.start()

        deadline = time.monotonic() + 1.0
        while loop.status != PacketLoopStatus.INACTIVE:
            if time.monotonic() >= deadline:
                raise AssertionError("Idle timeout was not detected.")
            time.sleep(0.01)

        while loop.is_running:
            if time.monotonic() >= deadline:
                raise AssertionError("Inactive packet workers did not stop.")
            time.sleep(0.01)

        assert loop.last_activity is None
        assert loop.error is None
        assert loop.status == PacketLoopStatus.INACTIVE
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def test_packet_loop_can_disable_idle_timeout():
    client_transport = UDPTransport(timeout=0.02)
    server_transport = UDPTransport(timeout=0.02)
    client_tun = MemoryTUN()

    try:
        client_session, _, _ = _create_sessions(
            client_transport, server_transport
        )
        loop = PacketLoop(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
            idle_timeout=None,
        )
        loop.start()
        time.sleep(0.2)

        assert loop.status == PacketLoopStatus.RUNNING
        assert loop.is_running
        assert loop.last_activity is None
        loop.stop()
    finally:
        client_transport.close()
        server_transport.close()
        client_tun.close()


def test_packet_loop_rejects_invalid_idle_timeout():
    client_transport = UDPTransport(timeout=0.02)
    client_tun = MemoryTUN()
    session = _create_test_session()

    try:
        for timeout in (0, -1, True, float("inf")):
            try:
                PacketLoop(
                    client_transport,
                    client_tun,
                    session,
                    ("127.0.0.1", 9000),
                    idle_timeout=timeout,
                )
            except PacketLoopError as error:
                assert "Idle timeout" in str(error)
            else:
                raise AssertionError("Expected PacketLoopError")
    finally:
        client_transport.close()
        client_tun.close()

