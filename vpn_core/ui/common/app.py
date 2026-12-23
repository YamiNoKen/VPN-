"""Create a Flask dashboard and lifecycle-control API."""

from pathlib import Path
from typing import Callable

from flask import Flask, jsonify, render_template

from ui.common.status import serialize_endpoint


def create_status_app(
    endpoint,
    role: str,
    actions: dict[str, Callable[[], None]] | None = None,
) -> Flask:
    """Create a dashboard with role-specific VPN lifecycle controls."""
    if role not in ("client", "server"):
        raise ValueError("Role must be 'client' or 'server'.")

    for property_name in ("status", "stats", "health", "error"):
        if not hasattr(endpoint, property_name):
            raise TypeError(
                f"Endpoint must provide a {property_name} property."
            )

    allowed_actions = (
        {"connect", "disconnect"} if role == "client"
        else {"start", "stop"}
    )
    control_actions = dict(actions or {})
    if not set(control_actions).issubset(allowed_actions):
        raise ValueError("One or more actions are not valid for this role.")

    ui_directory = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(ui_directory / "templates"),
        static_folder=str(ui_directory / "static"),
    )
    app.config["VPN_ENDPOINT"] = endpoint
    app.config["VPN_ROLE"] = role
    app.config["VPN_ACTIONS"] = control_actions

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

    @app.post("/api/control/<action>")
    def control(action: str):
        """Run one allowed lifecycle action and return updated status."""
        if action not in allowed_actions:
            return jsonify({
                "error": "Action is not available for this role."
            }), 404

        endpoint_instance = app.config["VPN_ENDPOINT"]
        handler = app.config["VPN_ACTIONS"].get(action)
        if handler is None:
            handler = getattr(endpoint_instance, action, None)

        if not callable(handler):
            return jsonify({"error": "Controller action is unavailable."}), 501

        try:
            handler()
        except Exception as error:
            return jsonify({
                "error": str(error),
                "status": serialize_endpoint(endpoint_instance, role),
            }), 409

        return jsonify({
            "message": f"{action.capitalize()} action completed.",
            "status": serialize_endpoint(endpoint_instance, role),
        })

    return app
