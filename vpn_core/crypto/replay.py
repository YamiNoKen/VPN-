"""Replay protection for received MiniVPN packets."""


WINDOW_SIZE = 64


class ReplayError(ValueError):
    """Raised when a packet sequence number is invalid."""


class ReplayWindow:
    """Track recently received sequence numbers."""

    def __init__(self) -> None:
        self.highest_sequence = -1
        self.received_bitmap = 0
        self.window_mask = (1 << WINDOW_SIZE) - 1

    def accept(self, sequence_number: int) -> bool:
        """Accept a new sequence number and reject duplicates or old ones."""
        self._validate_sequence(sequence_number)

        if self.highest_sequence == -1:
            self.highest_sequence = sequence_number
            self.received_bitmap = 1
            return True

        if sequence_number > self.highest_sequence:
            shift = sequence_number - self.highest_sequence

            if shift >= WINDOW_SIZE:
                self.received_bitmap = 1
            else:
                self.received_bitmap = (
                    (self.received_bitmap << shift) | 1
                ) & self.window_mask

            self.highest_sequence = sequence_number
            return True

        distance = self.highest_sequence - sequence_number

        if distance >= WINDOW_SIZE:
            return False

        packet_bit = 1 << distance
        if self.received_bitmap & packet_bit:
            return False

        self.received_bitmap |= packet_bit
        return True

    @staticmethod
    def _validate_sequence(sequence_number: int) -> None:
        """Require a non-negative integer sequence number."""
        if (
            not isinstance(sequence_number, int)
            or isinstance(sequence_number, bool)
            or sequence_number < 0
        ):
            raise ReplayError(
                "Sequence number must be a non-negative integer."
            )
