"""Flask application factory for the MiniVPN client UI."""

from flask import Flask

from ui.common.app import create_status_app


def create_app(client_controller, actions=None) -> Flask:
    """Create the client dashboard around an existing VPNClient."""
    return create_status_app(client_controller, "client", actions=actions)
