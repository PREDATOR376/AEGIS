import numpy as np
import pytest

from src.config import ROIConfig
from src.perception.armor_extractor import extract_armor


ROI = ROIConfig(
    {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0},
    {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0},
    {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0},
    {},
    {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0},
)


@pytest.mark.parametrize("fill", [0.0, 0.25, 0.5, 0.75, 1.0])
def test_extracts_known_blue_fill(fill):
    frame = np.full((12, 100, 4), (20, 20, 20, 255), dtype=np.uint8)
    # Blue-dominant pixels: B=200, G=30, R=30 in BGRA order
    frame[:, :round(fill * 100), :] = (200, 30, 30, 255)
    assert extract_armor(frame, ROI) == pytest.approx(fill, abs=0.01)


def test_rejects_invalid_frame():
    with pytest.raises(ValueError, match="BGR"):
        extract_armor(np.zeros((10, 10), dtype=np.uint8), ROI)
