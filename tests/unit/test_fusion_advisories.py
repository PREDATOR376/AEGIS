from src.reasoning import generate_advisory


def test_no_advisory_for_initial_or_unchanged_health():
    assert generate_advisory(health=0.8, armor=0.5, wanted=0, prev_health=None, prev_wanted=None, now=10.0) is None
    assert generate_advisory(health=0.76, armor=0.5, wanted=0, prev_health=0.8, prev_wanted=0, now=10.0) is None


def test_health_drop_becomes_tactical_advice_not_a_raw_value():
    advisory = generate_advisory(health=0.6, armor=0.5, wanted=0, prev_health=0.8, prev_wanted=0, now=10.0)
    assert advisory is not None
    assert advisory["severity"] == "warning"
    assert "60" not in advisory["title"] + advisory["body"]
    assert advisory["expires_at"] == 14.0


def test_critical_crossing_is_prioritized():
    advisory = generate_advisory(health=0.2, armor=0.5, wanted=1, prev_health=0.4, prev_wanted=1, now=10.0)
    assert advisory is not None
    assert advisory["severity"] == "critical"
    assert advisory["expires_at"] == 15.0
