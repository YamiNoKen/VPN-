"""Tests for the in-memory TUN adapter."""

import pytest

from network.tun import MAX_PACKET_SIZE, MemoryTUN, TunError, TunTimeout


def test_injected_packet_can_be_read():
    with MemoryTUN() as tun:
        packet = b"synthetic incoming packet"

        tun.inject_packet(packet)

        assert tun.read_packet() == packet


def test_written_packet_can_be_collected():
    with MemoryTUN() as tun:
        packet = b"synthetic outgoing packet"

        tun.write_packet(packet)

        assert tun.read_written_packet() == packet


def test_incoming_and_outgoing_queues_are_separate():
    with MemoryTUN() as tun:
        tun.inject_packet(b"incoming")
        tun.write_packet(b"outgoing")

        assert tun.read_packet() == b"incoming"
        assert tun.read_written_packet() == b"outgoing"


def test_read_packet_raises_timeout_when_queue_is_empty():
    with MemoryTUN() as tun:
        with pytest.raises(TunTimeout, match="No packet available"):
            tun.read_packet(timeout=0.01)


def test_read_written_packet_raises_timeout_when_queue_is_empty():
    with MemoryTUN() as tun:
        with pytest.raises(TunTimeout):
            tun.read_written_packet(timeout=0.01)


@pytest.mark.parametrize("packet", ["text", bytearray(b"data"), None, b""])
def test_adapter_rejects_invalid_packets(packet):
    with MemoryTUN() as tun:
        with pytest.raises(TunError):
            tun.inject_packet(packet)


def test_adapter_rejects_packet_larger_than_limit():
    with MemoryTUN() as tun:
        with pytest.raises(TunError, match="larger"):
            tun.write_packet(b"x" * (MAX_PACKET_SIZE + 1))


@pytest.mark.parametrize("timeout", [0, -1, True, "1", float("inf")])
def test_adapter_rejects_invalid_timeout(timeout):
    with MemoryTUN() as tun:
        with pytest.raises(TunError, match="Timeout"):
            tun.read_packet(timeout=timeout)


def test_close_can_be_called_more_than_once():
    tun = MemoryTUN()

    tun.close()
    tun.close()

    with pytest.raises(TunError, match="closed"):
        tun.read_packet()


def test_operations_are_rejected_after_close():
    tun = MemoryTUN()
    tun.close()

    with pytest.raises(TunError, match="closed"):
        tun.inject_packet(b"packet")

    with pytest.raises(TunError, match="closed"):
        tun.write_packet(b"packet")

    with pytest.raises(TunError, match="closed"):
        tun.read_written_packet()


def test_context_manager_closes_adapter():
    with MemoryTUN() as tun:
        tun.write_packet(b"packet")
        assert tun.read_written_packet() == b"packet"

    with pytest.raises(TunError, match="closed"):
        tun.read_packet()
