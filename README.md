# VPN Security Project

A beginner-friendly Python project for exploring VPN network monitoring and security detection. The project is built incrementally, with each phase kept small, testable, and easy to explain.

## Phase 1 architecture

- **Welcome page:** Streamlit landing page in `client/home.py`
- **Analyst workspace:** Streamlit dashboard in `client/app.py`
- **Backend:** Flask REST API in `server/`
- **Communication:** local HTTP requests with JSON responses
- **Initial dashboard data:** simulated VPN status, traffic statistics, and security alerts

The first phase is a dashboard/API demonstration. Simulated status must not be presented as a real VPN connection, and sample traffic must not be presented as live monitoring.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the data flow, API endpoints, repository responsibilities, and later phases.

## Setup

Use **Python 3.11** to match the project specification. Create and activate a virtual environment, then install the project dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the application

From the repository root, launch the main welcome page:

```bash
streamlit run client/home.py
```

The welcome page provides the entry point for the two project roles. The Analyst console is available from its Analyst card, or can be launched directly:

```bash
streamlit run client/app.py
```

The Analyst dashboard calls the local Flask API at `http://127.0.0.1:5000` by default. You can override this address with the `VPN_API_URL` environment variable.

Windows PowerShell example:

```powershell
$env:VPN_API_URL = "http://127.0.0.1:5000"
streamlit run client/home.py
```

The Flask application files have not yet been added. Until the API is running, the Analyst dashboard displays a clear connection warning rather than inventing live data. The current dashboard only consumes these Phase 1 read endpoints:

- `GET /api/health`
- `GET /api/status`
- `GET /api/traffic`
- `GET /api/alerts`

The User workspace is presented as coming soon; its VPN client workflow has not yet been implemented.

## Development principles

- Keep the code simple, readable, and Python-first.
- Inspect existing files before changing them.
- Add only dependencies needed by the current phase.
- Test each feature before extending it.
- Do not add databases, machine-learning tooling, packet capture, or complex concurrency until there is a demonstrated need.
