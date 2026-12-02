"""Per-frame perception logging for replay-based calibration."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any


class PerceptionSessionLogger:
    """Append newline-delimited JSON records and flush each one for safety."""

    def __init__(self, directory: str | Path) -> None:
        directory = Path(directory)
        if not directory.is_absolute():
            directory = Path(__file__).resolve().parents[2] / directory
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
        self.path = directory / f"perception-{stamp}.jsonl"
        self._stream = self.path.open("x", encoding="utf-8")

    def record(self, *, frame_id: int, capture_timestamp_ns: int, health_pct: float,
               armor_pct: float = 0.0, wanted_level: int = 0,
               game_frame_shape: tuple[int, ...], health_roi: dict[str, float],
               advisory: dict[str, Any] | None) -> None:
        record: dict[str, Any] = {
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "recorded_at_unix_s": time.time(),
            "frame_id": frame_id,
            "capture_timestamp_ns": capture_timestamp_ns,
            "health_pct": round(health_pct, 4),
            "armor_pct": round(armor_pct, 4),
            "wanted_level": wanted_level,
            "game_client_size": {"width": game_frame_shape[1], "height": game_frame_shape[0]},
            "health_roi": health_roi,
        }
        if advisory is not None:
            record["advisory"] = advisory
        self._stream.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
        self._stream.flush()

    def close(self) -> None:
        self._stream.close()
