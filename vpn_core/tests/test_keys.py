"""Tests for crypto/keys.py."""

import base64
import os

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from crypto.keys import (
    KeyFileError,
    is_key_file_permission_safe,
    load_authorized_clients,
    load_private_key,
    load_public_key,
)


def write_private_key(path, key: Ed25519PrivateKey) -> None:
    """Helper: save a private key as PEM, the same format keygen will use."""
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    path.write_bytes(pem)


def test_load_private_key_roundtrip(tmp_path):
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "client.key"
    write_private_key(path, key)
    loaded = load_private_key(str(path))
    assert (
        loaded.public_key().public_bytes_raw()
        == key.public_key().public_bytes_raw()
    )


def test_load_private_key_missing_file(tmp_path):
    with pytest.raises(KeyFileError, match="not found"):
        load_private_key(str(tmp_path / "missing.key"))


def test_load_private_key_bad_content(tmp_path):
    path = tmp_path / "client.key"
    path.write_text("this is not a key")
    with pytest.raises(KeyFileError, match="invalid private key"):
        load_private_key(str(path))


def test_load_public_key_roundtrip(tmp_path):
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "server.pub"
    path.write_bytes(
        key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    loaded = load_public_key(str(path))
    assert loaded.public_bytes_raw() == key.public_key().public_bytes_raw()


def test_load_authorized_clients(tmp_path):
    key = Ed25519PrivateKey.generate().public_key()
    encoded = base64.b64encode(key.public_bytes_raw()).decode()
    path = tmp_path / "clients.pub"
    path.write_text(f"# comment line\n\nclient1 {encoded}\n")
    clients = load_authorized_clients(str(path))
    assert list(clients) == ["client1"]
    assert clients["client1"].public_bytes_raw() == key.public_bytes_raw()


def test_load_authorized_clients_bad_line(tmp_path):
    path = tmp_path / "clients.pub"
    path.write_text("client1\n")
    with pytest.raises(KeyFileError, match="expected 'client_id public_key'"):
        load_authorized_clients(str(path))


def test_permission_check_detects_open_file(tmp_path):
    path = tmp_path / "client.key"
    path.write_text("x")
    os.chmod(path, 0o600)
    assert is_key_file_permission_safe(str(path)) is True
    os.chmod(path, 0o644)
    assert is_key_file_permission_safe(str(path)) is False
