"""Tests for encrypted VPN data records."""

import pytest

from crypto.cipher import encrypt_message
from crypto.record import RecordError, create_record, open_record
from crypto.replay import ReplayWindow


KEY = b"r" * 32


def test_record_roundtrip():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 1)

    sequence_number, plaintext = open_record(record, KEY, replay_window)

    assert sequence_number == 1
    assert plaintext == b"hello"


def test_record_supports_empty_plaintext():
    replay_window = ReplayWindow()
    record = create_record(b"", KEY, 0)

    assert open_record(record, KEY, replay_window) == (0, b"")


def test_record_rejects_duplicate_sequence_number():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 4)

    open_record(record, KEY, replay_window)

    with pytest.raises(RecordError, match="already"):
        open_record(record, KEY, replay_window)


def test_record_rejects_tampered_sequence_number():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 5)
    tampered_record = (6).to_bytes(8, "big") + record[8:]

    with pytest.raises(RecordError, match="authentication"):
        open_record(tampered_record, KEY, replay_window)

    assert replay_window.highest_sequence == -1


def test_record_rejects_tampered_ciphertext():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 2)
    tampered_record = record[:-1] + bytes([record[-1] ^ 1])

    with pytest.raises(RecordError, match="authentication"):
        open_record(tampered_record, KEY, replay_window)

    assert replay_window.highest_sequence == -1


def test_record_rejects_wrong_key():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 2)

    with pytest.raises(RecordError, match="authentication"):
        open_record(record, b"x" * 32, replay_window)

    assert replay_window.highest_sequence == -1


def test_record_accepts_out_of_order_records():
    replay_window = ReplayWindow()
    first_record = create_record(b"first", KEY, 10)
    second_record = create_record(b"second", KEY, 8)

    assert open_record(first_record, KEY, replay_window) == (10, b"first")
    assert open_record(second_record, KEY, replay_window) == (8, b"second")


def test_record_rejects_record_outside_replay_window():
    replay_window = ReplayWindow()
    newest_record = create_record(b"new", KEY, 100)
    old_record = create_record(b"old", KEY, 30)

    open_record(newest_record, KEY, replay_window)

    with pytest.raises(RecordError, match="already"):
        open_record(old_record, KEY, replay_window)


def test_record_rejects_short_input():
    with pytest.raises(RecordError, match="too short"):
        open_record(b"short", KEY, ReplayWindow())


def test_record_rejects_non_bytes_input():
    with pytest.raises(RecordError, match="must be bytes"):
        open_record("not bytes", KEY, ReplayWindow())


def test_record_rejects_invalid_replay_window():
    record = create_record(b"hello", KEY, 1)

    with pytest.raises(RecordError, match="ReplayWindow"):
        open_record(record, KEY, None)


@pytest.mark.parametrize("sequence_number", [-1, 1.5, None, True])
def test_create_record_rejects_invalid_sequence_number(sequence_number):
    with pytest.raises(RecordError, match="Sequence number"):
        create_record(b"hello", KEY, sequence_number)


def test_create_record_rejects_sequence_number_overflow():
    with pytest.raises(RecordError, match="Sequence number"):
        create_record(b"hello", KEY, 1 << 64)


def test_create_record_rejects_non_bytes_plaintext():
    with pytest.raises(RecordError, match="Plaintext"):
        create_record("hello", KEY, 1)


def test_record_authentication_failure_does_not_advance_window():
    replay_window = ReplayWindow()
    record = create_record(b"hello", KEY, 50)
    invalid_record = record[:-1] + bytes([record[-1] ^ 1])

    with pytest.raises(RecordError):
        open_record(invalid_record, KEY, replay_window)

    assert replay_window.highest_sequence == -1
