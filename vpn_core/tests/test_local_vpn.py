"""Tests for the complete local MiniVPN integration."""

import time

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from network.local_vpn import LocalVPN, LocalVPNError


def _wait_for_connection(vpn):
    """Wait until both local endpoints report an active connection."""
    deadline = time.monotonic() + 2.0
    while not vpn.is_running:
        if time.monotonic() >= deadline:
            pytest.fail("Local VPN endpoints did not become connected.")
        time.sleep(0.01)


def test_local_vpn_connects_and_forwards_synthetic_packets_both_ways():
    client_key = Ed25519PrivateKey.generate()
    server_key = Ed25519PrivateKey.generate()

    with LocalVPN(
        "local-test-client",
        client_key,
        server_key,
        idle_timeout=None,
    ) as vpn:
        _wait_for_connection(vpn)

        client_packet = b"synthetic client packet"
        vpn.client_tun.inject_packet(client_packet)
        assert (
            vpn.server_tun.read_written_packet(timeout=2.0)
            == client_packet
        )

        server_packet = b"synthetic server packet"
        vpn.server_tun.inject_packet(server_packet)
        assert (
            vpn.client_tun.read_written_packet(timeout=2.0)
            == server_packet
        )

        assert vpn.client.stats.packets_sent == 1
        assert vpn.client.stats.packets_received == 1
        assert vpn.server.stats.packets_sent == 1
        assert vpn.server.stats.packets_received == 1


def test_local_vpn_rejects_starting_twice():
    vpn = LocalVPN(
        "local-test-client",
        Ed25519PrivateKey.generate(),
        Ed25519PrivateKey.generate(),
        idle_timeout=None,
    )

    try:
        vpn.start()
        with pytest.raises(LocalVPNError, match="already started"):
            vpn.start()
    finally:
        vpn.stop()


def test_local_vpn_stop_is_safe_before_start_and_more_than_once():
    vpn = LocalVPN(
        "local-test-client",
        Ed25519PrivateKey.generate(),
        Ed25519PrivateKey.generate(),
    )

    vpn.stop()
    vpn.stop()

    with pytest.raises(LocalVPNError, match="already been closed"):
        vpn.start()


def test_local_vpn_requires_ed25519_private_keys():
    with pytest.raises(LocalVPNError, match="Ed25519"):
        LocalVPN("local-test-client", object(), object())
