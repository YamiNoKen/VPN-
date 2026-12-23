"""Create a Flask dashboard and lifecycle-control API."""

from collections import deque
from datetime import datetime, timezone
from pathlib import Path
import threading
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
    event_history = deque(maxlen=100)
    event_lock = threading.Lock()
    previous_status = None
    next_event_id = 1

    def add_event(message: str, level: str = "INFO") -> None:
        """Store one timestamped dashboard event."""
        nonlocal next_event_id
        event = {
            "id": next_event_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "message": message,
        }
        with event_lock:
            event_history.append(event)
            next_event_id += 1

    def observe_status(payload: dict) -> None:
        """Record lifecycle changes observed through the status API."""
        nonlocal previous_status
        current_status = str(payload.get("status") or "UNKNOWN").upper()
        if current_status == previous_status:
            return

        messages = {
            "CONNECTED": "VPN connection established",
            "DISCONNECTED": "VPN client disconnected",
            "CONNECTING": "VPN connection attempt started",
            "LISTENING": "VPN server is listening",
            "STOPPED": "VPN server stopped",
            "INACTIVE": "VPN connection became inactive",
            "ERROR": "VPN controller entered an error state",
        }
        message = messages.get(
            current_status, f"VPN state changed to {current_status}"
        )
        level = (
            "ERROR" if current_status == "ERROR"
            else "WARNING" if current_status == "INACTIVE"
            else "INFO"
        )
        add_event(message, level)
        previous_status = current_status

    add_event(f"{role.title()} dashboard initialized")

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
        payload = serialize_endpoint(app.config["VPN_ENDPOINT"], role)
        observe_status(payload)
        return jsonify(payload)

    @app.get("/api/events")
    def events():
        """Return the most recent dashboard events, newest first."""
        with event_lock:
            return jsonify({"events": list(reversed(event_history))})

    @app.post("/api/events/clear")
    def clear_events():
        """Clear the visible event history."""
        with event_lock:
            event_history.clear()
        add_event("Event history cleared")
        return jsonify({"message": "Event history cleared."})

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
            add_event(
                f"{action.capitalize()} failed: {error}", "ERROR"
            )
            payload = serialize_endpoint(endpoint_instance, role)
            observe_status(payload)
            return jsonify({
                "error": str(error),
                "status": payload,
            }), 409

        payload = serialize_endpoint(endpoint_instance, role)
        add_event(f"{action.capitalize()} action completed")
        observe_status(payload)
        return jsonify({
            "message": f"{action.capitalize()} action completed.",
            "status": payload,
        })

    return app
