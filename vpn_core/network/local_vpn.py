"""Compose the MiniVPN client and server for an isolated local lab."""

import threading

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from network.transport import UDPTransport
from network.tun import MemoryTUN
from network.vpn_client import VPNClient, VPNClientStatus
from network.vpn_server import VPNServer, VPNServerStatus


class LocalVPNError(Exception):
    """Raised when the local VPN integration cannot start or stop."""


class LocalVPN:
    """Run one authenticated client and server using loopback UDP only.

    The class owns the transports and in-memory TUN adapters it creates.
    It is intended for synthetic packets in an isolated educational lab.
    """

    def __init__(
        self,
        client_id: str,
        client_signing_key: Ed25519PrivateKey,
        server_signing_key: Ed25519PrivateKey,
        poll_interval: float = 0.05,
        idle_timeout: float | None = 30.0,
        socket_timeout: float = 0.1,
    ) -> None:
        """Create both endpoints and connect them through loopback sockets."""
        if (
            not isinstance(client_signing_key, Ed25519PrivateKey)
            or not isinstance(server_signing_key, Ed25519PrivateKey)
        ):
            raise LocalVPNError("Valid Ed25519 private keys are required.")

        if not isinstance(client_id, str) or not client_id:
            raise LocalVPNError("Client ID must be a non-empty string.")

        self._lock = threading.Lock()
        self._started = False
        self._closed = False

        self.client_transport = UDPTransport(timeout=socket_timeout)
        self.server_transport = UDPTransport(timeout=socket_timeout)
        self.client_tun = MemoryTUN()
        self.server_tun = MemoryTUN()

        try:
            self.server = VPNServer(
                self.server_transport,
                self.server_tun,
                {client_id: client_signing_key.public_key()},
                server_signing_key,
                poll_interval=poll_interval,
                idle_timeout=idle_timeout,
            )
            self.client = VPNClient(
                self.client_transport,
                self.client_tun,
                self.server_transport.local_address,
                client_id,
                client_signing_key,
                server_signing_key.public_key(),
                poll_interval=poll_interval,
                idle_timeout=idle_timeout,
            )
        except Exception:
            self._close_resources()
            raise

    @property
    def is_running(self) -> bool:
        """Return True when both endpoints report an active connection."""
        return (
            self.client.status == VPNClientStatus.CONNECTED
            and self.server.status == VPNServerStatus.CONNECTED
        )

    def start(self) -> None:
        """Start the server and establish the authenticated client session."""
        with self._lock:
            if self._closed:
                raise LocalVPNError("Local VPN has already been closed.")
            if self._started:
                raise LocalVPNError("Local VPN is already started.")

            try:
                self.server.start()
                self.client.connect()
                self._started = True
            except Exception as error:
                try:
                    self.client.disconnect()
                finally:
                    self.server.stop()
                raise LocalVPNError(
                    "Could not start the local VPN integration."
                ) from error

    def stop(self) -> None:
        """Stop both endpoints and close all owned local resources."""
        with self._lock:
            if self._closed:
                return

            errors = []
            try:
                self.client.disconnect()
            except Exception as error:
                errors.append(error)

            try:
                self.server.stop()
            except Exception as error:
                errors.append(error)

            self._close_resources()
            self._started = False
            self._closed = True

            if errors:
                raise LocalVPNError(
                    "One or more local VPN components did not stop cleanly."
                ) from errors[0]

    def _close_resources(self) -> None:
        """Close every resource created by this integration."""
        for resource in (
            self.client_transport,
            self.server_transport,
            self.client_tun,
            self.server_tun,
        ):
            resource.close()

    def __enter__(self) -> "LocalVPN":
        """Start the local VPN when entering a with block."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Stop the local VPN when leaving a with block."""
        self.stop()
