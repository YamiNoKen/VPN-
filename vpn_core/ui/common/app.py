"""Create read-only Flask APIs for the VPN dashboards."""

from flask import Flask, jsonify

from ui.common.status import serialize_endpoint


def create_status_app(endpoint, role: str) -> Flask:
    """Create a small status API around an existing VPN controller.

    The app exposes read-only local telemetry. Lifecycle controls will be
    added in a later step with explicit local-request protection.
    """
    if role not in ("client", "server"):
        raise ValueError("Role must be 'client' or 'server'.")

    for property_name in ("status", "stats", "health", "error"):
        if not hasattr(endpoint, property_name):
            raise TypeError(
                f"Endpoint must provide a {property_name} property."
            )

    app = Flask(__name__)
    app.config["VPN_ENDPOINT"] = endpoint
    app.config["VPN_ROLE"] = role

    @app.get("/api/health")
    def health():
        """Return API process health, not VPN tunnel health."""
        return jsonify({"api": "ok", "role": role})

    @app.get("/api/status")
    def status():
        """Return the current endpoint status and connection health."""
        return jsonify(
            serialize_endpoint(app.config["VPN_ENDPOINT"], role)
        )

    @app.get("/api/traffic")
    def traffic():
        """Return packet and byte counters, or an empty object."""
        payload = serialize_endpoint(
            app.config["VPN_ENDPOINT"], role
        )
        return jsonify(payload["stats"] or {})

    return app
