"""Flask application factory for the MiniVPN server UI."""

from flask import Flask

from ui.common.app import create_status_app


def create_app(server_controller, actions=None) -> Flask:
    """Create the server dashboard around an existing VPNServer."""
    return create_status_app(server_controller, "server", actions=actions)
