"""Create and verify Ed25519 signatures for handshake messages."""

import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from crypto.messages import (
    PROTOCOL_VERSION,
    MessageFormatError,
    parse_client_hello,
    parse_server_hello,
    serialize_client_hello,
    serialize_server_hello,
)


CLIENT_SIGNING_CONTEXT = b"MiniVPN client handshake v1:"
SERVER_SIGNING_CONTEXT = b"MiniVPN server handshake v1:"


class HandshakeError(Exception):
    """Raised when a handshake message cannot be authenticated."""


def create_client_hello(
    client_id: str,
    ephemeral_public_key: bytes,
    nonce: bytes,
    signing_key: Ed25519PrivateKey,
) -> bytes:
    """Create a CLIENT_HELLO signed by the client's identity key."""
    _check_private_key(signing_key)

    payload = _client_signing_payload(
        client_id, ephemeral_public_key, nonce
    )
    signature = signing_key.sign(payload)

    return serialize_client_hello(
        client_id, ephemeral_public_key, nonce, signature
    )


def verify_client_hello(
    message: bytes,
    authorized_clients: dict[str, Ed25519PublicKey],
) -> dict[str, object]:
    """Authenticate a CLIENT_HELLO using the authorized client keys."""
    try:
        fields = parse_client_hello(message)
    except MessageFormatError as error:
        raise HandshakeError(f"invalid client message: {error}") from error

    client_id = fields["client_id"]
    ephemeral_key = fields["ephemeral_public_key"]
    nonce = fields["nonce"]
    signature = fields["signature"]

    if not isinstance(client_id, str):
        raise HandshakeError("invalid client ID")
    if not isinstance(ephemeral_key, bytes):
        raise HandshakeError("invalid ephemeral public key")
    if not isinstance(nonce, bytes) or not isinstance(signature, bytes):
        raise HandshakeError("invalid client message fields")

    public_key = authorized_clients.get(client_id)
    if public_key is None:
        raise HandshakeError("client is not authorized")
    if not isinstance(public_key, Ed25519PublicKey):
        raise HandshakeError("authorized client key has an invalid type")

    payload = _client_signing_payload(
        client_id, ephemeral_key, nonce
    )
    _verify_signature(public_key, signature, payload)

    return fields


def create_server_hello(
    client_hello: bytes,
    ephemeral_public_key: bytes,
    nonce: bytes,
    signing_key: Ed25519PrivateKey,
) -> bytes:
    """Create a SERVER_HELLO signed and bound to the client message."""
    _check_private_key(signing_key)

    try:
        parse_client_hello(client_hello)
    except MessageFormatError as error:
        raise HandshakeError(f"invalid client message: {error}") from error

    payload = _server_signing_payload(
        client_hello, ephemeral_public_key, nonce
    )
    signature = signing_key.sign(payload)

    return serialize_server_hello(
        ephemeral_public_key, nonce, signature
    )


def verify_server_hello(
    client_hello: bytes,
    server_hello: bytes,
    server_public_key: Ed25519PublicKey,
) -> dict[str, bytes]:
    """Authenticate a SERVER_HELLO and bind it to this client message."""
    if not isinstance(server_public_key, Ed25519PublicKey):
        raise HandshakeError("server public key has an invalid type")

    try:
        parse_client_hello(client_hello)
        fields = parse_server_hello(server_hello)
    except MessageFormatError as error:
        raise HandshakeError(f"invalid handshake message: {error}") from error

    ephemeral_key = fields["ephemeral_public_key"]
    nonce = fields["nonce"]
    signature = fields["signature"]
    payload = _server_signing_payload(
        client_hello, ephemeral_key, nonce
    )
    _verify_signature(server_public_key, signature, payload)

    return fields


def _client_signing_payload(
    client_id: str,
    ephemeral_public_key: bytes,
    nonce: bytes,
) -> bytes:
    """Build the exact client data covered by its signature."""
    try:
        client_id_bytes = client_id.encode("ascii")
    except (AttributeError, UnicodeEncodeError) as error:
        raise HandshakeError(
            "client ID must contain ASCII characters"
        ) from error

    if not 1 <= len(client_id_bytes) <= 64:
        raise HandshakeError("client ID length must be between 1 and 64 bytes")
    if not isinstance(ephemeral_public_key, bytes):
        raise HandshakeError("ephemeral public key must be bytes")
    if len(ephemeral_public_key) != 32:
        raise HandshakeError("ephemeral public key must contain 32 bytes")
    if not isinstance(nonce, bytes) or len(nonce) != 16:
        raise HandshakeError("nonce must contain 16 bytes")

    return (
        CLIENT_SIGNING_CONTEXT
        + PROTOCOL_VERSION
        + bytes([len(client_id_bytes)])
        + client_id_bytes
        + ephemeral_public_key
        + nonce
    )


def _server_signing_payload(
    client_hello: bytes,
    ephemeral_public_key: bytes,
    nonce: bytes,
) -> bytes:
    """Bind the server signature to the exact client hello received."""
    if not isinstance(client_hello, bytes):
        raise HandshakeError("client hello must be bytes")
    if not isinstance(ephemeral_public_key, bytes):
        raise HandshakeError("ephemeral public key must be bytes")
    if len(ephemeral_public_key) != 32:
        raise HandshakeError("ephemeral public key must contain 32 bytes")
    if not isinstance(nonce, bytes) or len(nonce) != 16:
        raise HandshakeError("nonce must contain 16 bytes")

    client_hash = hashlib.sha256(client_hello).digest()
    return (
        SERVER_SIGNING_CONTEXT
        + client_hash
        + ephemeral_public_key
        + nonce
    )


def _check_private_key(key: Ed25519PrivateKey) -> None:
    """Reject values that are not Ed25519 private keys."""
    if not isinstance(key, Ed25519PrivateKey):
        raise HandshakeError("signing key must be an Ed25519 private key")


def _verify_signature(
    public_key: Ed25519PublicKey,
    signature: bytes,
    payload: bytes,
) -> None:
    """Verify a signature and convert crypto errors to HandshakeError."""
    try:
        public_key.verify(signature, payload)
    except InvalidSignature as error:
        raise HandshakeError("handshake signature is invalid") from error
