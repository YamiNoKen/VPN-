"""Key loading and identity validation for the Mini-VPN.

Files used:
- client.key   : client private key (PEM, PKCS8, no password)
- server.pub   : server public key (PEM)
- clients.pub  : authorized clients, one line per client:
                 "<client_id> <base64 public key>"
"""

import base64
import os
import stat
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


class KeyFileError(Exception):
    """Raised when a key file is missing or badly formatted."""


def load_private_key(path: str) -> Ed25519PrivateKey:
    """Load the client private key from a PEM file."""
    data = _read_file(path, "private key")
    try:
        key = serialization.load_pem_private_key(data, password=None)
    except ValueError as error:
        raise KeyFileError(f"invalid private key format in {path}: {error}") from error
    if not isinstance(key, Ed25519PrivateKey):
        raise KeyFileError(f"{path} is not an Ed25519 private key")
    return key


def load_public_key(path: str) -> Ed25519PublicKey:
    """Load a single Ed25519 public key from a PEM file (for example server.pub)."""
    data = _read_file(path, "public key")
    try:
        key = serialization.load_pem_public_key(data)
    except ValueError as error:
        raise KeyFileError(f"invalid public key format in {path}: {error}") from error
    if not isinstance(key, Ed25519PublicKey):
        raise KeyFileError(f"{path} is not an Ed25519 public key")
    return key


def load_authorized_clients(path: str) -> dict[str, Ed25519PublicKey]:
    """Read clients.pub and return a dict: client_id -> public key."""
    text = _read_file(path, "authorized clients").decode("utf-8")
    clients: dict[str, Ed25519PublicKey] = {}
    for line_number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue  # skip empty lines and comments
        client_id, public_key = _parse_client_line(line, path, line_number)
        clients[client_id] = public_key
    return clients


def is_key_file_permission_safe(path: str) -> bool:
    """Return True if only the owner can read or write the file (mode 600)."""
    mode = stat.S_IMODE(os.stat(path).st_mode)
    return mode & 0o077 == 0


def _read_file(path: str, description: str) -> bytes:
    """Read a file, with a clear error if it is missing."""
    file_path = Path(path)
    if not file_path.is_file():
        raise KeyFileError(f"{description} file not found: {path}")
    return file_path.read_bytes()


def _parse_client_line(line: str, path: str, line_number: int) -> tuple[str, Ed25519PublicKey]:
    """Parse one 'client_id base64_key' line into its two parts."""
    parts = line.split()
    if len(parts) != 2:
        raise KeyFileError(f"{path} line {line_number}: expected 'client_id public_key'")
    client_id, encoded_key = parts
    try:
        raw_key = base64.b64decode(encoded_key, validate=True)
        public_key = Ed25519PublicKey.from_public_bytes(raw_key)
    except ValueError as error:
        raise KeyFileError(f"{path} line {line_number}: bad public key ({error})") from error
    return client_id, public_key
