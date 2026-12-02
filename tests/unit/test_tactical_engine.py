import pytest
from src.reasoning.tactical_engine import generate_advisory


def test_critical_health_under_pursuit_is_highest_priority():
    adv = generate_advisory(
        health=0.10, armor=0.0, wanted=4,
        prev_health=0.50, prev_wanted=3, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "critical"
    assert "Disengage" in adv["title"]
    assert adv["expires_at"] == pytest.approx(16.0)


def test_low_health_with_active_wanted():
    adv = generate_advisory(
        health=0.25, armor=0.50, wanted=2,
        prev_health=0.25, prev_wanted=2, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "critical"
    assert "Take cover" in adv["title"]


def test_low_health_without_wanted():
    adv = generate_advisory(
        health=0.25, armor=0.50, wanted=0,
        prev_health=0.25, prev_wanted=0, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "warning"
    assert "heal" in adv["title"].lower()


def test_extreme_wanted_level():
    adv = generate_advisory(
        health=0.90, armor=1.0, wanted=4,
        prev_health=0.90, prev_wanted=3, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "critical"
    assert "Extreme heat" in adv["title"]


def test_pursuit_without_armor():
    adv = generate_advisory(
        health=0.80, armor=0.05, wanted=3,
        prev_health=0.80, prev_wanted=3, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "warning"
    assert "protection" in adv["title"].lower()


def test_taking_fire_under_pursuit():
    adv = generate_advisory(
        health=0.60, armor=0.50, wanted=2,
        prev_health=0.85, prev_wanted=2, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "warning"
    assert "Taking fire under pursuit" in adv["title"]


def test_heavy_damage_drop_without_high_wanted():
    adv = generate_advisory(
        health=0.70, armor=0.50, wanted=0,
        prev_health=0.85, prev_wanted=0, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "warning"
    assert "Taking heavy damage" in adv["title"]


def test_wanted_rise_produces_info_card():
    adv = generate_advisory(
        health=0.90, armor=0.50, wanted=2,
        prev_health=0.90, prev_wanted=0, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "info"
    assert "Police" in adv["title"]


def test_wanted_drop_produces_clearance_card():
    adv = generate_advisory(
        health=0.90, armor=0.50, wanted=0,
        prev_health=0.90, prev_wanted=3, now=10.0,
    )
    assert adv is not None
    assert adv["severity"] == "info"
    assert "cleared" in adv["title"].lower()


def test_no_advisory_when_stable():
    adv = generate_advisory(
        health=0.80, armor=0.50, wanted=0,
        prev_health=0.82, prev_wanted=0, now=10.0,
    )
    assert adv is None
