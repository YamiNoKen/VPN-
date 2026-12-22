"""Create a Flask dashboard and read-only VPN status API."""

from pathlib import Path

from flask import Flask, jsonify, render_template

from ui.common.status import serialize_endpoint


def create_status_app(endpoint, role: str) -> Flask:
    """Create a themed dashboard for an existing VPN controller."""
    if role not in ("client", "server"):
        raise ValueError("Role must be 'client' or 'server'.")

    for property_name in ("status", "stats", "health", "error"):
        if not hasattr(endpoint, property_name):
            raise TypeError(
                f"Endpoint must provide a {property_name} property."
            )

    ui_directory = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(ui_directory / "templates"),
        static_folder=str(ui_directory / "static"),
    )
    app.config["VPN_ENDPOINT"] = endpoint
    app.config["VPN_ROLE"] = role

    @app.get("/")
    def dashboard():
        """Render the client or server dashboard."""
        return render_template(
            "dashboard.html",
            role=role,
            title="MiniVPN Client" if role == "client" else "MiniVPN Server",
        )

    @app.get("/api/health")
    def health():
        """Return API process health, not tunnel health."""
        return jsonify({"api": "ok", "role": role})

    @app.get("/api/status")
    def status():
        """Return current endpoint status and connection health."""
        return jsonify(
            serialize_endpoint(app.config["VPN_ENDPOINT"], role)
        )

    @app.get("/api/traffic")
    def traffic():
        """Return packet and byte counters."""
        payload = serialize_endpoint(
            app.config["VPN_ENDPOINT"], role
        )
        return jsonify(payload["stats"] or {})

    return app
