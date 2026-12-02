"""Deterministic tactical reasoning over combined game state."""
from __future__ import annotations


def _card(title: str, body: str, severity: str, expires_at: float) -> dict:
    return {"title": title, "body": body, "severity": severity, "expires_at": expires_at}


def generate_advisory(*, health: float, armor: float, wanted: int,
                      prev_health: float | None, prev_wanted: int | None,
                      now: float) -> dict | None:
    """Deterministic tactical reasoning over combined game state.

    This is a rule-based decision table, not a generative AI model.
    Rules are priority-ordered; first match wins.  Returns an advisory
    dict compatible with the overlay renderer, or None if the current
    state doesn't warrant guidance.
    """
    health_drop = (prev_health - health) if prev_health is not None else 0.0
    wanted_rose = prev_wanted is not None and prev_wanted == 0 and wanted >= 1
    wanted_dropped = prev_wanted is not None and prev_wanted >= 1 and wanted == 0

    # Priority 1: Critical health under heavy pursuit
    if health <= 0.15 and wanted >= 3:
        return _card(
            "Disengage immediately",
            "Critically wounded under heavy pursuit. Break contact and find interior cover.",
            "critical",
            now + 6.0,
        )

    # Priority 2: Low health with any active pursuit
    if health <= 0.30 and wanted >= 1:
        return _card(
            "Take cover now",
            "Low health with active pursuit. Break line of sight.",
            "critical",
            now + 5.0,
        )

    # Priority 3: Low health, no pursuit
    if health <= 0.30 and wanted == 0:
        return _card(
            "Find cover and heal",
            "Health is critical. Use a health item or snack.",
            "warning",
            now + 5.0,
        )

    # Priority 4: Extreme wanted level
    if wanted >= 4:
        return _card(
            "Extreme heat",
            "Maximum pursuit. Hide in a building or use a vehicle to escape the zone.",
            "critical",
            now + 6.0,
        )

    # Priority 5: Medium pursuit without armor
    if wanted == 3 and armor <= 0.10:
        return _card(
            "Pursuit without protection",
            "3-star pursuit with no armor. Stay in vehicles.",
            "warning",
            now + 5.0,
        )

    # Priority 6: Taking significant damage during pursuit
    if health_drop >= 0.20 and wanted >= 2:
        return _card(
            "Taking fire under pursuit",
            "Significant damage while evading. Change route and find hard cover.",
            "warning",
            now + 4.0,
        )

    # Priority 7: Health drop (existing behavior)
    if health_drop >= 0.12:
        return _card(
            "Taking heavy damage",
            "Reposition before re-engaging.",
            "warning",
            now + 4.0,
        )

    # Priority 8: Wanted level just appeared
    if wanted_rose:
        return _card(
            "Police alerted",
            "Wanted level increased. Expect pursuit vehicles.",
            "info",
            now + 4.0,
        )

    # Priority 9: Wanted level cleared
    if wanted_dropped:
        return _card(
            "Heat cleared",
            "Wanted level cleared. Safe to resume objectives.",
            "info",
            now + 3.0,
        )

    return None
