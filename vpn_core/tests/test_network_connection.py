"""Tests for the complete loopback VPN connection workflow."""

import threading

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.connection import (
    NetworkConnectionError,
    accept_client,
    connect_client,
    receive_decrypted,
    send_encrypted,
)
from network.transport import UDPTransport


def test_client_and_server_handshake_then_exchange_encrypted_data():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    authorized_clients = {
        "client1": client_identity.public_key(),
    }

    client_transport = UDPTransport(timeout=1.0)
    server_transport = UDPTransport(timeout=1.0)
    server_result = {}
    client_address = client_transport.local_address

    def run_server():
        try:
            peer, session = accept_client(
                server_transport,
                authorized_clients,
                server_identity,
            )
            server_result["peer"] = peer
            server_result["session"] = session
            server_result["message"] = receive_decrypted(
                server_transport,
                session,
                peer,
            )
            send_encrypted(
                server_transport,
                session,
                peer,
                b"hello client",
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
        send_encrypted(
            client_transport,
            client_session,
            server_transport.local_address,
            b"hello server",
        )
        response = receive_decrypted(
            client_transport,
            client_session,
            server_transport.local_address,
        )
    finally:
        server_thread.join(timeout=2.0)
        client_transport.close()
        server_transport.close()

    assert not server_thread.is_alive()
    assert "error" not in server_result
    assert server_result["peer"] == client_address
    assert server_result["message"] == b"hello server"
    assert response == b"hello client"


def test_server_rejects_unauthorized_client():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    client_transport = UDPTransport(timeout=1.0)
    server_transport = UDPTransport(timeout=1.0)
    server_result = {}

    def run_server():
        try:
            accept_client(server_transport, {}, server_identity)
        except Exception as error:
            server_result["error"] = error

    server_thread = threading.Thread(target=run_server)
    server_thread.start()

    try:
        with pytest.raises(NetworkConnectionError, match="handshake"):
            connect_client(
                client_transport,
                server_transport.local_address,
                "unknown-client",
                client_identity,
                server_identity.public_key(),
            )
    finally:
        server_thread.join(timeout=2.0)
        client_transport.close()
        server_transport.close()

    assert not server_thread.is_alive()
    assert isinstance(server_result.get("error"), NetworkConnectionError)


def test_client_rejects_non_loopback_server_address():
    identity = Ed25519PrivateKey.generate()

    with UDPTransport() as transport:
        with pytest.raises(NetworkConnectionError, match="loopback"):
            connect_client(
                transport,
                ("192.0.2.1", 9000),
                "client1",
                identity,
                Ed25519PrivateKey.generate().public_key(),
            )


def test_send_rejects_non_loopback_peer():
    identity = Ed25519PrivateKey.generate()

    with UDPTransport() as transport:
        with pytest.raises(NetworkConnectionError, match="loopback"):
            send_encrypted(
                transport,
                None,
                ("192.0.2.1", 9000),
                b"message",
            )
