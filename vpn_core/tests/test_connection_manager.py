"""Tests for the MiniVPN connection manager."""

import pytest

from crypto.session import Session
from network.connection_manager import (
    ConnectionManager,
    ConnectionManagerError,
)
from network.packet_loop import PacketLoop, PacketLoopStatus
from network.transport import UDPTransport
from network.tun import MemoryTUN


def _create_manager():
    """Create a manager with isolated test-only components."""
    transport = UDPTransport(timeout=0.02)
    tun = MemoryTUN()
    session = Session(b"a" * 32, b"b" * 32)
    packet_loop = PacketLoop(
        transport,
        tun,
        session,
        ("127.0.0.1", 9000),
        idle_timeout=None,
    )
    return ConnectionManager(packet_loop), transport, tun


def test_manager_starts_and_reports_connection_health():
    manager, transport, tun = _create_manager()

    try:
        assert manager.status == PacketLoopStatus.STOPPED
        assert not manager.health.is_healthy
        assert manager.stats.packets_sent == 0

        manager.start()

        assert manager.status == PacketLoopStatus.RUNNING
        assert manager.health.is_healthy
        assert manager.health.error_message is None
        assert manager.stats.is_running
    finally:
        manager.stop()
        transport.close()
        tun.close()


def test_manager_rejects_duplicate_active_connection():
    manager, transport, tun = _create_manager()

    try:
        manager.start()

        with pytest.raises(
            ConnectionManagerError,
            match="already active",
        ):
            manager.start()
    finally:
        manager.stop()
        transport.close()
        tun.close()


def test_manager_stops_connection_and_can_stop_twice():
    manager, transport, tun = _create_manager()

    try:
        manager.start()
        manager.stop()
        manager.stop()

        assert manager.status == PacketLoopStatus.STOPPED
        assert not manager.stats.is_running
        assert not manager.health.is_healthy
    finally:
        transport.close()
        tun.close()


def test_manager_reports_inactive_connection_health():
    manager, transport, tun = _create_manager()
    manager._packet_loop._idle_timeout = 0.05

    try:
        manager.start()

        import time

        deadline = time.monotonic() + 1.0
        while manager.status != PacketLoopStatus.INACTIVE:
            if time.monotonic() >= deadline:
                pytest.fail("Connection did not become inactive.")
            time.sleep(0.01)

        assert not manager.health.is_healthy
        assert manager.health.status == PacketLoopStatus.INACTIVE
        assert manager.health.error_message is None
    finally:
        manager.stop()
        transport.close()
        tun.close()


def test_manager_requires_a_packet_loop():
    with pytest.raises(
        ConnectionManagerError,
        match="PacketLoop",
    ):
        ConnectionManager(object())
