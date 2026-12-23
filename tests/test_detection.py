"""Real YOLO on real photos: are the boxes where the people are?"""
import os

import cv2
import numpy as np
import pytest

ultralytics = pytest.importorskip("ultralytics")
from ultralytics.utils import ASSETS

from multi_camera import compose
from pipeline import Pipeline

# Approximate positions of the people in the sample bus.jpg (810x1080), checked by eye.
BUS_PEOPLE = [(50, 400, 245, 905), (222, 405, 345, 860), (668, 390, 810, 880)]


def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return w * h / (area(a) + area(b) - w * h)


@pytest.fixture(scope="module")
def bus():
    return cv2.imread(os.path.join(str(ASSETS), "bus.jpg"))


def pan(image, step):
    """A camera-like view of the photo that slides sideways: known, smooth motion."""
    canvas = np.full((1080, 1500, 3), 114, np.uint8)
    x = 100 + 8 * step
    canvas[:, x:x + image.shape[1]] = image
    return canvas, x


def test_boxes_match_the_people(bus):
    pipe = Pipeline(1, detect_fire=False, detect_actions=False)
    result = pipe.process([bus], 0.0)
    _, [(scale, ox, oy)] = compose([bus])
    found = [[(p["box"][0] - ox) / scale, (p["box"][1] - oy) / scale,
              (p["box"][2] - ox) / scale, (p["box"][3] - oy) / scale]
             for p in result["people"]]
    for person in BUS_PEOPLE:
        assert max(iou(person, f) for f in found) > 0.7
    assert len(found) <= 4  # a fourth person is partly hidden at the left edge


def test_ids_stay_the_same_while_people_move(bus):
    pipe = Pipeline(1, detect_fire=False, detect_actions=False)
    ids = []
    for step in range(30):
        view, _ = pan(bus, step)
        people = pipe.process([view], step / 15)["people"]
        ids.append(tuple(sorted(p["id"] for p in people if p["confidence"] > 0.6)))
    assert len(set(ids[2:])) == 1
    assert len(ids[-1]) >= 3


def test_no_ghost_boxes_after_people_leave(bus):
    pipe = Pipeline(1, detect_fire=False, detect_actions=False)
    for step in range(5):
        assert pipe.process([bus], step / 15)["people_count"] >= 3
    assert pipe.process([np.full_like(bus, 114)], 0.4)["people_count"] == 0


def test_blank_and_noise_frames_have_no_people():
    pipe = Pipeline(1, detect_fire=False, detect_actions=False)
    noise = np.random.default_rng(0).integers(0, 255, (720, 1280, 3), np.uint8)
    for t, frame in enumerate([np.zeros_like(noise), noise, noise]):
        assert pipe.process([frame], t / 15)["people"] == []


def test_offline_camera_does_not_shift_the_others(bus):
    pipe = Pipeline(2, detect_fire=False, detect_actions=False)
    result = pipe.process([None, bus], 0.0)
    assert result["people_count"] >= 3
    assert all(p["box"][0] >= 960 for p in result["people"])  # still in the second tile
