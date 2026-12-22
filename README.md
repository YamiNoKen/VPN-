# MiniVPN — Python Security Project

A small educational VPN prototype built with readable Python modules and a modern Flask web interface.

## Current architecture

- **VPN core:** authentication, key exchange, authenticated encryption, replay protection, loopback UDP transport and synthetic packet forwarding.
- **Client UI:** Flask dashboard for the VPN client controller.
- **Server UI:** Flask dashboard for the VPN server controller.
- **Shared interface:** responsive dashboard with persistent light/dark mode, subtle animations and live status polling.

The dashboards read status and statistics from injected Python controllers. They do not invent traffic measurements. The current VPN transport remains restricted to IPv4 loopback and in-memory synthetic packet adapters; this is an educational lab, not a production VPN.

## Install

Use Python 3.11 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

## Flask UI applications

The UI packages expose application factories:

- `ui.client_app.app.create_app(client_controller)`
- `ui.server_app.app.create_app(server_controller)`

Run each factory from the `vpn_core` directory after configuring the relevant controller and identity keys. Bind Flask to `127.0.0.1` for this local educational setup.

Dashboard routes:

| Route | Purpose |
| --- | --- |
| `/` | Responsive dashboard |
| `/api/health` | Flask process health |
| `/api/status` | Controller status and health |
| `/api/traffic` | Packet and byte counters |

The dashboard refreshes telemetry every three seconds. The theme switch remembers the selected mode in the browser and follows the operating-system preference on first visit.

## Tests

From `vpn_core/`:

```bash
python -m pytest tests/ -v
python -m flake8 ui/ tests/
```

## Development principles

- Keep functions small and readable.
- Keep UI code separate from VPN core logic.
- Do not present synthetic packets as real internet traffic.
- Keep the local laboratory isolated.
