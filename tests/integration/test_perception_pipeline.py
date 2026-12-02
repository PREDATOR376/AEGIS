import uuid

from src.ipc import StateRingBuffer


def test_state_ring_delivers_latest_complete_perception_state():
    name = f"aegis_state_{uuid.uuid4().hex}"
    ring = StateRingBuffer(name, slots=2, payload_size=512, create=True)
    reader = StateRingBuffer(name, slots=2, payload_size=512, create=False)
    try:
        ring.write_state({"frame_id": 1, "timestamp": 1.0, "health_pct": 0.80, "armor_pct": 0.50, "wanted_level": 0})
        state2 = {
            "frame_id": 2,
            "timestamp": 2.0,
            "health_pct": 0.20,
            "armor_pct": 0.0,
            "wanted_level": 3,
            "advisory": {
                "title": "Disengage immediately",
                "body": "Critically wounded under heavy pursuit. Break contact and find interior cover.",
                "severity": "critical",
                "expires_at": 8.0,
            },
        }
        ring.write_state(state2)
        assert reader.read_latest() == state2
    finally:
        reader.close()
        ring.close()
