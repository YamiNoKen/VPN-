"""Encrypted data records for the MiniVPN core."""

import struct

from crypto.cipher import EncryptionError, decrypt_message, encrypt_message
from crypto.replay import ReplayError, ReplayWindow


SEQUENCE_SIZE = 8
MAX_SEQUENCE = (1 << 64) - 1
MIN_ENCRYPTED_SIZE = 12 + 16


class RecordError(ValueError):
    """Raised when a VPN record is invalid or cannot be accepted."""


def create_record(
    plaintext: bytes,
    key: bytes,
    sequence_number: int,
) -> bytes:
    """Build a record with an authenticated sequence number."""
    _validate_sequence(sequence_number)

    if not isinstance(plaintext, bytes):
        raise RecordError("Plaintext must be bytes.")

    header = struct.pack("!Q", sequence_number)

    try:
        encrypted_payload = encrypt_message(
            plaintext,
            key,
            associated_data=header,
        )
    except EncryptionError as error:
        raise RecordError("Could not encrypt the record.") from error

    return header + encrypted_payload


def open_record(
    record: bytes,
    key: bytes,
    replay_window: ReplayWindow,
) -> tuple[int, bytes]:
    """Authenticate, decrypt, then check the record sequence number."""
    if not isinstance(record, bytes):
        raise RecordError("Record must be bytes.")

    if len(record) < SEQUENCE_SIZE + MIN_ENCRYPTED_SIZE:
        raise RecordError("Record is too short.")

    if not isinstance(replay_window, ReplayWindow):
        raise RecordError("A ReplayWindow instance is required.")

    header = record[:SEQUENCE_SIZE]
    encrypted_payload = record[SEQUENCE_SIZE:]
    sequence_number = struct.unpack("!Q", header)[0]

    try:
        plaintext = decrypt_message(
            encrypted_payload,
            key,
            associated_data=header,
        )
    except EncryptionError as error:
        raise RecordError("Record authentication failed.") from error

    try:
        accepted = replay_window.accept(sequence_number)
    except ReplayError as error:
        raise RecordError("Record sequence number is invalid.") from error

    if not accepted:
        raise RecordError("Record has already been received or is too old.")

    return sequence_number, plaintext


def _validate_sequence(sequence_number: int) -> None:
    """Require a sequence number that fits in the record header."""
    if (
        not isinstance(sequence_number, int)
        or isinstance(sequence_number, bool)
        or sequence_number < 0
        or sequence_number > MAX_SEQUENCE
    ):
        raise RecordError(
            "Sequence number must be an unsigned 64-bit integer."
        )
