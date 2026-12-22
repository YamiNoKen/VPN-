"""In-memory TUN adapter for isolated MiniVPN packet-flow tests."""

import math
from queue import Empty, Queue


MAX_PACKET_SIZE = 65535


class TunError(Exception):
    """Raised when the in-memory TUN adapter cannot complete an operation."""


class TunTimeout(TunError):
    """Raised when no packet is available before the timeout."""


class MemoryTUN:
    """Simulate a TUN interface without changing the host network."""

    def __init__(self) -> None:
        """Create separate queues for incoming and outgoing packets."""
        self._incoming: Queue[bytes | None] = Queue()
        self._outgoing: Queue[bytes | None] = Queue()
        self._closed = False

    def inject_packet(self, packet: bytes) -> None:
        """Add a synthetic packet to the incoming side of the adapter."""
        self._validate_packet(packet)
        self._ensure_open()
        self._incoming.put(packet)

    def read_packet(self, timeout: float | None = None) -> bytes:
        """Read the next incoming packet."""
        return self._read_from_queue(self._incoming, timeout)

    def write_packet(self, packet: bytes) -> None:
        """Write a packet to the outgoing side of the adapter."""
        self._validate_packet(packet)
        self._ensure_open()
        self._outgoing.put(packet)

    def read_written_packet(self, timeout: float | None = None) -> bytes:
        """Read a packet previously written by the adapter."""
        return self._read_from_queue(self._outgoing, timeout)

    def close(self) -> None:
        """Close the adapter and wake up any waiting readers."""
        if not self._closed:
            self._closed = True
            self._incoming.put(None)
            self._outgoing.put(None)

    def __enter__(self) -> "MemoryTUN":
        """Allow use as a context manager."""
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Close the adapter when leaving a context manager."""
        self.close()

    def _read_from_queue(
        self,
        packet_queue: Queue[bytes | None],
        timeout: float | None,
    ) -> bytes:
        """Read one packet and translate an empty queue into TunTimeout."""
        self._ensure_open()
        self._validate_timeout(timeout)

        try:
            if timeout is None:
                packet = packet_queue.get()
            else:
                packet = packet_queue.get(timeout=timeout)
        except Empty as error:
            raise TunTimeout(
                "No packet available before the timeout."
            ) from error

        if packet is None:
            raise TunError("Memory TUN is closed.")

        return packet

    def _ensure_open(self) -> None:
        """Reject operations after the adapter has been closed."""
        if self._closed:
            raise TunError("Memory TUN is closed.")

    @staticmethod
    def _validate_packet(packet: bytes) -> None:
        """Accept non-empty byte packets within the IPv4/IPv6 size limit."""
        if not isinstance(packet, bytes):
            raise TunError("Packet must be bytes.")

        if not packet:
            raise TunError("Packet cannot be empty.")

        if len(packet) > MAX_PACKET_SIZE:
            raise TunError("Packet is larger than the supported limit.")

    @staticmethod
    def _validate_timeout(timeout: float | None) -> None:
        """Accept no timeout or a positive finite timeout."""
        if timeout is None:
            return

        if (
            not isinstance(timeout, (int, float))
            or isinstance(timeout, bool)
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise TunError("Timeout must be a positive number or None.")
