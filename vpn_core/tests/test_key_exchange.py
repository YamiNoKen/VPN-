"""Tests for X25519 key exchange and HKDF session keys."""

import pytest
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
)

from crypto.key_exchange import (
    KeyExchangeError,
    derive_session_key,
    derive_session_keys,
    generate_ephemeral_key_pair,
)


CLIENT_NONCE = b"client-nonce-001"
SERVER_NONCE = b"server-nonce-001"


def test_generated_public_key_has_expected_size():
    _, public_key = generate_ephemeral_key_pair()

    assert isinstance(public_key, bytes)
    assert len(public_key) == 32


def test_both_sides_derive_the_same_session_key():
    client_private, client_public = generate_ephemeral_key_pair()
    server_private, server_public = generate_ephemeral_key_pair()

    client_key = derive_session_key(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )
    server_key = derive_session_key(
        server_private, client_public, CLIENT_NONCE, SERVER_NONCE
    )

    assert client_key == server_key
    assert len(client_key) == 32


def test_different_nonce_changes_the_session_key():
    client_private, _ = generate_ephemeral_key_pair()
    _, server_public = generate_ephemeral_key_pair()

    first_key = derive_session_key(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )
    second_key = derive_session_key(
        client_private, server_public, CLIENT_NONCE, b"server-nonce-002"
    )

    assert first_key != second_key


def test_rejects_wrong_private_key_type():
    with pytest.raises(KeyExchangeError, match="private key"):
        derive_session_key(
            b"not a private key",
            b"p" * 32,
            CLIENT_NONCE,
            SERVER_NONCE,
        )


def test_rejects_wrong_public_key_size():
    private_key = X25519PrivateKey.generate()

    with pytest.raises(KeyExchangeError, match="public key"):
        derive_session_key(
            private_key, b"too short", CLIENT_NONCE, SERVER_NONCE
        )


def test_rejects_invalid_client_nonce():
    private_key = X25519PrivateKey.generate()

    with pytest.raises(KeyExchangeError, match="client nonce"):
        derive_session_key(
            private_key, b"p" * 32, b"short", SERVER_NONCE
        )


def test_rejects_invalid_server_nonce():
    private_key = X25519PrivateKey.generate()

    with pytest.raises(KeyExchangeError, match="server nonce"):
        derive_session_key(
            private_key, b"p" * 32, CLIENT_NONCE, b"short"
        )


def test_rejects_invalid_x25519_peer_key():
    private_key = X25519PrivateKey.generate()

    with pytest.raises(KeyExchangeError, match="key exchange failed"):
        derive_session_key(
            private_key, b"\x00" * 32, CLIENT_NONCE, SERVER_NONCE
        )



def test_both_sides_derive_matching_directional_keys():
    client_private, client_public = generate_ephemeral_key_pair()
    server_private, server_public = generate_ephemeral_key_pair()

    client_keys = derive_session_keys(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )
    server_keys = derive_session_keys(
        server_private, client_public, CLIENT_NONCE, SERVER_NONCE
    )

    assert client_keys == server_keys


def test_directional_keys_are_different():
    client_private, _ = generate_ephemeral_key_pair()
    _, server_public = generate_ephemeral_key_pair()

    client_to_server, server_to_client = derive_session_keys(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )

    assert len(client_to_server) == 32
    assert len(server_to_client) == 32
    assert client_to_server != server_to_client


def test_directional_keys_change_when_nonce_changes():
    client_private, _ = generate_ephemeral_key_pair()
    _, server_public = generate_ephemeral_key_pair()

    first_keys = derive_session_keys(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )
    second_keys = derive_session_keys(
        client_private, server_public, CLIENT_NONCE, b"server-nonce-002"
    )

    assert first_keys != second_keys


def test_directional_keys_work_with_session_in_opposite_directions():
    from crypto.session import Session

    client_private, client_public = generate_ephemeral_key_pair()
    server_private, server_public = generate_ephemeral_key_pair()

    client_to_server, server_to_client = derive_session_keys(
        client_private, server_public, CLIENT_NONCE, SERVER_NONCE
    )
    server_keys = derive_session_keys(
        server_private, client_public, CLIENT_NONCE, SERVER_NONCE
    )

    client = Session(client_to_server, server_to_client)
    server = Session(server_keys[1], server_keys[0])

    assert server.decrypt(client.encrypt(b"client message")) == (
        b"client message"
    )
    assert client.decrypt(server.encrypt(b"server message")) == (
        b"server message"
    )
