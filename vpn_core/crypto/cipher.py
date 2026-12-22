"""Authenticated encryption helpers for MiniVPN messages."""

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305


KEY_SIZE = 32
NONCE_SIZE = 12
TAG_SIZE = 16


class EncryptionError(Exception):
    """Raised when encryption or decryption cannot be completed."""


def encrypt_message(
    plaintext: bytes,
    key: bytes,
    associated_data: bytes | None = None,
) -> bytes:
    """Encrypt a message and return nonce followed by ciphertext."""
    _validate_key(key)
    _validate_bytes(plaintext, "plaintext")
    _validate_optional_bytes(associated_data, "associated_data")

    nonce = os.urandom(NONCE_SIZE)
    cipher = ChaCha20Poly1305(key)
    ciphertext = cipher.encrypt(nonce, plaintext, associated_data)

    return nonce + ciphertext


def decrypt_message(
    encrypted_message: bytes,
    key: bytes,
    associated_data: bytes | None = None,
) -> bytes:
    """Decrypt a message stored as nonce followed by ciphertext."""
    _validate_key(key)
    _validate_bytes(encrypted_message, "encrypted_message")
    _validate_optional_bytes(associated_data, "associated_data")

    minimum_size = NONCE_SIZE + TAG_SIZE
    if len(encrypted_message) < minimum_size:
        raise EncryptionError("Encrypted message is too short.")

    nonce = encrypted_message[:NONCE_SIZE]
    ciphertext = encrypted_message[NONCE_SIZE:]

    cipher = ChaCha20Poly1305(key)

    try:
        return cipher.decrypt(nonce, ciphertext, associated_data)
    except InvalidTag as error:
        raise EncryptionError(
            "Message authentication failed."
        ) from error


def _validate_key(key: bytes) -> None:
    """Check that the encryption key has the required size."""
    _validate_bytes(key, "key")
    if len(key) != KEY_SIZE:
        raise EncryptionError("Key must contain exactly 32 bytes.")


def _validate_bytes(value: bytes, name: str) -> None:
    """Reject values that are not bytes."""
    if not isinstance(value, bytes):
        raise EncryptionError(f"{name} must be bytes.")


def _validate_optional_bytes(value: bytes | None, name: str) -> None:
    """Validate optional associated data."""
    if value is not None:
        _validate_bytes(value, name)
