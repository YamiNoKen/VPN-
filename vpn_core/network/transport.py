"""Loopback-only UDP transport for encrypted MiniVPN records."""

import ipaddress
import math
import socket


MAX_DATAGRAM_SIZE = 65507


class TransportError(Exception):
    """Raised when the UDP transport cannot complete an operation."""


class TransportTimeout(TransportError):
    """Raised when no UDP datagram arrives before the timeout."""


class UDPTransport:
    """Send and receive UDP datagrams over the local loopback interface."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 0,
        timeout: float = 1.0,
    ) -> None:
        """Bind a UDP socket to a loopback address."""
        self._validate_address(host, port, allow_zero=True)

        if (
            not isinstance(timeout, (int, float))
            or isinstance(timeout, bool)
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise TransportError("Timeout must be a positive number.")

        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        try:
            self._socket.settimeout(timeout)
            self._socket.bind((host, port))
        except (OSError, OverflowError, ValueError) as error:
            self._socket.close()
            raise TransportError("Could not bind the UDP socket.") from error

        self._closed = False

    @property
    def local_address(self) -> tuple[str, int]:
        """Return the local IP address and port assigned to this socket."""
        self._ensure_open()
        address = self._socket.getsockname()
        return address[0], address[1]

    def send(self, data: bytes, destination: tuple[str, int]) -> None:
        """Send one byte message to another loopback UDP socket."""
        self._ensure_open()

        if not isinstance(data, bytes):
            raise TransportError("UDP data must be bytes.")

        if not data:
            raise TransportError("UDP data cannot be empty.")

        if len(data) > MAX_DATAGRAM_SIZE:
            raise TransportError("UDP data is larger than the datagram limit.")

        if not isinstance(destination, tuple) or len(destination) != 2:
            raise TransportError("Destination must be an (IP, port) tuple.")

        host, port = destination
        self._validate_address(host, port, allow_zero=False)

        try:
            self._socket.sendto(data, (host, port))
        except OSError as error:
            raise TransportError("Could not send the UDP datagram.") from error

    def receive(
        self,
        max_size: int = MAX_DATAGRAM_SIZE,
    ) -> tuple[bytes, tuple[str, int]]:
        """Receive one datagram and return its data and sender address."""
        self._ensure_open()

        if (
            not isinstance(max_size, int)
            or isinstance(max_size, bool)
            or not 1 <= max_size <= MAX_DATAGRAM_SIZE
        ):
            raise TransportError("Receive size is outside the UDP limit.")

        try:
            data, sender = self._socket.recvfrom(max_size)
        except socket.timeout as error:
            raise TransportTimeout(
                "No UDP datagram received in time."
            ) from error
        except OSError as error:
            raise TransportError(
                "Could not receive the UDP datagram."
            ) from error

        return data, (sender[0], sender[1])

    def discard_pending(self) -> int:
        """Discard queued datagrams before a new handshake begins.

        Call this only when no worker thread is receiving from the socket.
        """
        self._ensure_open()
        previous_timeout = self._socket.gettimeout()
        discarded = 0

        try:
            self._socket.setblocking(False)
            while True:
                try:
                    self._socket.recvfrom(MAX_DATAGRAM_SIZE)
                    discarded += 1
                except BlockingIOError:
                    break
        except OSError as error:
            raise TransportError(
                "Could not clear pending UDP datagrams."
            ) from error
        finally:
            if not self._closed:
                self._socket.settimeout(previous_timeout)

        return discarded

    def close(self) -> None:
        """Close the socket. Calling close more than once is safe."""
        if not self._closed:
            self._socket.close()
            self._closed = True

    def __enter__(self) -> "UDPTransport":
        """Allow the transport to be used as a context manager."""
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Close the socket when leaving a context manager."""
        self.close()

    def _ensure_open(self) -> None:
        """Reject operations after the socket has been closed."""
        if self._closed:
            raise TransportError("UDP transport is closed.")

    @staticmethod
    def _validate_address(
        host: str,
        port: int,
        allow_zero: bool,
    ) -> None:
        """Accept only IPv4 loopback addresses and valid UDP ports."""
        if not isinstance(host, str):
            raise TransportError("IP address must be a string.")

        try:
            address = ipaddress.ip_address(host)
        except ValueError as error:
            raise TransportError("A valid IP address is required.") from error

        if address.version != 4 or not address.is_loopback:
            raise TransportError("Only IPv4 loopback addresses are allowed.")

        minimum_port = 0 if allow_zero else 1
        if (
            not isinstance(port, int)
            or isinstance(port, bool)
            or not minimum_port <= port <= 65535
        ):
            raise TransportError("Port must be between 1 and 65535.")
