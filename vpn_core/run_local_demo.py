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
TRAFFIC_INTERVAL = 0.2
SYNTHETIC_PACKET_SIZE = 256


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


def generate_continuous_traffic(
    vpn: LocalVPN,
    stop_event: threading.Event,
) -> None:
    """Inject low-rate synthetic packets in both directions."""
    sequence = 0
    packet_body = b"X" * SYNTHETIC_PACKET_SIZE

    while not stop_event.is_set():
        sequence += 1
        header = f"demo-packet-{sequence:08d}|".encode("ascii")
        packet = (header + packet_body)[:SYNTHETIC_PACKET_SIZE]

        try:
            vpn.client_tun.inject_packet(packet)
            vpn.server_tun.inject_packet(packet)
        except Exception as error:
            print(f"Synthetic traffic generator stopped: {error}")
            return

        stop_event.wait(TRAFFIC_INTERVAL)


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
    traffic_stop = threading.Event()
    traffic_thread = None

    try:
        print("Starting isolated local VPN...")
        vpn.start()
        wait_for_connection(vpn)

        exchange_synthetic_packets(vpn)

        def disconnect_local_client() -> None:
            """Disconnect the client and reopen the server listener."""
            vpn.client.disconnect()
            vpn.server.stop()
            vpn.server.start()

        def stop_local_server() -> None:
            """Disconnect the demo client before stopping its server."""
            vpn.client.disconnect()
            vpn.server.stop()

        client_http, _ = start_dashboard(
            create_client_app(
                vpn.client,
                actions={
                    "connect": vpn.client.connect,
                    "disconnect": disconnect_local_client,
                },
            ),
            CLIENT_HOST,
            CLIENT_PORT,
            "minivpn-client-dashboard",
        )
        server_http, _ = start_dashboard(
            create_server_app(
                vpn.server,
                actions={
                    "start": vpn.server.start,
                    "stop": stop_local_server,
                },
            ),
            SERVER_HOST,
            SERVER_PORT,
            "minivpn-server-dashboard",
        )

        print()
        print("Both dashboards are running:")
        print(f"Client: http://{CLIENT_HOST}:{CLIENT_PORT}")
        print(f"Server: http://{SERVER_HOST}:{SERVER_PORT}")
        traffic_thread = threading.Thread(
            target=generate_continuous_traffic,
            args=(vpn, traffic_stop),
            name="minivpn-synthetic-traffic",
            daemon=True,
        )
        traffic_thread.start()

        print(
            "Continuous synthetic traffic is running "
            "(5 packets/second/direction)."
        )
        print("Refresh rates update automatically every 3 seconds.")
        print("Press Ctrl+C to stop the demo.")

        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nStopping local demo...")
    finally:
        traffic_stop.set()
        if traffic_thread is not None:
            traffic_thread.join(timeout=1.0)
        if client_http is not None:
            client_http.shutdown()
        if server_http is not None:
            server_http.shutdown()
        vpn.stop()
        print("Local demo stopped.")


if __name__ == "__main__":
    main()
