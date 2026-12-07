# VPN Security Project

A beginner-friendly Python project for exploring VPN network monitoring and security detection. The project will be built incrementally, with each phase kept small, testable, and easy to explain.

## Phase 1 architecture

- **Frontend:** Streamlit dashboard in `client/`
- **Backend:** Flask REST API in `server/`
- **Communication:** local HTTP requests with JSON responses
- **Initial dashboard data:** simulated VPN status, traffic statistics, and security alerts

The first phase is only a dashboard/API demonstration. Simulated status must not be presented as a real VPN connection, and sample traffic must not be presented as live monitoring.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the data flow, API endpoints, repository responsibilities, and later phases.

## Setup

Use **Python 3.11** to match the project specification. Create and activate a virtual environment, then install the project dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\\Scripts\\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

The Flask API and Streamlit dashboard will be run as separate local processes once the Phase 1 application files are added. Follow the run instructions in this README when that implementation is committed.

## Development principles

- Keep the code simple, readable, and Python-first.
- Inspect existing files before changing them.
- Add only dependencies needed by the current phase.
- Test each feature before extending it.
- Do not add databases, machine-learning tooling, packet capture, or complex concurrency until there is a demonstrated need.
