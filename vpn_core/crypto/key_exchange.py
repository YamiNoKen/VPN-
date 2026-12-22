"""Create ephemeral X25519 keys and derive a shared session key."""

import hashlib

from cryptography.exceptions import ExchangeError
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


KEY_SIZE = 32
NONCE_SIZE = 16
SESSION_KEY_SIZE = 32

KDF_SALT_CONTEXT = b"MiniVPN HKDF salt v1:"
KDF_INFO = b"MiniVPN session key v1"


class KeyExchangeError(Exception):
    """Raised when key exchange or session key derivation fails."""


def generate_ephemeral_key_pair() -> tuple[X25519PrivateKey, bytes]:
    """Generate a temporary X25519 private key and its raw public key."""
    private_key = X25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return private_key, public_key


def derive_session_key(
    private_key: X25519PrivateKey,
    peer_public_key_bytes: bytes,
    client_nonce: bytes,
    server_nonce: bytes,
) -> bytes:
    """Derive the same 32-byte session key on both sides of the exchange."""
    _validate_inputs(
        private_key,
        peer_public_key_bytes,
        client_nonce,
        server_nonce,
    )

    try:
        peer_public_key = X25519PublicKey.from_public_bytes(
            peer_public_key_bytes
        )
        shared_secret = private_key.exchange(peer_public_key)
    except (ValueError, ExchangeError) as error:
        raise KeyExchangeError("X25519 key exchange failed") from error

    salt = hashlib.sha256(
        KDF_SALT_CONTEXT + client_nonce + server_nonce
    ).digest()

    return HKDF(
        algorithm=hashes.SHA256(),
        length=SESSION_KEY_SIZE,
        salt=salt,
        info=KDF_INFO,
    ).derive(shared_secret)


def _validate_inputs(
    private_key: X25519PrivateKey,
    peer_public_key_bytes: bytes,
    client_nonce: bytes,
    server_nonce: bytes,
) -> None:
    """Check key types and nonce/public-key sizes before derivation."""
    if not isinstance(private_key, X25519PrivateKey):
        raise KeyExchangeError("private key must be an X25519 private key")

    if not isinstance(peer_public_key_bytes, bytes):
        raise KeyExchangeError("peer public key must be bytes")
    if len(peer_public_key_bytes) != KEY_SIZE:
        raise KeyExchangeError("peer public key must contain 32 bytes")

    if not isinstance(client_nonce, bytes) or len(client_nonce) != NONCE_SIZE:
        raise KeyExchangeError("client nonce must contain 16 bytes")
    if not isinstance(server_nonce, bytes) or len(server_nonce) != NONCE_SIZE:
        raise KeyExchangeError("server nonce must contain 16 bytes")
