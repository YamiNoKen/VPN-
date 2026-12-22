"""Manage one isolated MiniVPN packet-loop connection."""

import threading
from dataclasses import dataclass

from network.packet_loop import (
    PacketLoop,
    PacketLoopStats,
    PacketLoopStatus,
)


class ConnectionManagerError(Exception):
    """Raised when a connection cannot be managed safely."""


@dataclass(frozen=True)
class ConnectionHealth:
    """A read-only snapshot of the current connection health."""

    status: str
    is_healthy: bool
    last_activity: float | None
    error_message: str | None


class ConnectionManager:
    """Provide one simple interface for one packet-loop connection."""

    def __init__(self, packet_loop: PacketLoop) -> None:
        """Store the packet loop that this manager controls."""
        if not isinstance(packet_loop, PacketLoop):
            raise ConnectionManagerError(
                "A PacketLoop instance is required."
            )

        self._packet_loop = packet_loop
        self._lock = threading.Lock()

    @property
    def status(self) -> str:
        """Return the current connection lifecycle state."""
        return self._packet_loop.status

    @property
    def stats(self) -> PacketLoopStats:
        """Return the latest packet and byte statistics."""
        return self._packet_loop.stats

    @property
    def error(self) -> Exception | None:
        """Return the packet-loop error, if one has occurred."""
        return self._packet_loop.error

    @property
    def health(self) -> ConnectionHealth:
        """Return a simple health snapshot for the dashboard."""
        status = self._packet_loop.status
        error = self._packet_loop.error

        return ConnectionHealth(
            status=status,
            is_healthy=(
                status == PacketLoopStatus.RUNNING and error is None
            ),
            last_activity=self._packet_loop.last_activity,
            error_message=str(error) if error is not None else None,
        )

    def start(self) -> None:
        """Start the managed connection if it is not already active."""
        with self._lock:
            if self._packet_loop.is_running:
                raise ConnectionManagerError(
                    "A connection is already active."
                )

            self._packet_loop.start()

    def stop(self) -> None:
        """Stop the managed connection and wait for its workers."""
        with self._lock:
            self._packet_loop.stop()
