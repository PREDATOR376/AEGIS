"""Wanted-level star detection from HUD color signals."""
from __future__ import annotations

import math

import numpy as np


def _crop_rect(frame: np.ndarray, roi: dict[str, float]) -> np.ndarray:
    """Return a normalized ROI crop, rejecting invalid frames immediately."""
    if not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] not in (3, 4):
        raise ValueError("Wanted extraction requires a BGR or BGRA frame")
    height, width = frame.shape[:2]
    if height == 0 or width == 0:
        raise ValueError("Wanted extraction received an empty frame")
    x1, y1 = math.floor(roi["x1"] * width), math.floor(roi["y1"] * height)
    x2, y2 = math.ceil(roi["x2"] * width), math.ceil(roi["y2"] * height)
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError("Wanted ROI is outside the captured frame")
    result = frame[y1:y2, x1:x2]
    if result.size == 0:
        raise ValueError("Wanted ROI crop is empty")
    return result


def extract_wanted_level(frame: np.ndarray, roi: dict[str, float], *,
                         min_star_density: float = 0.15) -> int:
    """Count active wanted stars (0-5) from a horizontal icon strip.

    GTA V places 5 star icons in a row above the minimap.  Active stars
    are bright yellow/white; inactive ones are transparent.  We divide the
    strip into 5 equal columns and test each for warm-bright pixel density.
    """
    crop = _crop_rect(frame, roi)
    blue = crop[..., 0].astype(np.int16)
    green = crop[..., 1].astype(np.int16)
    red = crop[..., 2].astype(np.int16)

    # Yellow state: R high, G high, B low
    yellow = (red >= 180) & (green >= 140) & (blue <= 130)
    # White/flash state: all channels bright
    white = (red >= 200) & (green >= 200) & (blue >= 200)
    active = yellow | white

    width = crop.shape[1]
    col_width = max(1, width // 5)
    stars = 0
    for i in range(5):
        col_start = i * col_width
        col_end = min(col_start + col_width, width)
        if col_end <= col_start:
            break
        density = active[:, col_start:col_end].mean()
        if density >= min_star_density:
            stars += 1
        else:
            break  # Stars light left-to-right; first gap means no more
    return stars
