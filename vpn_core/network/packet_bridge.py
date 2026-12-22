"""Move synthetic TUN packets through the encrypted loopback connection."""

from crypto.session import Session\nfrom network.connection import (
    NetworkConnectionError,
    receive_decrypted,
    send_encrypted,
)
from network.transport import UDPTransport
from network.tun import MemoryTUN, TunError


class PacketBridgeError(Exception):
    """Raised when a packet cannot pass through the local bridge."""


def send_packet_from_tun(
    transport: UDPTransport,
    tun: MemoryTUN,
    session: Session,
    peer_address: tuple[str, int],
    timeout: float | None = None,
) -> None:
    """Read one synthetic packet and send it as an encrypted UDP record."""
    try:
        _validate_tun(tun)
        packet = tun.read_packet(timeout=timeout)
        send_encrypted(transport, session, peer_address, packet)
    except (TunError, NetworkConnectionError) as error:
        raise PacketBridgeError(
            "Could not send the TUN packet through the encrypted connection."
        ) from error


def receive_packet_to_tun(
    transport: UDPTransport,
    tun: MemoryTUN,
    session: Session,
    expected_peer: tuple[str, int],
) -> bytes:
    """Receive one encrypted record and write its packet to the TUN adapter."""
    try:
        _validate_tun(tun)
        packet = receive_decrypted(transport, session, expected_peer)
        tun.write_packet(packet)
        return packet
    except (TunError, NetworkConnectionError) as error:
        raise PacketBridgeError(
            "Could not deliver the received packet to the TUN adapter."
        ) from error


def _validate_tun(tun: MemoryTUN) -> MemoryTUN:
    """Require the isolated in-memory adapter used by this bridge."""
    if not isinstance(tun, MemoryTUN):
        raise PacketBridgeError("A MemoryTUN instance is required.")

    return tun
