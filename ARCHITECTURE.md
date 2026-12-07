# Project Architecture

## Goal

Build a small, understandable Python VPN security prototype. Develop it in phases so each part can be run, tested, and explained before adding the next one.

## Phase 1: dashboard and API skeleton

- **Frontend — Streamlit:** lives in `client/`. It displays the dashboard and calls the backend.
- **Backend — Flask:** lives in `server/`. It exposes a small REST API and returns JSON.
- **Communication:** the Streamlit Python process calls the Flask API over local HTTP using `requests`.
- **Initial data:** simulated values only. The first dashboard must not claim that a real VPN tunnel is connected or that real traffic is being monitored.

The initial data shown by the dashboard will include:
- VPN status (clearly labelled as simulated)
- Sample traffic statistics
- Sample security alerts

### Phase 1 data flow

```text
User opens Streamlit dashboard
          |
          v
client/app.py -- HTTP request (requests) --> server/app.py
          |                                      |
          |<---------- JSON response ------------|
          v
Dashboard displays the returned sample data
```

### Initial API contract

The Flask API will expose simple read-only endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /api/status` | Return the simulated VPN status |
| `GET /api/traffic` | Return sample traffic statistics |
| `GET /api/alerts` | Return sample security alerts |
| `GET /api/health` | Confirm that the API is running |

Keep response fields consistent and easy to understand. Return JSON and appropriate HTTP status codes.

### Local development

Run Flask and Streamlit as two separate local processes:
- Flask listens on `127.0.0.1:5000`.
- Streamlit runs on its normal local development port and calls the Flask URL.

The API is local-only during this phase. Do not expose it to the public internet. Flask debug mode is for local development only.

CORS is not needed for this setup: Streamlit makes the HTTP request from its Python server process using `requests`, rather than making a browser-side JavaScript request.

## Later phases

1. **Network monitoring:** replace sample traffic with measured network information.
2. **Security detection:** add understandable rule-based checks and real alert data.
3. **AI analysis:** add anomaly analysis only when the data and requirements are ready.
4. **Countermeasures:** add carefully controlled responses after detection is reliable.
5. **Integration and testing:** connect the modules and test the complete workflow.

Each phase should add only the dependencies it actually needs. Do not build future modules into Phase 1.

## Repository layout

Keep the existing scaffold; do not create duplicate `frontend/` or `backend/` trees.

```text
client/       Streamlit interface
server/       Flask API
network/      Later network-monitoring logic
traffic/      Later traffic representation and processing
security/     Later detection rules
ai/           Later AI analysis
countermeasures/ Later response actions
monitoring/   Later monitoring support
tests/        Automated tests
```

## Phase 1 principles

- Prefer small, readable Python files and straightforward functions.
- Keep the interface separate from application logic.
- Use simulated data until real data sources are implemented.
- Test API responses and frontend/backend communication.
- Do not add a database, ML framework, packet-capture tooling, complex async code, or a real VPN tunnel manager unless a later requirement justifies it.
