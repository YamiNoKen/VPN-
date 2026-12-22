"""Coordinate the authenticated MiniVPN handshake and session setup."""

import secrets
from dataclasses import dataclass, field

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from crypto.handshake import (
    HandshakeError,
    create_client_hello,
    create_server_hello,
    verify_client_hello,
    verify_server_hello,
)
from crypto.key_exchange import (
    KeyExchangeError,
    NONCE_SIZE,
    derive_session_keys,
    generate_ephemeral_key_pair,
)
from crypto.session import Session


class ConnectionError(Exception):
    """Raised when the authenticated connection setup fails."""


@dataclass(frozen=True)
class ClientHandshake:
    """Keep the client state needed to finish a handshake."""

    client_hello: bytes
    client_nonce: bytes
    ephemeral_private_key: X25519PrivateKey = field(repr=False)


def start_client_handshake(
    client_id: str,
    signing_key: Ed25519PrivateKey,
) -> ClientHandshake:
    """Create a signed client hello and retain its temporary private key."""
    if not isinstance(signing_key, Ed25519PrivateKey):
        raise ConnectionError("client signing key has an invalid type")

    ephemeral_private_key, ephemeral_public_key = (
        generate_ephemeral_key_pair()
    )
    client_nonce = secrets.token_bytes(NONCE_SIZE)

    try:
        client_hello = create_client_hello(
            client_id,
            ephemeral_public_key,
            client_nonce,
            signing_key,
        )
    except HandshakeError as error:
        raise ConnectionError("could not create client hello") from error

    return ClientHandshake(
        client_hello=client_hello,
        client_nonce=client_nonce,
        ephemeral_private_key=ephemeral_private_key,
    )


def accept_client_handshake(
    client_hello: bytes,
    authorized_clients: dict[str, Ed25519PublicKey],
    server_signing_key: Ed25519PrivateKey,
) -> tuple[bytes, Session]:
    """Authenticate a client hello and create the server-side session."""
    if not isinstance(server_signing_key, Ed25519PrivateKey):
        raise ConnectionError("server signing key has an invalid type")

    try:
        client_fields = verify_client_hello(
            client_hello,
            authorized_clients,
        )
        server_private_key, server_public_key = (
            generate_ephemeral_key_pair()
        )
        server_nonce = secrets.token_bytes(NONCE_SIZE)
        server_hello = create_server_hello(
            client_hello,
            server_public_key,
            server_nonce,
            server_signing_key,
        )
        client_to_server_key, server_to_client_key = derive_session_keys(
            server_private_key,
            client_fields["ephemeral_public_key"],
            client_fields["nonce"],
            server_nonce,
        )
        session = Session(server_to_client_key, client_to_server_key)
    except (HandshakeError, KeyExchangeError) as error:
        raise ConnectionError("client handshake was rejected") from error
    except (KeyError, TypeError) as error:
        raise ConnectionError(
            "client hello contains invalid fields"
        ) from error

    return server_hello, session


def finish_client_handshake(
    state: ClientHandshake,
    server_hello: bytes,
    server_public_key: Ed25519PublicKey,
) -> Session:
    """Verify the server hello and create the client-side session."""
    if not isinstance(state, ClientHandshake):
        raise ConnectionError("client handshake state has an invalid type")

    try:
        server_fields = verify_server_hello(
            state.client_hello,
            server_hello,
            server_public_key,
        )
        client_to_server_key, server_to_client_key = derive_session_keys(
            state.ephemeral_private_key,
            server_fields["ephemeral_public_key"],
            state.client_nonce,
            server_fields["nonce"],
        )
        return Session(client_to_server_key, server_to_client_key)
    except (HandshakeError, KeyExchangeError) as error:
        raise ConnectionError("server handshake was rejected") from error
