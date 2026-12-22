"""Serialize and parse the Mini-VPN handshake messages.

The functions in this module only validate and encode message fields.
Signing and signature verification are handled by the handshake layer.
"""

CLIENT_HELLO_TYPE = b"CHLO"
SERVER_HELLO_TYPE = b"SHLO"
PROTOCOL_VERSION = b"minivpn-v1"

EPHEMERAL_KEY_SIZE = 32
NONCE_SIZE = 16
SIGNATURE_SIZE = 64
MAX_CLIENT_ID_SIZE = 64


class MessageFormatError(ValueError):
    """Raised when a handshake message has an invalid format."""


def serialize_client_hello(
    client_id: str,
    ephemeral_public_key: bytes,
    nonce: bytes,
    signature: bytes,
) -> bytes:
    """Encode a CLIENT_HELLO message into bytes."""
    client_id_bytes = _validate_client_id(client_id)
    _validate_field(
        ephemeral_public_key, EPHEMERAL_KEY_SIZE, "ephemeral public key"
    )
    _validate_field(nonce, NONCE_SIZE, "nonce")
    _validate_field(signature, SIGNATURE_SIZE, "signature")

    return (
        CLIENT_HELLO_TYPE
        + PROTOCOL_VERSION
        + bytes([len(client_id_bytes)])
        + client_id_bytes
        + ephemeral_public_key
        + nonce
        + signature
    )


def parse_client_hello(message: bytes) -> dict[str, object]:
    """Validate a CLIENT_HELLO message and return its fields."""
    minimum_size = 4 + len(PROTOCOL_VERSION) + 1 + 1
    if len(message) < minimum_size:
        raise MessageFormatError("CLIENT_HELLO is too short")

    if message[:4] != CLIENT_HELLO_TYPE:
        raise MessageFormatError("invalid CLIENT_HELLO message type")

    version_start = 4
    version_end = version_start + len(PROTOCOL_VERSION)
    if message[version_start:version_end] != PROTOCOL_VERSION:
        raise MessageFormatError("unsupported protocol version")

    client_id_size = message[version_end]
    if not 1 <= client_id_size <= MAX_CLIENT_ID_SIZE:
        raise MessageFormatError("invalid client ID length")

    client_id_start = version_end + 1
    client_id_end = client_id_start + client_id_size
    expected_size = (
        client_id_end + EPHEMERAL_KEY_SIZE + NONCE_SIZE + SIGNATURE_SIZE
    )
    if len(message) != expected_size:
        raise MessageFormatError("CLIENT_HELLO has an invalid length")

    try:
        client_id = message[client_id_start:client_id_end].decode("ascii")
    except UnicodeDecodeError as error:
        raise MessageFormatError(
            "client ID must contain ASCII characters"
        ) from error

    key_start = client_id_end
    nonce_start = key_start + EPHEMERAL_KEY_SIZE
    signature_start = nonce_start + NONCE_SIZE

    return {
        "version": PROTOCOL_VERSION.decode("ascii"),
        "client_id": client_id,
        "ephemeral_public_key": message[key_start:nonce_start],
        "nonce": message[nonce_start:signature_start],
        "signature": message[signature_start:],
    }


def serialize_server_hello(
    ephemeral_public_key: bytes,
    nonce: bytes,
    signature: bytes,
) -> bytes:
    """Encode a SERVER_HELLO message into bytes."""
    _validate_field(
        ephemeral_public_key, EPHEMERAL_KEY_SIZE, "ephemeral public key"
    )
    _validate_field(nonce, NONCE_SIZE, "nonce")
    _validate_field(signature, SIGNATURE_SIZE, "signature")

    return SERVER_HELLO_TYPE + ephemeral_public_key + nonce + signature


def parse_server_hello(message: bytes) -> dict[str, bytes]:
    """Validate a SERVER_HELLO message and return its fields."""
    expected_size = 4 + EPHEMERAL_KEY_SIZE + NONCE_SIZE + SIGNATURE_SIZE
    if len(message) != expected_size:
        raise MessageFormatError("SERVER_HELLO has an invalid length")

    if message[:4] != SERVER_HELLO_TYPE:
        raise MessageFormatError("invalid SERVER_HELLO message type")

    key_start = 4
    nonce_start = key_start + EPHEMERAL_KEY_SIZE
    signature_start = nonce_start + NONCE_SIZE

    return {
        "ephemeral_public_key": message[key_start:nonce_start],
        "nonce": message[nonce_start:signature_start],
        "signature": message[signature_start:],
    }


def _validate_client_id(client_id: str) -> bytes:
    """Check and encode a client ID."""
    try:
        encoded = client_id.encode("ascii")
    except (AttributeError, UnicodeEncodeError) as error:
        raise MessageFormatError(
            "client ID must contain ASCII characters"
        ) from error

    if not 1 <= len(encoded) <= MAX_CLIENT_ID_SIZE:
        raise MessageFormatError(
            "client ID length must be between 1 and 64 bytes"
        )
    return encoded


def _validate_field(value: bytes, expected_size: int, field_name: str) -> None:
    """Check that a binary field has its required size."""
    if not isinstance(value, bytes) or len(value) != expected_size:
        raise MessageFormatError(
            f"{field_name} must contain exactly {expected_size} bytes"
        )
