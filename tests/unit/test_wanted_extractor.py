import numpy as np
import pytest

from src.perception.wanted_extractor import extract_wanted_level


RECT_ROI = {"x1": 0.0, "y1": 0.0, "x2": 1.0, "y2": 1.0}


def test_detects_three_yellow_stars():
    # 100px wide, 20px tall strip with 3 of 5 columns filled yellow
    frame = np.full((20, 100, 4), (40, 40, 40, 255), dtype=np.uint8)
    # Fill columns 0-2 (0 to 60px) with yellow star color (BGRA: B=80, G=200, R=240, A=255)
    frame[:, :60, :] = (80, 200, 240, 255)
    assert extract_wanted_level(frame, RECT_ROI) == 3


def test_zero_stars_on_dark_frame():
    frame = np.full((20, 100, 4), (30, 30, 30, 255), dtype=np.uint8)
    assert extract_wanted_level(frame, RECT_ROI) == 0


def test_five_white_flashing_stars():
    frame = np.full((20, 100, 4), (240, 240, 240, 255), dtype=np.uint8)
    assert extract_wanted_level(frame, RECT_ROI) == 5


def test_stops_counting_on_gap():
    frame = np.full((20, 100, 4), (40, 40, 40, 255), dtype=np.uint8)
    # Col 0 (0-20px) yellow, Col 1 (20-40px) dark, Col 2 (40-60px) yellow
    frame[:, 0:20, :] = (80, 200, 240, 255)
    frame[:, 40:60, :] = (80, 200, 240, 255)
    assert extract_wanted_level(frame, RECT_ROI) == 1


def test_rejects_invalid_frame():
    with pytest.raises(ValueError, match="BGR"):
        extract_wanted_level(np.zeros((10, 10), dtype=np.uint8), RECT_ROI)
