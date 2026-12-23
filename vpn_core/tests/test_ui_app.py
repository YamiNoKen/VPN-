"""Tests for the Flask dashboard status API."""

from dataclasses import dataclass

import pytest

from ui.common.app import create_status_app


@dataclass(frozen=True)
class FakeStats:
    packets_sent: int
    packets_received: int
    bytes_sent: int
    bytes_received: int
    packets_rejected: int
    uptime_seconds: float
    is_running: bool


@dataclass(frozen=True)
class FakeHealth:
    status: str
    is_healthy: bool
    last_activity: float | None
    error_message: str | None


class FakeEndpoint:
    status = "CONNECTED"
    stats = FakeStats(4, 3, 240, 180, 0, 8.0, True)
    health = FakeHealth("RUNNING", True, 123.0, None)
    error = None


def test_client_status_api_returns_endpoint_data():
    app = create_status_app(FakeEndpoint(), "client")
    client = app.test_client()

    response = client.get("/api/status")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["role"] == "client"
    assert payload["status"] == "CONNECTED"
    assert payload["stats"]["packets_sent"] == 4
    assert payload["health"]["is_healthy"] is True


def test_server_health_api_returns_api_health():
    app = create_status_app(FakeEndpoint(), "server")
    response = app.test_client().get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"api": "ok", "role": "server"}


def test_traffic_api_returns_packet_counters():
    app = create_status_app(FakeEndpoint(), "client")
    response = app.test_client().get("/api/traffic")

    assert response.status_code == 200
    assert response.get_json()["bytes_received"] == 180


def test_status_api_reports_missing_stats():
    endpoint = FakeEndpoint()
    endpoint.stats = None
    app = create_status_app(endpoint, "server")

    response = app.test_client().get("/api/traffic")

    assert response.status_code == 200
    assert response.get_json() == {}


def test_status_app_rejects_invalid_role():
    with pytest.raises(ValueError, match="Role"):
        create_status_app(FakeEndpoint(), "gateway")


def test_status_app_requires_controller_interface():
    with pytest.raises(TypeError, match="status"):
        create_status_app(object(), "client")


def test_client_control_endpoint_runs_allowed_action():
    calls = []
    app = create_status_app(
        FakeEndpoint(),
        "client",
        actions={"connect": lambda: calls.append("connect")},
    )

    response = app.test_client().post("/api/control/connect")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Connect action completed."
    assert calls == ["connect"]


def test_server_control_endpoint_rejects_client_action():
    app = create_status_app(FakeEndpoint(), "server")

    response = app.test_client().post("/api/control/connect")

    assert response.status_code == 404


def test_control_endpoint_reports_action_failure():
    def fail_to_connect():
        raise RuntimeError("Handshake failed")

    app = create_status_app(
        FakeEndpoint(),
        "client",
        actions={"connect": fail_to_connect},
    )

    response = app.test_client().post("/api/control/connect")

    assert response.status_code == 409
    assert response.get_json()["error"] == "Handshake failed"
    assert response.get_json()["status"]["status"] == "CONNECTED"


def test_control_endpoint_reports_missing_action():
    app = create_status_app(FakeEndpoint(), "client")

    response = app.test_client().post("/api/control/connect")

    assert response.status_code == 501


def test_server_control_endpoint_runs_start_action():
    calls = []
    app = create_status_app(
        FakeEndpoint(),
        "server",
        actions={"start": lambda: calls.append("start")},
    )

    response = app.test_client().post("/api/control/start")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Start action completed."
    assert calls == ["start"]


def test_dashboard_renders_connection_indicator_and_timestamp():
    app = create_status_app(FakeEndpoint(), "client")

    response = app.test_client().get("/")

    assert response.status_code == 200
    assert b'id="vpn-status"' in response.data
    assert b'aria-live="polite"' in response.data
    assert b'id="state-observed"' in response.data


def test_event_api_records_initial_dashboard_event():
    app = create_status_app(FakeEndpoint(), "client")

    response = app.test_client().get("/api/events")

    assert response.status_code == 200
    events = response.get_json()["events"]
    assert events[0]["message"] == "Client dashboard initialized"
    assert events[0]["level"] == "INFO"
    assert events[0]["timestamp"]


def test_event_api_records_connection_state_changes_once():
    endpoint = FakeEndpoint()
    app = create_status_app(endpoint, "client")
    client = app.test_client()

    client.get("/api/status")
    client.get("/api/status")
    endpoint.status = "INACTIVE"
    client.get("/api/status")

    events = client.get("/api/events").get_json()["events"]
    messages = [event["message"] for event in events]
    assert messages.count("VPN connection established") == 1
    assert messages.count("VPN connection became inactive") == 1
    assert events[0]["level"] == "WARNING"


def test_event_api_records_successful_control_action():
    app = create_status_app(
        FakeEndpoint(),
        "client",
        actions={"connect": lambda: None},
    )
    client = app.test_client()

    response = client.post("/api/control/connect")

    assert response.status_code == 200
    events = client.get("/api/events").get_json()["events"]
    assert events[0]["message"] == "Connect action completed"


def test_event_api_records_control_errors():
    def fail_to_connect():
        raise RuntimeError("Handshake failed")

    app = create_status_app(
        FakeEndpoint(),
        "client",
        actions={"connect": fail_to_connect},
    )
    client = app.test_client()

    client.post("/api/control/connect")

    events = client.get("/api/events").get_json()["events"]
    assert events[0]["level"] == "ERROR"
    assert events[0]["message"] == "Connect failed: Handshake failed"


def test_event_api_clear_keeps_a_confirmation_event():
    client = create_status_app(
        FakeEndpoint(), "server"
    ).test_client()

    response = client.post("/api/events/clear")

    assert response.status_code == 200
    events = client.get("/api/events").get_json()["events"]
    assert len(events) == 1
    assert events[0]["message"] == "Event history cleared"


def test_dashboard_renders_event_history_section():
    app = create_status_app(FakeEndpoint(), "server")

    response = app.test_client().get("/")

    assert response.status_code == 200
    assert b'id="events"' in response.data
    assert b'id="event-list"' in response.data
    assert b'id="clear-events"' in response.data
