"""Tests for Ed25519 handshake signing and verification."""

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from crypto.handshake import (
    HandshakeError,
    create_client_hello,
    create_server_hello,
    verify_client_hello,
    verify_server_hello,
)


def make_client_hello(key):
    """Create a valid client message for the tests."""
    return create_client_hello(
        "client1",
        b"e" * 32,
        b"n" * 16,
        key,
    )


def test_client_hello_signature_is_valid():
    private_key = Ed25519PrivateKey.generate()
    message = make_client_hello(private_key)

    fields = verify_client_hello(
        message, {"client1": private_key.public_key()}
    )

    assert fields["client_id"] == "client1"


def test_client_hello_rejects_modified_signature():
    private_key = Ed25519PrivateKey.generate()
    message = bytearray(make_client_hello(private_key))
    message[-1] ^= 1

    with pytest.raises(HandshakeError, match="signature is invalid"):
        verify_client_hello(
            bytes(message), {"client1": private_key.public_key()}
        )


def test_client_hello_rejects_unknown_client():
    private_key = Ed25519PrivateKey.generate()
    message = make_client_hello(private_key)

    with pytest.raises(HandshakeError, match="not authorized"):
        verify_client_hello(message, {})


def test_server_hello_signature_is_valid():
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()
    client_message = make_client_hello(client_key)
    server_message = create_server_hello(
        client_message, b"s" * 32, b"r" * 16, server_key
    )

    fields = verify_server_hello(
        client_message, server_message, server_key.public_key()
    )

    assert fields["ephemeral_public_key"] == b"s" * 32


def test_server_hello_rejects_different_client_message():
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()
    client_message = make_client_hello(client_key)
    server_message = create_server_hello(
        client_message, b"s" * 32, b"r" * 16, server_key
    )
    other_client_message = create_client_hello(
        "client1", b"x" * 32, b"y" * 16, client_key
    )

    with pytest.raises(HandshakeError, match="signature is invalid"):
        verify_server_hello(
            other_client_message,
            server_message,
            server_key.public_key(),
        )


def test_server_hello_rejects_wrong_server_key():
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()
    other_key = Ed25519PrivateKey.generate()
    client_message = make_client_hello(client_key)
    server_message = create_server_hello(
        client_message, b"s" * 32, b"r" * 16, server_key
    )

    with pytest.raises(HandshakeError, match="signature is invalid"):
        verify_server_hello(
            client_message, server_message, other_key.public_key()
        )


def test_client_hello_rejects_invalid_message():
    client_key = Ed25519PrivateKey.generate()

    with pytest.raises(HandshakeError, match="invalid client message"):
        verify_client_hello(b"not a handshake", {
            "client1": client_key.public_key()
        })
