"""Tests for authenticated connection and session setup."""

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from crypto.connection import (
    ConnectionError,
    accept_client_handshake,
    finish_client_handshake,
    start_client_handshake,
)


def test_client_and_server_complete_handshake_and_exchange_data():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()

    client_state = start_client_handshake("client1", client_identity)
    server_hello, server_session = accept_client_handshake(
        client_state.client_hello,
        {"client1": client_identity.public_key()},
        server_identity,
    )
    client_session = finish_client_handshake(
        client_state,
        server_hello,
        server_identity.public_key(),
    )

    client_record = client_session.encrypt(b"hello server")
    server_record = server_session.encrypt(b"hello client")

    assert server_session.decrypt(client_record) == b"hello server"
    assert client_session.decrypt(server_record) == b"hello client"


def test_server_rejects_unauthorized_client():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    client_state = start_client_handshake("client1", client_identity)

    with pytest.raises(ConnectionError, match="rejected"):
        accept_client_handshake(
            client_state.client_hello,
            {},
            server_identity,
        )


def test_client_rejects_modified_server_hello():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    client_state = start_client_handshake("client1", client_identity)
    server_hello, _ = accept_client_handshake(
        client_state.client_hello,
        {"client1": client_identity.public_key()},
        server_identity,
    )
    modified_hello = bytearray(server_hello)
    modified_hello[-1] ^= 1

    with pytest.raises(ConnectionError, match="rejected"):
        finish_client_handshake(
            client_state,
            bytes(modified_hello),
            server_identity.public_key(),
        )


def test_client_rejects_wrong_server_identity_key():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    wrong_server_identity = Ed25519PrivateKey.generate()
    client_state = start_client_handshake("client1", client_identity)
    server_hello, _ = accept_client_handshake(
        client_state.client_hello,
        {"client1": client_identity.public_key()},
        server_identity,
    )

    with pytest.raises(ConnectionError, match="rejected"):
        finish_client_handshake(
            client_state,
            server_hello,
            wrong_server_identity.public_key(),
        )


def test_server_rejects_modified_client_hello():
    client_identity = Ed25519PrivateKey.generate()
    server_identity = Ed25519PrivateKey.generate()
    client_state = start_client_handshake("client1", client_identity)
    modified_hello = bytearray(client_state.client_hello)
    modified_hello[-1] ^= 1

    with pytest.raises(ConnectionError, match="rejected"):
        accept_client_handshake(
            bytes(modified_hello),
            {"client1": client_identity.public_key()},
            server_identity,
        )


def test_start_rejects_invalid_client_signing_key():
    with pytest.raises(ConnectionError, match="signing key"):
        start_client_handshake("client1", b"not a key")


def test_server_rejects_invalid_server_signing_key():
    client_identity = Ed25519PrivateKey.generate()
    client_state = start_client_handshake("client1", client_identity)

    with pytest.raises(ConnectionError, match="signing key"):
        accept_client_handshake(
            client_state.client_hello,
            {"client1": client_identity.public_key()},
            b"not a key",
        )


def test_client_rejects_invalid_handshake_state():
    server_identity = Ed25519PrivateKey.generate()

    with pytest.raises(ConnectionError, match="state"):
        finish_client_handshake(
            b"not a state",
            b"not a hello",
            server_identity.public_key(),
        )
