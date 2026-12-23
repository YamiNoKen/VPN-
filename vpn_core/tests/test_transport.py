"""Tests for the loopback UDP transport."""

import pytest

from network.transport import (
    TransportError,
    TransportTimeout,
    UDPTransport,
)


def test_two_transports_exchange_data():
    sender = UDPTransport()
    receiver = UDPTransport(timeout=0.5)

    try:
        message = b"encrypted record"
        sender.send(message, receiver.local_address)

        received, source = receiver.receive()

        assert received == message
        assert source == sender.local_address
    finally:
        sender.close()
        receiver.close()


def test_transport_supports_context_manager():
    with UDPTransport() as transport:
        assert transport.local_address[0] == "127.0.0.1"

    with pytest.raises(TransportError, match="closed"):
        transport.receive()


def test_close_can_be_called_more_than_once():
    transport = UDPTransport()

    transport.close()
    transport.close()

    with pytest.raises(TransportError, match="closed"):
        transport.send(b"data", ("127.0.0.1", 9999))


def test_receive_raises_timeout_error():
    with UDPTransport(timeout=0.05) as transport:
        with pytest.raises(TransportTimeout, match="No UDP datagram"):
            transport.receive()


@pytest.mark.parametrize(
    "host",
    ["192.0.2.1", "8.8.8.8", "::1", "not-an-ip"],
)
def test_transport_rejects_non_loopback_or_invalid_bind_address(host):
    with pytest.raises(TransportError):
        UDPTransport(host=host)


@pytest.mark.parametrize(
    "destination",
    [
        ("192.0.2.1", 9000),
        ("8.8.8.8", 9000),
        ("::1", 9000),
        ("127.0.0.1", 0),
        ("127.0.0.1", 65536),
        ("not-an-ip", 9000),
        "127.0.0.1:9000",
    ],
)
def test_send_rejects_invalid_or_non_loopback_destination(destination):
    with UDPTransport() as transport:
        with pytest.raises(TransportError):
            transport.send(b"data", destination)


@pytest.mark.parametrize("data", ["text", bytearray(b"data"), None, b""])
def test_send_rejects_invalid_data(data):
    with UDPTransport() as transport:
        with pytest.raises(TransportError):
            transport.send(data, ("127.0.0.1", 9999))


@pytest.mark.parametrize("max_size", [0, -1, 65508, True, 1.5])
def test_receive_rejects_invalid_buffer_size(max_size):
    with UDPTransport() as transport:
        with pytest.raises(TransportError):
            transport.receive(max_size)


def test_transport_rejects_invalid_timeout():
    for timeout in (0, -1, True, "1"):
        with pytest.raises(TransportError):
            UDPTransport(timeout=timeout)


def test_transport_rejects_invalid_port():
    for port in (-1, 65536, True, "9000"):
        with pytest.raises(TransportError):
            UDPTransport(port=port)


def test_discard_pending_removes_queued_datagrams():
    sender = UDPTransport()
    receiver = UDPTransport(timeout=0.2)

    try:
        sender.send(b"old packet one", receiver.local_address)
        sender.send(b"old packet two", receiver.local_address)

        discarded = receiver.discard_pending()

        assert discarded == 2
        with pytest.raises(TransportTimeout):
            receiver.receive()
    finally:
        sender.close()
        receiver.close()


def test_discard_pending_preserves_socket_timeout():
    with UDPTransport(timeout=0.2) as transport:
        transport.discard_pending()

        with pytest.raises(TransportTimeout):
            transport.receive()
