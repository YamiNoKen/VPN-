"""Convert VPN controller state into JSON-friendly dashboard data."""

from dataclasses import asdict, is_dataclass
from typing import Any


def _serialize_snapshot(snapshot: Any, name: str) -> dict[str, Any] | None:
    """Convert a dataclass snapshot into a dictionary."""
    if snapshot is None:
        return None

    if not is_dataclass(snapshot) or isinstance(snapshot, type):
        raise TypeError(f"{name} must be a dataclass snapshot or None.")

    return asdict(snapshot)


def serialize_stats(stats: Any) -> dict[str, Any] | None:
    """Serialize packet and byte counters for a dashboard."""
    return _serialize_snapshot(stats, "stats")


def serialize_health(health: Any) -> dict[str, Any] | None:
    """Serialize connection health for a dashboard."""
    return _serialize_snapshot(health, "health")


def serialize_endpoint(endpoint: Any, role: str) -> dict[str, Any]:
    """Build a stable status payload from a VPN client or server.

    The endpoint must expose status, stats, health, and error properties.
    """
    if role not in ("client", "server"):
        raise ValueError("Role must be 'client' or 'server'.")

    for property_name in ("status", "stats", "health", "error"):
        if not hasattr(endpoint, property_name):
            raise TypeError(
                f"Endpoint must provide a {property_name} property."
            )

    error = endpoint.error

    return {
        "role": role,
        "status": endpoint.status,
        "stats": serialize_stats(endpoint.stats),
        "health": serialize_health(endpoint.health),
        "error": (
            {
                "type": type(error).__name__,
                "message": str(error),
            }
            if error is not None
            else None
        ),
    }
