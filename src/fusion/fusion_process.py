"""Frame perception and state publication bridge."""
from __future__ import annotations
import logging
import time
from multiprocessing.synchronize import Event

from src.config import AegisConfig
from src.ipc import RingBuffer, StateRingBuffer
from src.perception import (
    PerceptionSessionLogger,
    extract_armor,
    extract_health,
    extract_wanted_level,
    health_hud_is_visible,
)
from src.reasoning import generate_advisory

log = logging.getLogger(__name__)


def _game_client_frame(frame, config: AegisConfig):
    """Crop desktop capture to GTA V's client area before applying HUD ROIs.

    DXGI captures the display, whereas game HUD coordinates are relative to the
    game client.  This keeps the configured normalized HUD coordinates correct
    when GTA V is windowed or shares a display with other windows.
    """
    try:
        import win32gui
        hwnd = win32gui.FindWindow(config.game.window_class, None) or win32gui.FindWindow(None, config.game.window_title)
        if not hwnd or win32gui.IsIconic(hwnd):
            return None
        left, top = win32gui.ClientToScreen(hwnd, (0, 0))
        right, bottom = win32gui.ClientToScreen(hwnd, win32gui.GetClientRect(hwnd)[2:])
        height, width = frame.shape[:2]
        left, right = max(0, left), min(width, right)
        top, bottom = max(0, top), min(height, bottom)
        if right - left < 300 or bottom - top < 200:
            return None
        return frame[top:bottom, left:right]
    except Exception:
        log.exception("Unable to resolve GTA V client bounds")
        return None


def run_fusion(config: AegisConfig, capture_rb_name: str, state_rb_name: str, shutdown_event: Event) -> None:
    ring = RingBuffer(capture_rb_name, config.ipc.ring_buffer_slots, config.ipc.frame_height, config.ipc.frame_width, config.ipc.frame_channels, create=False)
    state_ring = StateRingBuffer(state_rb_name, config.ipc.ring_buffer_slots, config.ipc.metadata_size, create=False)
    session_log: PerceptionSessionLogger | None = None
    previous_health: float | None = None
    previous_wanted: int | None = None
    try:
        session_log = PerceptionSessionLogger(config.system.perception_log_dir)
        log.info("Perception session log: %s", session_log.path)
        while not shutdown_event.is_set():
            item = ring.read_frame()
            if item is None:
                time.sleep(0.001)
                continue
            frame, frame_id, timestamp_ns = item
            game_frame = _game_client_frame(frame, config)
            if game_frame is None:
                time.sleep(0.1)
                continue
            try:
                if not health_hud_is_visible(game_frame, config.roi, min_intensity=int(config.perception.health["min_intensity"])):
                    continue
                health_pct = extract_health(
                    game_frame, config.roi,
                    green_delta=int(config.perception.health["green_delta"]),
                    red_delta=int(config.perception.health["red_delta"]),
                    min_intensity=int(config.perception.health["min_intensity"]),
                    column_threshold=float(config.perception.health["col_threshold"]),
                )
                armor_pct = extract_armor(
                    game_frame, config.roi,
                    min_intensity=int(config.perception.health["min_intensity"]),
                )
                wanted_level = extract_wanted_level(
                    game_frame, config.roi.wanted_stars,
                )
            except ValueError:
                log.exception("Skipping frame %s: invalid ROI", frame_id)
                continue
            now = time.perf_counter()
            advisory = generate_advisory(
                health=health_pct,
                armor=armor_pct,
                wanted=wanted_level,
                prev_health=previous_health,
                prev_wanted=previous_wanted,
                now=now,
            )
            previous_health = health_pct
            previous_wanted = wanted_level
            payload = {
                "frame_id": frame_id,
                "timestamp": timestamp_ns / 1_000_000_000,
                "health_pct": health_pct,
                "armor_pct": armor_pct,
                "wanted_level": wanted_level,
            }
            if advisory is not None:
                payload["advisory"] = advisory
            session_log.record(
                frame_id=frame_id,
                capture_timestamp_ns=timestamp_ns,
                health_pct=health_pct,
                armor_pct=armor_pct,
                wanted_level=wanted_level,
                game_frame_shape=game_frame.shape,
                health_roi=config.roi.health_bar,
                advisory=advisory,
            )
            state_ring.write_state(payload)
    finally:
        ring.close()
        state_ring.close()
        if session_log is not None:
            session_log.close()
