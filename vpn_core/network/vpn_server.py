"""Provide a simple server interface for the isolated MiniVPN core."""

import math
import threading

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from crypto.session import Session
from network.connection import (
    NetworkConnectionError,
    accept_client,
)
from network.connection_manager import ConnectionHealth, ConnectionManager
from network.packet_loop import (
    PacketLoop,
    PacketLoopStats,
    PacketLoopStatus,
)
from network.transport import TransportTimeout, UDPTransport
from network.tun import MemoryTUN


class VPNServerError(Exception):
    """Raised when the VPN server cannot complete an operation."""


class VPNServerStatus:
    """Available server lifecycle states."""

    STOPPED = "STOPPED"
    LISTENING = "LISTENING"
    CONNECTED = "CONNECTED"
    INACTIVE = "INACTIVE"
    ERROR = "ERROR"


class VPNServer:
    """Accept one authenticated local client and forward synthetic packets."""

    def __init__(
        self,
        transport: UDPTransport,
        tun: MemoryTUN,
        authorized_clients: dict[str, Ed25519PublicKey],
        server_signing_key: Ed25519PrivateKey,
        poll_interval: float = 0.05,
        idle_timeout: float | None = 30.0,
    ) -> None:
        """Store the server identity and isolated network components."""
        self._validate_inputs(
            transport,
            tun,
            authorized_clients,
            server_signing_key,
            poll_interval,
            idle_timeout,
        )
        self._transport = transport
        self._tun = tun
        self._authorized_clients = dict(authorized_clients)
        self._server_signing_key = server_signing_key
        self._poll_interval = poll_interval
        self._idle_timeout = idle_timeout
        self._manager: ConnectionManager | None = None
        self._session: Session | None = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._status = VPNServerStatus.STOPPED
        self._error: Exception | None = None
        self._lock = threading.Lock()

    @property
    def status(self) -> str:
        """Return the current server lifecycle state."""
        with self._lock:
            if self._manager is not None:
                loop_status = self._manager.status
                if loop_status == PacketLoopStatus.RUNNING:
                    return VPNServerStatus.CONNECTED
                if loop_status == PacketLoopStatus.INACTIVE:
                    return VPNServerStatus.INACTIVE
                if loop_status == PacketLoopStatus.ERROR:
                    return VPNServerStatus.ERROR
            return self._status

    @property
    def stats(self) -> PacketLoopStats | None:
        """Return packet statistics after a client has connected."""
        with self._lock:
            return self._manager.stats if self._manager is not None else None

    @property
    def health(self) -> ConnectionHealth | None:
        """Return connection health after a client has connected."""
        with self._lock:
            return (
                self._manager.health if self._manager is not None else None
            )

    @property
    def error(self) -> Exception | None:
        """Return the server or packet-loop error, if one occurred."""
        with self._lock:
            if self._manager is not None and self._manager.error is not None:
                return self._manager.error
            return self._error

    def start(self) -> None:
        """Start waiting for one authorized client in a background thread."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise VPNServerError("VPN server is already running.")

            if self._manager is not None:
                self._manager.stop()
            if self._session is not None:
                self._session.close()

            self._manager = None
            self._session = None
            self._error = None
            self._transport.discard_pending()
            self._stop_event.clear()
            self._status = VPNServerStatus.LISTENING
            self._thread = threading.Thread(
                target=self._accept_and_forward,
                name="minivpn-server",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        """Stop accepting clients, stop forwarding, and close the session."""
        with self._lock:
            self._stop_event.set()
            manager = self._manager
            thread = self._thread

        if manager is not None:
            try:
                manager.stop()
            except Exception as error:
                with self._lock:
                    self._error = error
                    self._status = VPNServerStatus.ERROR
                raise VPNServerError(
                    "Could not stop the VPN server cleanly."
                ) from error

        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
            if thread.is_alive():
                raise VPNServerError(
                    "Server worker did not stop in time."
                )

        with self._lock:
            if self._session is not None:
                self._session.close()
            self._session = None
            self._manager = None
            self._thread = None
            if self._status != VPNServerStatus.ERROR:
                self._status = VPNServerStatus.STOPPED

    def _accept_and_forward(self) -> None:
        """Accept an authorized client, then run its packet loop."""
        try:
            while not self._stop_event.is_set():
                try:
                    peer_address, session = accept_client(
                        self._transport,
                        self._authorized_clients,
                        self._server_signing_key,
                    )
                    break
                except NetworkConnectionError as error:
                    if (
                        self._stop_event.is_set()
                        and isinstance(error.__cause__, TransportTimeout)
                    ):
                        return
                    if isinstance(error.__cause__, TransportTimeout):
                        continue
                    raise
            else:
                return

            packet_loop = PacketLoop(
                self._transport,
                self._tun,
                session,
                peer_address,
                poll_interval=self._poll_interval,
                idle_timeout=self._idle_timeout,
            )
            manager = ConnectionManager(packet_loop)

            with self._lock:
                if self._stop_event.is_set():
                    session.close()
                    return
                self._session = session
                self._manager = manager

            manager.start()
        except Exception as error:
            with self._lock:
                if not self._stop_event.is_set():
                    self._error = error
                    self._status = VPNServerStatus.ERROR

    @staticmethod
    def _validate_inputs(
        transport: UDPTransport,
        tun: MemoryTUN,
        authorized_clients: dict[str, Ed25519PublicKey],
        server_signing_key: Ed25519PrivateKey,
        poll_interval: float,
        idle_timeout: float | None,
    ) -> None:
        """Reject invalid dependencies, identities, and timing options."""
        if not isinstance(transport, UDPTransport):
            raise VPNServerError("A UDPTransport instance is required.")
        if not isinstance(tun, MemoryTUN):
            raise VPNServerError("A MemoryTUN instance is required.")
        if not isinstance(server_signing_key, Ed25519PrivateKey):
            raise VPNServerError("A valid Ed25519 private key is required.")
        if not isinstance(authorized_clients, dict) or not authorized_clients:
            raise VPNServerError("At least one authorized client is required.")

        for client_id, public_key in authorized_clients.items():
            if not isinstance(client_id, str) or not client_id:
                raise VPNServerError("Client IDs must be non-empty strings.")
            if not isinstance(public_key, Ed25519PublicKey):
                raise VPNServerError(
                    "Authorized clients must have Ed25519 public keys."
                )

        if (
            not isinstance(poll_interval, (int, float))
            or isinstance(poll_interval, bool)
            or not math.isfinite(poll_interval)
            or poll_interval <= 0
        ):
            raise VPNServerError("Poll interval must be a positive number.")

        if idle_timeout is not None and (
            not isinstance(idle_timeout, (int, float))
            or isinstance(idle_timeout, bool)
            or not math.isfinite(idle_timeout)
            or idle_timeout <= 0
        ):
            raise VPNServerError(
                "Idle timeout must be a positive number or None."
            )
