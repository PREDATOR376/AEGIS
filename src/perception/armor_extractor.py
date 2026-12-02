"""Armor-bar extraction using a lightweight BGR channel differential."""
from __future__ import annotations

import math

import numpy as np

from src.config import ROIConfig


def _crop(frame: np.ndarray, roi: dict[str, float]) -> np.ndarray:
    """Return a normalized ROI, rejecting invalid capture frames immediately."""
    if not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] not in (3, 4):
        raise ValueError("Armor extraction requires a BGR or BGRA frame")
    height, width = frame.shape[:2]
    if height == 0 or width == 0:
        raise ValueError("Armor extraction received an empty frame")
    x1, y1 = math.floor(roi["x1"] * width), math.floor(roi["y1"] * height)
    x2, y2 = math.ceil(roi["x2"] * width), math.ceil(roi["y2"] * height)
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError("Armor ROI is outside the captured frame")
    result = frame[y1:y2, x1:x2]
    if result.size == 0:
        raise ValueError("Armor ROI crop is empty")
    return result


def extract_armor(frame: np.ndarray, roi: ROIConfig, *, blue_delta: int = 20,
                  min_intensity: int = 50, column_threshold: float = 0.30) -> float:
    """Estimate armor as a 0.0–1.0 fill fraction.

    GTA V's armor bar is blue (B exceeds G/R).  Same column-density
    technique as health — height-invariant, handles HUD alpha blending.
    """
    bar = _crop(frame, roi.armor_bar)
    blue = bar[..., 0].astype(np.int16)
    green = bar[..., 1].astype(np.int16)
    red = bar[..., 2].astype(np.int16)
    filled = (blue >= min_intensity) & (blue - np.maximum(green, red) >= blue_delta)
    filled_columns = filled.mean(axis=0) >= column_threshold
    return float(np.clip(filled_columns.mean(), 0.0, 1.0))
