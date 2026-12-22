"""Tests for the web dashboard status serializers."""

from dataclasses import dataclass

import pytest

from ui.common.status import (
    serialize_endpoint,
    serialize_health,
    serialize_stats,
)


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
    def __init__(self):
        self.status = "CONNECTED"
        self.stats = FakeStats(2, 3, 100, 150, 0, 4.5, True)
        self.health = FakeHealth("RUNNING", True, 123.0, None)
        self.error = None


def test_serialize_stats_returns_dictionary():
    stats = FakeStats(2, 3, 100, 150, 0, 4.5, True)

    result = serialize_stats(stats)

    assert result["packets_sent"] == 2
    assert result["bytes_received"] == 150
    assert result["is_running"] is True


def test_serialize_health_returns_dictionary():
    health = FakeHealth("RUNNING", True, 123.0, None)

    result = serialize_health(health)

    assert result["status"] == "RUNNING"
    assert result["is_healthy"] is True
    assert result["last_activity"] == 123.0


def test_serializers_accept_missing_snapshots():
    assert serialize_stats(None) is None
    assert serialize_health(None) is None


def test_serialize_endpoint_returns_client_payload():
    result = serialize_endpoint(FakeEndpoint(), "client")

    assert result["role"] == "client"
    assert result["status"] == "CONNECTED"
    assert result["stats"]["packets_sent"] == 2
    assert result["health"]["is_healthy"] is True
    assert result["error"] is None


def test_serialize_endpoint_includes_error_information():
    endpoint = FakeEndpoint()
    endpoint.error = RuntimeError("Connection failed")

    result = serialize_endpoint(endpoint, "server")

    assert result["role"] == "server"
    assert result["error"] == {
        "type": "RuntimeError",
        "message": "Connection failed",
    }


def test_serialize_endpoint_rejects_unknown_role():
    with pytest.raises(ValueError, match="Role"):
        serialize_endpoint(FakeEndpoint(), "gateway")


def test_serialize_endpoint_requires_controller_properties():
    with pytest.raises(TypeError, match="status"):
        serialize_endpoint(object(), "client")


def test_snapshot_serializer_rejects_non_dataclass():
    with pytest.raises(TypeError, match="dataclass"):
        serialize_stats({"packets_sent": 1})
