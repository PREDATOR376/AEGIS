import json

from src.perception import PerceptionSessionLogger


def test_writes_a_replayable_per_frame_record(tmp_path):
    logger = PerceptionSessionLogger(tmp_path)
    try:
        logger.record(
            frame_id=12,
            capture_timestamp_ns=123_456_789,
            health_pct=0.625,
            armor_pct=0.5,
            wanted_level=3,
            game_frame_shape=(1080, 1920, 4),
            health_roi={"x1": 0.0, "y1": 0.983, "x2": 0.071, "y2": 0.997},
            advisory={"severity": "warning"},
        )
    finally:
        logger.close()
    record = json.loads(logger.path.read_text(encoding="utf-8"))
    assert record["frame_id"] == 12
    assert record["health_pct"] == 0.625
    assert record["armor_pct"] == 0.5
    assert record["wanted_level"] == 3
    assert record["game_client_size"] == {"width": 1920, "height": 1080}
    assert record["advisory"] == {"severity": "warning"}
