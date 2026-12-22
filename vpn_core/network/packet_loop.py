"""Run continuous packet forwarding over an isolated loopback connection."""

import ipaddress
import math
import threading
import time
from dataclasses import dataclass

from crypto.session import Session, SessionError
from network.transport import (
    TransportError,
    TransportTimeout,
    UDPTransport,
)
from network.tun import MemoryTUN, TunError, TunTimeout


@dataclass(frozen=True)
class PacketLoopStats:
    """A read-only snapshot of packet-loop activity."""

    packets_sent: int
    packets_received: int
    bytes_sent: int
    bytes_received: int
    packets_rejected: int
    uptime_seconds: float
    is_running: bool


class PacketLoopStatus:
    """Available packet-loop lifecycle states."""

    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    ERROR = "ERROR"
    INACTIVE = "INACTIVE"


class PacketLoopError(Exception):
    """Raised when the packet-processing loop cannot run safely."""


class PacketLoop:
    """Forward synthetic packets in both directions until stopped."""

    def __init__(
        self,
        transport: UDPTransport,
        tun: MemoryTUN,
        session: Session,
        peer_address: tuple[str, int],
        poll_interval: float = 0.05,
        idle_timeout: float | None = 30.0,
    ) -> None:
        """Store the isolated transport, adapter, session, and peer."""
        self._validate_components(
            transport, tun, session, peer_address, poll_interval,
            idle_timeout,
        )
        self._transport = transport
        self._tun = tun
        self._session = session
        self._peer_address = peer_address
        self._poll_interval = poll_interval
        self._idle_timeout = idle_timeout
        self._stop_event = threading.Event()
        self._threads: list[threading.Thread] = []
        self._error: Exception | None = None
        self._running = False
        self._status = PacketLoopStatus.STOPPED
        self._stats_lock = threading.Lock()
        self._active_workers = 0
        self._packets_sent = 0
        self._packets_received = 0
        self._bytes_sent = 0
        self._bytes_received = 0
        self._packets_rejected = 0
        self._uptime_seconds = 0.0
        self._started_at: float | None = None
        self._last_activity: float | None = None
        self._last_activity_monotonic: float | None = None

    @property
    def is_running(self) -> bool:
        """Return whether the packet loop is running."""
        with self._stats_lock:
            return self._running

    @property
    def status(self) -> str:
        """Return STOPPED, RUNNING, or ERROR."""
        with self._stats_lock:
            return self._status

    @property
    def stats(self) -> PacketLoopStats:
        """Return a thread-safe snapshot of packet counters and uptime."""
        with self._stats_lock:
            uptime = self._uptime_seconds
            if self._started_at is not None:
                uptime += time.monotonic() - self._started_at

            return PacketLoopStats(
                packets_sent=self._packets_sent,
                packets_received=self._packets_received,
                bytes_sent=self._bytes_sent,
                bytes_received=self._bytes_received,
                packets_rejected=self._packets_rejected,
                uptime_seconds=uptime,
                is_running=self._running,
            )

    @property
    def last_activity(self) -> float | None:
        """Return the Unix timestamp of the last successful packet activity."""
        with self._stats_lock:
            return self._last_activity

    @property
    def error(self) -> Exception | None:
        """Return the first error raised by a forwarding thread."""
        with self._stats_lock:
            return self._error

    def start(self) -> None:
        """Start one worker for outgoing and one for incoming packets."""
        with self._stats_lock:
            if self._running:
                raise PacketLoopError("Packet loop is already running.")

            if not self._session.is_active:
                raise PacketLoopError(
                    "Session must be active before starting."
                )

            self._stop_event.clear()
            self._error = None
            self._started_at = time.monotonic()
            self._last_activity = None
            self._last_activity_monotonic = self._started_at
            self._active_workers = 2
            self._running = True
            self._status = PacketLoopStatus.RUNNING

        self._threads = [
            threading.Thread(
                target=self._send_loop,
                name="minivpn-send",
                daemon=True,
            ),
            threading.Thread(
                target=self._receive_loop,
                name="minivpn-receive",
                daemon=True,
            ),
        ]

        try:
            for thread in self._threads:
                thread.start()
        except RuntimeError as error:
            self._set_error(error)
            self._stop_event.set()
            for thread in self._threads:
                if thread.ident is not None:
                    thread.join()
            raise PacketLoopError("Could not start packet workers.") from error

    def stop(self, join_timeout: float = 2.0) -> None:
        """Ask both workers to stop and wait for their completion."""
        if (
            not isinstance(join_timeout, (int, float))
            or isinstance(join_timeout, bool)
            or not math.isfinite(join_timeout)
            or join_timeout <= 0
        ):
            raise PacketLoopError("Join timeout must be a positive number.")

        self._stop_event.set()

        for thread in self._threads:
            if thread.ident is not None:
                thread.join(join_timeout)

        if any(thread.is_alive() for thread in self._threads):
            raise PacketLoopError("Packet workers did not stop in time.")

        with self._stats_lock:
            self._finish_uptime()
            self._running = False
            if self._status not in (
                PacketLoopStatus.ERROR,
                PacketLoopStatus.INACTIVE,
            ):
                self._status = PacketLoopStatus.STOPPED

    def _send_loop(self) -> None:
        """Read synthetic packets and send encrypted records."""
        try:
            while not self._stop_event.is_set():
                if not self._check_session():
                    return
                if not self._check_activity_timeout():
                    return

                try:
                    packet = self._tun.read_packet(
                        timeout=self._poll_interval
                    )
                except TunTimeout:
                    if not self._check_activity_timeout():
                        return
                    continue
                except TunError as error:
                    self._set_error(error)
                    return

                try:
                    record = self._session.encrypt(packet)
                    self._transport.send(record, self._peer_address)
                    with self._stats_lock:
                        self._packets_sent += 1
                        self._bytes_sent += len(packet)
                    self._record_activity()
                except (SessionError, TransportError) as error:
                    self._set_error(error)
                    return
        finally:
            self._worker_finished()

    def _receive_loop(self) -> None:
        """Receive records from the expected peer and write packets."""
        try:
            while not self._stop_event.is_set():
                if not self._check_session():
                    return
                if not self._check_activity_timeout():
                    return

                try:
                    record, sender = self._transport.receive()
                except TransportTimeout:
                    if not self._check_activity_timeout():
                        return
                    continue
                except TransportError as error:
                    self._set_error(error)
                    return

                if sender != self._peer_address:
                    with self._stats_lock:
                        self._packets_rejected += 1
                    continue

                try:
                    packet = self._session.decrypt(record)
                    self._tun.write_packet(packet)
                    with self._stats_lock:
                        self._packets_received += 1
                        self._bytes_received += len(packet)
                    self._record_activity()
                except SessionError as error:
                    with self._stats_lock:
                        self._packets_rejected += 1
                    self._set_error(error)
                    return
                except TunError as error:
                    self._set_error(error)
                    return
        finally:
            self._worker_finished()

    def _record_activity(self) -> None:
        """Record the time of a successfully forwarded packet."""
        now = time.monotonic()
        with self._stats_lock:
            self._last_activity = time.time()
            self._last_activity_monotonic = now

    def _check_activity_timeout(self) -> bool:
        """Stop the loop when no packet activity occurs within the limit."""
        if self._idle_timeout is None:
            return True

        with self._stats_lock:
            last_activity = self._last_activity_monotonic
            if last_activity is None:
                return True
            if time.monotonic() - last_activity <= self._idle_timeout:
                return True
            self._status = PacketLoopStatus.INACTIVE

        self._stop_event.set()
        return False

    def _check_session(self) -> bool:
        """Stop the loop if its session has been closed externally."""
        if self._session.is_active:
            return True

        self._set_error(SessionError("Session became inactive."))
        return False

    def _set_error(self, error: Exception) -> None:
        """Record a worker error and request both workers to stop."""
        with self._stats_lock:
            if self._error is None:
                self._error = error
            self._status = PacketLoopStatus.ERROR

        self._stop_event.set()

    def _worker_finished(self) -> None:
        """Update lifecycle state after one forwarding worker exits."""
        with self._stats_lock:
            self._active_workers = max(0, self._active_workers - 1)
            if self._active_workers == 0:
                self._running = False
                self._finish_uptime()
                if self._status == PacketLoopStatus.RUNNING:
                    self._status = PacketLoopStatus.STOPPED

    def _finish_uptime(self) -> None:
        """Freeze uptime when the last worker has stopped."""
        if self._started_at is not None:
            self._uptime_seconds += time.monotonic() - self._started_at
            self._started_at = None

    @staticmethod
    def _validate_components(
        transport: UDPTransport,
        tun: MemoryTUN,
        session: Session,
        peer_address: tuple[str, int],
        poll_interval: float,
        idle_timeout: float | None,
    ) -> None:
        """Require the loopback transport and in-memory TUN adapter."""
        if not isinstance(transport, UDPTransport):
            raise PacketLoopError("A UDPTransport instance is required.")

        if not isinstance(tun, MemoryTUN):
            raise PacketLoopError("A MemoryTUN instance is required.")

        if not isinstance(session, Session):
            raise PacketLoopError("A Session instance is required.")

        if (
            not isinstance(peer_address, tuple)
            or len(peer_address) != 2
            or not isinstance(peer_address[0], str)
        ):
            raise PacketLoopError("Peer address must be an (IP, port) tuple.")

        try:
            address = ipaddress.ip_address(peer_address[0])
        except ValueError as error:
            raise PacketLoopError("Peer IP address is invalid.") from error

        port = peer_address[1]
        if (
            address.version != 4
            or not address.is_loopback
            or not isinstance(port, int)
            or isinstance(port, bool)
            or not 1 <= port <= 65535
        ):
            raise PacketLoopError(
                "Peer must be a valid IPv4 loopback address."
            )

        if idle_timeout is not None and (
            not isinstance(idle_timeout, (int, float))
            or isinstance(idle_timeout, bool)
            or not math.isfinite(idle_timeout)
            or idle_timeout <= 0
        ):
            raise PacketLoopError(
                "Idle timeout must be a positive number or None."
            )

        if (
            not isinstance(poll_interval, (int, float))
            or isinstance(poll_interval, bool)
            or not math.isfinite(poll_interval)
            or poll_interval <= 0
        ):
            raise PacketLoopError("Poll interval must be a positive number.")
