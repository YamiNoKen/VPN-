"""Tests for MiniVPN session management."""

import pytest

from crypto.session import Session, SessionError


CLIENT_TO_SERVER_KEY = b"c" * 32
SERVER_TO_CLIENT_KEY = b"s" * 32


def make_client_session():
    """Create a client-side session with directional keys."""
    return Session(CLIENT_TO_SERVER_KEY, SERVER_TO_CLIENT_KEY)


def make_server_session():
    """Create a server-side session with reversed directional keys."""
    return Session(SERVER_TO_CLIENT_KEY, CLIENT_TO_SERVER_KEY)


def test_sessions_exchange_records_in_both_directions():
    client = make_client_session()
    server = make_server_session()

    outgoing = client.encrypt(b"hello server")
    incoming = server.encrypt(b"hello client")

    assert server.decrypt(outgoing) == b"hello server"
    assert client.decrypt(incoming) == b"hello client"


def test_outgoing_sequence_starts_at_zero_and_increments():
    session = make_client_session()

    first = session.encrypt(b"first")
    second = session.encrypt(b"second")

    assert int.from_bytes(first[:8], "big") == 0
    assert int.from_bytes(second[:8], "big") == 1
    assert session.next_send_sequence == 2


def test_empty_plaintext_is_supported():
    client = make_client_session()
    server = make_server_session()

    assert server.decrypt(client.encrypt(b"")) == b""


def test_invalid_record_does_not_advance_send_sequence():
    session = make_client_session()

    with pytest.raises(SessionError, match="outgoing"):
        session.encrypt("not bytes")

    assert session.next_send_sequence == 0


def test_duplicate_incoming_record_is_rejected():
    client = make_client_session()
    server = make_server_session()
    record = client.encrypt(b"message")

    assert server.decrypt(record) == b"message"

    with pytest.raises(SessionError, match="incoming"):
        server.decrypt(record)


def test_wrong_direction_key_cannot_decrypt_record():
    client = make_client_session()
    wrong_receiver = Session(b"x" * 32, b"z" * 32)
    record = client.encrypt(b"private message")

    with pytest.raises(SessionError, match="incoming"):
        wrong_receiver.decrypt(record)


@pytest.mark.parametrize(
    "send_key, receive_key",
    [
        (b"short", SERVER_TO_CLIENT_KEY),
        (CLIENT_TO_SERVER_KEY, b"short"),
        ("not bytes", SERVER_TO_CLIENT_KEY),
        (CLIENT_TO_SERVER_KEY, None),
    ],
)
def test_session_rejects_invalid_keys(send_key, receive_key):
    with pytest.raises(SessionError, match="32 bytes"):
        Session(send_key, receive_key)


def test_session_rejects_same_key_for_both_directions():
    with pytest.raises(SessionError, match="must be different"):
        Session(CLIENT_TO_SERVER_KEY, CLIENT_TO_SERVER_KEY)


def test_closed_session_rejects_encryption_and_decryption():
    client = make_client_session()
    server = make_server_session()
    record = client.encrypt(b"message")
    client.close()
    server.close()

    assert client.is_active is False
    assert server.is_active is False

    with pytest.raises(SessionError, match="closed"):
        client.encrypt(b"another message")

    with pytest.raises(SessionError, match="closed"):
        server.decrypt(record)


def test_session_closes_when_send_sequence_is_exhausted():
    session = make_client_session()
    session._next_send_sequence = (1 << 64)

    with pytest.raises(SessionError, match="exhausted"):
        session.encrypt(b"message")

    assert session.is_active is False
