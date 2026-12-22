"""Tests for ChaCha20-Poly1305 message encryption."""

import pytest

from crypto.cipher import (
    EncryptionError,
    decrypt_message,
    encrypt_message,
)


def test_encrypt_and_decrypt_message():
    key = b"k" * 32
    plaintext = b"MiniVPN test message"

    encrypted = encrypt_message(plaintext, key)

    assert decrypt_message(encrypted, key) == plaintext


def test_encryption_uses_a_new_nonce():
    key = b"k" * 32
    plaintext = b"same message"

    first = encrypt_message(plaintext, key)
    second = encrypt_message(plaintext, key)

    assert first[:12] != second[:12]


def test_decrypt_rejects_wrong_key():
    encrypted = encrypt_message(b"message", b"k" * 32)

    with pytest.raises(EncryptionError):
        decrypt_message(encrypted, b"z" * 32)


def test_decrypt_rejects_modified_ciphertext():
    encrypted = bytearray(encrypt_message(b"message", b"k" * 32))
    encrypted[-1] ^= 1

    with pytest.raises(EncryptionError):
        decrypt_message(bytes(encrypted), b"k" * 32)


def test_decrypt_rejects_modified_nonce():
    encrypted = bytearray(encrypt_message(b"message", b"k" * 32))
    encrypted[0] ^= 1

    with pytest.raises(EncryptionError):
        decrypt_message(bytes(encrypted), b"k" * 32)


def test_associated_data_is_authenticated():
    key = b"k" * 32
    encrypted = encrypt_message(
        b"message",
        key,
        associated_data=b"header",
    )

    with pytest.raises(EncryptionError):
        decrypt_message(
            encrypted,
            key,
            associated_data=b"changed",
        )


def test_rejects_wrong_key_size():
    with pytest.raises(EncryptionError):
        encrypt_message(b"message", b"short")


def test_rejects_short_encrypted_message():
    with pytest.raises(EncryptionError):
        decrypt_message(b"too short", b"k" * 32)


def test_rejects_non_bytes_plaintext():
    with pytest.raises(EncryptionError):
        encrypt_message("message", b"k" * 32)
