"""Connect the MiniVPN handshake, sessions, and loopback UDP transport."""

import ipaddress

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from crypto.connection import (
    ConnectionError as HandshakeError,
    accept_client_handshake,
    finish_client_handshake,
    start_client_handshake,
)
from crypto.session import Session, SessionError
from network.transport import (
    MAX_DATAGRAM_SIZE,
    TransportError,
    UDPTransport,
)


class NetworkConnectionError(Exception):
    """Raised when a local VPN connection cannot be established."""


def connect_client(
    transport: UDPTransport,
    server_address: tuple[str, int],
    client_id: str,
    client_signing_key: Ed25519PrivateKey,
    server_public_key: Ed25519PublicKey,
) -> Session:
    """Perform the client side of the handshake over loopback UDP."""
    _validate_transport(transport)
    _validate_peer_address(server_address)

    try:
        state = start_client_handshake(client_id, client_signing_key)
        transport.send(state.client_hello, server_address)
        server_hello, sender = transport.receive(MAX_DATAGRAM_SIZE)

        if sender != server_address:
            raise NetworkConnectionError(
                "Handshake response came from an unexpected peer."
            )

        return finish_client_handshake(
            state,
            server_hello,
            server_public_key,
        )
    except (HandshakeError, TransportError) as error:
        raise NetworkConnectionError(
            "Client handshake over UDP failed."
        ) from error


def accept_client(
    transport: UDPTransport,
    authorized_clients: dict[str, Ed25519PublicKey],
    server_signing_key: Ed25519PrivateKey,
) -> tuple[tuple[str, int], Session]:
    """Perform the server side of the handshake over loopback UDP."""
    _validate_transport(transport)

    try:
        client_hello, peer_address = transport.receive(MAX_DATAGRAM_SIZE)
        _validate_peer_address(peer_address)

        server_hello, session = accept_client_handshake(
            client_hello,
            authorized_clients,
            server_signing_key,
        )
        transport.send(server_hello, peer_address)
        return peer_address, session
    except (HandshakeError, TransportError) as error:
        raise NetworkConnectionError(
            "Server handshake over UDP failed."
        ) from error


def send_encrypted(
    transport: UDPTransport,
    session: Session,
    peer_address: tuple[str, int],
    plaintext: bytes,
) -> None:
    """Encrypt application data and send one UDP record to the peer."""
    _validate_transport(transport)
    _validate_peer_address(peer_address)

    try:
        record = session.encrypt(plaintext)
        transport.send(record, peer_address)
    except (SessionError, TransportError) as error:
        raise NetworkConnectionError(
            "Could not send the encrypted record."
        ) from error


def receive_decrypted(
    transport: UDPTransport,
    session: Session,
    expected_peer: tuple[str, int],
) -> bytes:
    """Receive one record from the expected peer and decrypt it."""
    _validate_transport(transport)
    _validate_peer_address(expected_peer)

    try:
        record, sender = transport.receive(MAX_DATAGRAM_SIZE)
        if sender != expected_peer:
            raise NetworkConnectionError(
                "Encrypted record came from an unexpected peer."
            )
        return session.decrypt(record)
    except (SessionError, TransportError) as error:
        raise NetworkConnectionError(
            "Could not receive the encrypted record."
        ) from error


def _validate_transport(transport: UDPTransport) -> None:
    """Require the existing loopback UDP transport implementation."""
    if not isinstance(transport, UDPTransport):
        raise NetworkConnectionError("A UDPTransport instance is required.")


def _validate_peer_address(address: tuple[str, int]) -> None:
    """Accept only IPv4 loopback peers with a valid UDP port."""
    if not isinstance(address, tuple) or len(address) != 2:
        raise NetworkConnectionError("Peer must be an (IP, port) tuple.")

    host, port = address
    if not isinstance(host, str):
        raise NetworkConnectionError("Peer IP address must be a string.")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError as error:
        raise NetworkConnectionError("Peer IP address is invalid.") from error

    if ip.version != 4 or not ip.is_loopback:
        raise NetworkConnectionError("Only loopback peers are allowed.")

    if (
        not isinstance(port, int)
        or isinstance(port, bool)
        or not 1 <= port <= 65535
    ):
        raise NetworkConnectionError("Peer port is invalid.")
