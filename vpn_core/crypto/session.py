"""Manage the active state of one MiniVPN encrypted session."""

from crypto.cipher import KEY_SIZE
from crypto.record import MAX_SEQUENCE, RecordError, create_record, open_record
from crypto.replay import ReplayWindow


class SessionError(Exception):
    """Raised when an operation cannot be performed on a session."""


class Session:
    """Encrypt outgoing data and validate incoming data for one session.

    The caller must provide different keys for each traffic direction.
    """

    def __init__(self, send_key: bytes, receive_key: bytes) -> None:
        """Create a session with separate sending and receiving keys."""
        self._validate_key(send_key, "send_key")
        self._validate_key(receive_key, "receive_key")

        if send_key == receive_key:
            raise SessionError(
                "Sending and receiving keys must be different."
            )

        self._send_key = send_key
        self._receive_key = receive_key
        self._next_send_sequence = 0
        self._receive_window = ReplayWindow()
        self._active = True

    @property
    def is_active(self) -> bool:
        """Return whether the session can still process records."""
        return self._active

    @property
    def next_send_sequence(self) -> int:
        """Return the next outgoing sequence number."""
        return self._next_send_sequence

    def encrypt(self, plaintext: bytes) -> bytes:
        """Create an encrypted record and advance the send sequence."""
        self._ensure_active()

        if self._next_send_sequence > MAX_SEQUENCE:
            self.close()
            raise SessionError("Sending sequence number is exhausted.")

        try:
            record = create_record(
                plaintext,
                self._send_key,
                self._next_send_sequence,
            )
        except RecordError as error:
            raise SessionError("Could not create outgoing record.") from error

        self._next_send_sequence += 1
        return record

    def decrypt(self, record: bytes) -> bytes:
        """Authenticate and decrypt one incoming record."""
        self._ensure_active()

        try:
            _, plaintext = open_record(
                record,
                self._receive_key,
                self._receive_window,
            )
        except RecordError as error:
            raise SessionError("Could not accept incoming record.") from error

        return plaintext

    def close(self) -> None:
        """Close the session and prevent further record processing."""
        self._active = False

    def _ensure_active(self) -> None:
        """Reject operations after the session has been closed."""
        if not self._active:
            raise SessionError("Session is closed.")

    @staticmethod
    def _validate_key(key: bytes, name: str) -> None:
        """Require a 32-byte key for each traffic direction."""
        if not isinstance(key, bytes) or len(key) != KEY_SIZE:
            raise SessionError(f"{name} must contain exactly 32 bytes.")
