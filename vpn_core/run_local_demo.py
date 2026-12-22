"""Run both MiniVPN dashboards and exchange synthetic local packets."""

import threading
import time
from werkzeug.serving import make_server

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.local_vpn import LocalVPN
from ui.client_app.app import create_app as create_client_app
from ui.server_app.app import create_app as create_server_app


CLIENT_HOST = "127.0.0.1"
CLIENT_PORT = 5000
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5001
PACKET_TIMEOUT = 5.0


def wait_for_connection(vpn: LocalVPN, timeout: float = 5.0) -> None:
    """Wait until both local endpoints report a connected state."""
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        if vpn.is_running:
            return
        time.sleep(0.05)

    raise RuntimeError("The local VPN endpoints did not become connected.")


def exchange_synthetic_packets(vpn: LocalVPN) -> None:
    """Send sample byte messages in both directions through the tunnel."""
    client_packet = b"MiniVPN synthetic packet: client to server"
    server_packet = b"MiniVPN synthetic packet: server to client"

    vpn.client_tun.inject_packet(client_packet)
    received_by_server = vpn.server_tun.read_written_packet(
        timeout=PACKET_TIMEOUT
    )

    if received_by_server != client_packet:
        raise RuntimeError("Client-to-server packet did not match.")

    vpn.server_tun.inject_packet(server_packet)
    received_by_client = vpn.client_tun.read_written_packet(
        timeout=PACKET_TIMEOUT
    )

    if received_by_client != server_packet:
        raise RuntimeError("Server-to-client packet did not match.")

    print("Synthetic traffic test: PASSED")
    print(f"Client -> Server: {len(client_packet)} bytes")
    print(f"Server -> Client: {len(server_packet)} bytes")


def start_dashboard(app, host: str, port: int, name: str):
    """Start one Flask dashboard in a background server thread."""
    http_server = make_server(host, port, app, threaded=True)
    thread = threading.Thread(
        target=http_server.serve_forever,
        name=name,
        daemon=True,
    )
    thread.start()
    return http_server, thread


def main() -> None:
    """Start the local VPN, test traffic, and serve both dashboards."""
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()

    vpn = LocalVPN(
        client_id="local-demo-client",
        client_signing_key=client_key,
        server_signing_key=server_key,
        idle_timeout=None,
    )

    client_http = None
    server_http = None

    try:
        print("Starting isolated local VPN...")
        vpn.start()
        wait_for_connection(vpn)

        exchange_synthetic_packets(vpn)

        client_http, _ = start_dashboard(
            create_client_app(vpn.client),
            CLIENT_HOST,
            CLIENT_PORT,
            "minivpn-client-dashboard",
        )
        server_http, _ = start_dashboard(
            create_server_app(vpn.server),
            SERVER_HOST,
            SERVER_PORT,
            "minivpn-server-dashboard",
        )

        print()
        print("Both dashboards are running:")
        print(f"Client: http://{CLIENT_HOST}:{CLIENT_PORT}")
        print(f"Server: http://{SERVER_HOST}:{SERVER_PORT}")
        print("Refresh the dashboards to view the traffic counters.")
        print("Press Ctrl+C to stop the demo.")

        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nStopping local demo...")
    finally:
        if client_http is not None:
            client_http.shutdown()
        if server_http is not None:
            server_http.shutdown()
        vpn.stop()
        print("Local demo stopped.")


if __name__ == "__main__":
    main()
