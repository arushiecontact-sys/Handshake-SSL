import pytest

from expiry_monitor import check_expiry


@pytest.mark.parametrize("days, expected_level", [
    (-5, "EXPIRED"),
    (0, "CRITICAL"),
    (3, "CRITICAL"),
    (7, "CRITICAL"),
    (8, "WARNING"),
    (15, "WARNING"),
    (30, "WARNING"),
    (31, "OK"),
    (90, "OK"),
])
def test_levels(days, expected_level):
    assert check_expiry(days)["level"] == expected_level


def test_threshold_is_reported():
    assert check_expiry(5)["threshold"] == 7
    assert check_expiry(20)["threshold"] == 30


def test_colour_matches_level():
    assert check_expiry(5)["color"] == "red"
    assert check_expiry(20)["color"] == "yellow"
    assert check_expiry(60)["color"] == "green"