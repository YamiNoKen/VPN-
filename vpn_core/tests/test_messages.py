"""Tests for handshake message serialization and validation."""

import pytest

from crypto.messages import (
    MessageFormatError,
    parse_client_hello,
    parse_server_hello,
    serialize_client_hello,
    serialize_server_hello,
)


def test_client_hello_roundtrip():
    original = {
        "client_id": "client1",
        "ephemeral_public_key": b"a" * 32,
        "nonce": b"b" * 16,
        "signature": b"c" * 64,
    }

    message = serialize_client_hello(**original)
    parsed = parse_client_hello(message)

    assert parsed["client_id"] == original["client_id"]
    assert parsed["ephemeral_public_key"] == original["ephemeral_public_key"]
    assert parsed["nonce"] == original["nonce"]
    assert parsed["signature"] == original["signature"]
    assert parsed["version"] == "minivpn-v1"


def test_client_hello_rejects_truncated_message():
    message = serialize_client_hello(
        "client1", b"a" * 32, b"b" * 16, b"c" * 64
    )

    with pytest.raises(MessageFormatError):
        parse_client_hello(message[:-1])


def test_client_hello_rejects_extra_bytes():
    message = serialize_client_hello(
        "client1", b"a" * 32, b"b" * 16, b"c" * 64
    )

    with pytest.raises(MessageFormatError):
        parse_client_hello(message + b"x")


def test_client_hello_rejects_unknown_version():
    message = bytearray(
        serialize_client_hello(
            "client1", b"a" * 32, b"b" * 16, b"c" * 64
        )
    )
    message[4] = ord("X")

    with pytest.raises(
        MessageFormatError, match="unsupported protocol version"
    ):
        parse_client_hello(bytes(message))


def test_client_hello_rejects_wrong_field_size():
    with pytest.raises(MessageFormatError):
        serialize_client_hello(
            "client1", b"a" * 31, b"b" * 16, b"c" * 64
        )


def test_server_hello_roundtrip():
    original = {
        "ephemeral_public_key": b"a" * 32,
        "nonce": b"b" * 16,
        "signature": b"c" * 64,
    }

    message = serialize_server_hello(**original)
    parsed = parse_server_hello(message)

    assert parsed == original


def test_server_hello_rejects_invalid_length():
    message = serialize_server_hello(
        b"a" * 32, b"b" * 16, b"c" * 64
    )

    with pytest.raises(MessageFormatError):
        parse_server_hello(message[:-1])


def test_server_hello_rejects_wrong_message_type():
    message = bytearray(
        serialize_server_hello(
            b"a" * 32, b"b" * 16, b"c" * 64
        )
    )
    message[:4] = b"NOPE"

    with pytest.raises(MessageFormatError, match="message type"):
        parse_server_hello(bytes(message))
