"""Provide a simple client interface for the isolated MiniVPN core."""

import ipaddress
import math
import threading

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from crypto.session import Session
from network.connection import connect_client
from network.connection_manager import ConnectionHealth, ConnectionManager
from network.packet_loop import (
    PacketLoop,
    PacketLoopStats,
    PacketLoopStatus,
)
from network.transport import UDPTransport
from network.tun import MemoryTUN


class VPNClientError(Exception):
    """Raised when the VPN client cannot complete an operation."""


class VPNClientStatus:
    """Available client lifecycle states."""

    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    INACTIVE = "INACTIVE"
    ERROR = "ERROR"


class VPNClient:
    """Coordinate handshake, session setup, and packet forwarding."""

    def __init__(
        self,
        transport: UDPTransport,
        tun: MemoryTUN,
        server_address: tuple[str, int],
        client_id: str,
        client_signing_key: Ed25519PrivateKey,
        server_public_key: Ed25519PublicKey,
        poll_interval: float = 0.05,
        idle_timeout: float | None = 30.0,
    ) -> None:
        """Store client settings and externally managed local components."""
        self._validate_inputs(
            transport,
            tun,
            server_address,
            client_id,
            client_signing_key,
            server_public_key,
            poll_interval,
            idle_timeout,
        )
        self._transport = transport
        self._tun = tun
        self._server_address = server_address
        self._client_id = client_id
        self._client_signing_key = client_signing_key
        self._server_public_key = server_public_key
        self._poll_interval = poll_interval
        self._idle_timeout = idle_timeout
        self._manager: ConnectionManager | None = None
        self._session: Session | None = None
        self._status = VPNClientStatus.DISCONNECTED
        self._error: Exception | None = None
        self._lock = threading.Lock()

    @property
    def status(self) -> str:
        """Return the client connection state."""
        with self._lock:
            if self._manager is None:
                return self._status

            loop_status = self._manager.status
            if loop_status == PacketLoopStatus.RUNNING:
                return VPNClientStatus.CONNECTED
            if loop_status == PacketLoopStatus.INACTIVE:
                return VPNClientStatus.INACTIVE
            if loop_status == PacketLoopStatus.ERROR:
                return VPNClientStatus.ERROR
            return VPNClientStatus.DISCONNECTED

    @property
    def stats(self) -> PacketLoopStats | None:
        """Return packet statistics after a connection has been created."""
        with self._lock:
            if self._manager is None:
                return None
            return self._manager.stats

    @property
    def health(self) -> ConnectionHealth | None:
        """Return connection health after a connection has been created."""
        with self._lock:
            if self._manager is None:
                return None
            return self._manager.health

    @property
    def error(self) -> Exception | None:
        """Return the most recent client or packet-loop error."""
        with self._lock:
            if self._manager is not None and self._manager.error is not None:
                return self._manager.error
            return self._error

    def connect(self) -> None:
        """Authenticate with the local server and start packet forwarding."""
        with self._lock:
            if self._manager is not None and (
                self._manager.status == PacketLoopStatus.RUNNING
            ):
                raise VPNClientError("VPN client is already connected.")

            if self._manager is not None:
                self._manager.stop()
            if self._session is not None:
                self._session.close()

            self._manager = None
            self._session = None
            self._status = VPNClientStatus.CONNECTING
            self._error = None
            session = None

            try:
                self._transport.discard_pending()
                session = connect_client(
                    self._transport,
                    self._server_address,
                    self._client_id,
                    self._client_signing_key,
                    self._server_public_key,
                )
                packet_loop = PacketLoop(
                    self._transport,
                    self._tun,
                    session,
                    self._server_address,
                    poll_interval=self._poll_interval,
                    idle_timeout=self._idle_timeout,
                )
                manager = ConnectionManager(packet_loop)
                manager.start()
            except Exception as error:
                if session is not None:
                    session.close()
                self._status = VPNClientStatus.ERROR
                self._error = error
                raise VPNClientError(
                    "Could not establish the VPN client connection: "
                    f"{error}"
                ) from error

            self._session = session
            self._manager = manager
            self._status = VPNClientStatus.CONNECTED

    def disconnect(self) -> None:
        """Stop forwarding and close the current encrypted session."""
        with self._lock:
            if self._manager is not None:
                try:
                    self._manager.stop()
                except Exception as error:
                    self._error = error
                    self._status = VPNClientStatus.ERROR
                    raise VPNClientError(
                        "Could not stop the VPN client cleanly."
                    ) from error

            if self._session is not None:
                self._session.close()

            self._session = None
            self._manager = None
            self._status = VPNClientStatus.DISCONNECTED

    @staticmethod
    def _validate_inputs(
        transport: UDPTransport,
        tun: MemoryTUN,
        server_address: tuple[str, int],
        client_id: str,
        client_signing_key: Ed25519PrivateKey,
        server_public_key: Ed25519PublicKey,
        poll_interval: float,
        idle_timeout: float | None,
    ) -> None:
        """Reject invalid dependencies and timing options early."""
        if not isinstance(transport, UDPTransport):
            raise VPNClientError("A UDPTransport instance is required.")

        if not isinstance(tun, MemoryTUN):
            raise VPNClientError("A MemoryTUN instance is required.")

        if (
            not isinstance(client_signing_key, Ed25519PrivateKey)
            or not isinstance(server_public_key, Ed25519PublicKey)
        ):
            raise VPNClientError("Valid Ed25519 keys are required.")

        if not isinstance(client_id, str) or not client_id:
            raise VPNClientError("Client ID must be a non-empty string.")

        if (
            not isinstance(server_address, tuple)
            or len(server_address) != 2
            or not isinstance(server_address[0], str)
        ):
            raise VPNClientError(
                "Server address must be an IPv4 loopback address and port."
            )

        try:
            server_ip = ipaddress.ip_address(server_address[0])
        except ValueError as error:
            raise VPNClientError("Server IP address is invalid.") from error

        server_port = server_address[1]
        if (
            server_ip.version != 4
            or not server_ip.is_loopback
            or not isinstance(server_port, int)
            or isinstance(server_port, bool)
            or not 1 <= server_port <= 65535
        ):
            raise VPNClientError(
                "Server address must be an IPv4 loopback address and port."
            )

        if (
            not isinstance(poll_interval, (int, float))
            or isinstance(poll_interval, bool)
            or not math.isfinite(poll_interval)
            or poll_interval <= 0
        ):
            raise VPNClientError("Poll interval must be a positive number.")

        if idle_timeout is not None and (
            not isinstance(idle_timeout, (int, float))
            or isinstance(idle_timeout, bool)
            or not math.isfinite(idle_timeout)
            or idle_timeout <= 0
        ):
            raise VPNClientError(
                "Idle timeout must be a positive number or None."
            )
