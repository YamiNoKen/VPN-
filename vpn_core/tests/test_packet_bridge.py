"""Tests for the isolated encrypted packet bridge."""

import threading

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.connection import accept_client, connect_client
from network.packet_bridge import (
    PacketBridgeError,
    receive_packet_to_tun,
    send_packet_from_tun,
)
from network.transport import UDPTransport
from network.tun import MemoryTUN


def test_synthetic_packets_cross_the_encrypted_loopback_connection():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    authorized_clients = {"client1": client_identity.public_key()}

    client_transport = UDPTransport(timeout=1.0)
    server_transport = UDPTransport(timeout=1.0)
    client_tun = MemoryTUN()
    server_tun = MemoryTUN()
    server_result = {}

    def run_server():
        try:
            peer, session = accept_client(
                server_transport,
                authorized_clients,
                server_identity,
            )
            receive_packet_to_tun(\n                server_transport, server_tun, session, peer\n            )
            server_result["incoming"] = server_tun.read_written_packet()

            server_tun.inject_packet(b"synthetic reply packet")
            send_packet_from_tun(
                server_transport,
                server_tun,
                session,
                peer,
            )
        except Exception as error:
            server_result["error"] = error

    server_thread = threading.Thread(target=run_server)
    server_thread.start()

    try:
        client_session = connect_client(
            client_transport,
            server_transport.local_address,
            "client1",
            client_identity,
            server_identity.public_key(),
        )
        client_tun.inject_packet(b"synthetic request packet")
        send_packet_from_tun(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        receive_packet_to_tun(
            client_transport,
            client_tun,
            client_session,
            server_transport.local_address,
        )
        client_result = client_tun.read_written_packet()
    finally:
        server_thread.join(timeout=2.0)
        client_transport.close()
        server_transport.close()
        client_tun.close()
        server_tun.close()

    assert not server_thread.is_alive()
    assert "error" not in server_result
    assert server_result["incoming"] == b"synthetic request packet"
    assert client_result == b"synthetic reply packet"


def test_send_packet_from_tun_rejects_wrong_adapter():
    with UDPTransport() as transport:
        try:
            send_packet_from_tun(
                transport,
                None,
                None,
                ("127.0.0.1", 9000),
            )
        except PacketBridgeError as error:
            assert "MemoryTUN" in str(error)
        else:
            raise AssertionError("Expected PacketBridgeError")


def test_send_packet_from_tun_wraps_empty_queue_timeout():
    with UDPTransport() as transport, MemoryTUN() as tun:
        try:
            send_packet_from_tun(
                transport,
                tun,
                None,
                ("127.0.0.1", 9000),
                timeout=0.01,
            )
        except PacketBridgeError as error:
            assert "TUN packet" in str(error)
        else:
            raise AssertionError("Expected PacketBridgeError")
