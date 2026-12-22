# Project Architecture

## Goal

Build a small, understandable Python VPN security prototype. Keep the VPN core, web interfaces and traffic-analysis work separate so each part can be developed and tested independently.

## Current architecture

- **VPN core:** authentication, key exchange, encryption, replay protection and loopback packet forwarding in `vpn_core/crypto/` and `vpn_core/network/`.
- **Client web UI:** Flask application factory in `vpn_core/ui/client_app/`.
- **Server web UI:** Flask application factory in `vpn_core/ui/server_app/`.
- **Shared dashboard:** HTML templates, CSS, JavaScript, theme switch and status API in `vpn_core/ui/common/`.
- **Analysis work:** the top-level `ai/`, `traffic/`, `dataset/`, `models/`, `countermeasures/`, `monitoring/` and `reports/` directories are reserved for the separate traffic-analysis workstream.

## Dashboard data flow

```text
Browser
  |
  | HTML / CSS / JavaScript
  v
Flask client dashboard       Flask server dashboard
  |                                  |
  v                                  v
VPNClient controller             VPNServer controller
  |                                  |
  +----------- VPN core -------------+
              |
       Loopback UDP + MemoryTUN
```

## Flask dashboard routes

| Route | Purpose |
| --- | --- |
| `GET /` | Render the responsive dashboard |
| `GET /api/health` | Report Flask process health |
| `GET /api/status` | Return controller status, health and error |
| `GET /api/traffic` | Return packet and byte counters |

The browser refreshes telemetry every three seconds. The theme toggle supports light and dark modes, remembers the selection in browser storage and follows the system preference on first visit. Animations respect reduced-motion preferences.

## Isolation and accuracy

- The current transport accepts IPv4 loopback addresses only.
- Packet forwarding uses `MemoryTUN`, not a system TUN device.
- The dashboard displays controller data; it must not fabricate traffic measurements.
- Bind Flask to localhost during this educational phase.
- Do not expose the dashboard to an untrusted network.

## Repository layout

```text
vpn_core/
  crypto/       Authentication, key exchange and encryption
  network/      Loopback transport, sessions and packet forwarding
  ui/
    client_app/  Flask client dashboard
    server_app/  Flask server dashboard
    common/      Shared Flask API, templates, CSS and JavaScript
  tests/         Automated tests

ai/               AI analysis workstream
traffic/          Traffic features and processing
dataset/          Dataset generation and storage
models/            Model artifacts
countermeasures/   Traffic-protection experiments
monitoring/        Monitoring support
reports/           Evaluation reports
```

## Development principles

- Prefer small, readable Python functions.
- Keep presentation separate from VPN networking logic.
- Keep client and server dashboard code separate from the shared design.
- Keep the laboratory isolated and use synthetic packet data for tests.
