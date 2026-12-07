"""Small HTTP client for the local Flask API.

The Streamlit process calls Flask server-side; browser CORS is not required.
"""
from __future__ import annotations

import os
from typing import Any

import requests

API_BASE_URL = os.getenv("VPN_API_URL", "http://127.0.0.1:5000").rstrip("/")
REQUEST_TIMEOUT_SECONDS = 3


class ApiUnavailableError(RuntimeError):
    """Raised when the local Flask API cannot be reached or returns bad JSON."""


def get_json(endpoint: str) -> dict[str, Any]:
    """Fetch one JSON object from the local API."""
    url = f"{API_BASE_URL}{endpoint}"
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ApiUnavailableError(
            f"Could not retrieve {endpoint} from the Flask API at {API_BASE_URL}."
        ) from exc

    if not isinstance(payload, dict):
        raise ApiUnavailableError(f"The API response for {endpoint} must be a JSON object.")
    return payload


def get_health() -> dict[str, Any]:
    return get_json("/api/health")


def get_status() -> dict[str, Any]:
    return get_json("/api/status")


def get_traffic() -> dict[str, Any]:
    return get_json("/api/traffic")


def get_alerts() -> dict[str, Any]:
    return get_json("/api/alerts")
