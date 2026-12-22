"""Run the MiniVPN server dashboard in the isolated local lab."""

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.transport import UDPTransport
from network.tun import MemoryTUN
from network.vpn_server import VPNServer
from ui.server_app.app import create_app


def main() -> None:
    """Start a local server dashboard with a temporary test identity."""
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()

    transport = UDPTransport()
    tun = MemoryTUN()

    server = VPNServer(
        transport=transport,
        tun=tun,
        authorized_clients={
            "test-client": client_key.public_key(),
        },
        server_signing_key=server_key,
        idle_timeout=None,
    )

    try:
        server.start()
        app = create_app(server)
        print("Server dashboard: http://127.0.0.1:5001")
        app.run(
            host="127.0.0.1",
            port=5001,
            debug=False,
        )
    finally:
        server.stop()
        transport.close()
        tun.close()


if __name__ == "__main__":
    main()
