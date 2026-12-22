"""Tests for packet replay protection."""

import pytest

from crypto.replay import ReplayError, ReplayWindow


def test_accepts_first_sequence_number():
    window = ReplayWindow()

    assert window.accept(0) is True


def test_accepts_newer_sequence_numbers():
    window = ReplayWindow()

    assert window.accept(10) is True
    assert window.accept(11) is True
    assert window.accept(12) is True


def test_rejects_duplicate_sequence_number():
    window = ReplayWindow()

    assert window.accept(5) is True
    assert window.accept(5) is False


def test_accepts_out_of_order_packet_inside_window():
    window = ReplayWindow()

    assert window.accept(10) is True
    assert window.accept(12) is True
    assert window.accept(11) is True


def test_rejects_packet_outside_window():
    window = ReplayWindow()

    assert window.accept(100) is True
    assert window.accept(100 - 64) is False


def test_rejects_duplicate_out_of_order_packet():
    window = ReplayWindow()

    assert window.accept(20) is True
    assert window.accept(18) is True
    assert window.accept(18) is False


def test_large_sequence_jump_resets_window():
    window = ReplayWindow()

    assert window.accept(1) is True
    assert window.accept(1000) is True
    assert window.accept(999) is True
    assert window.accept(1) is False


@pytest.mark.parametrize("value", [-1, 1.5, "2", None, True])
def test_rejects_invalid_sequence_number(value):
    window = ReplayWindow()

    with pytest.raises(ReplayError):
        window.accept(value)
