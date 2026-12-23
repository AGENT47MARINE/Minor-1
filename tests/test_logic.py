"""Zones, behaviour rules, layout and backend. No AI model needed."""
import numpy as np
import pytest

from identity_manager import IdentityManager
from multi_camera import TILE_H, TILE_W, compose, fit_to_tile, to_mosaic
from services.state import LiveState
from theft_detection import SuspicionScorer
from zone_mapping import ZoneMapper

ZONES = {"shelf_1": [(0, 0), (300, 540)], "billing": [(320, 0), (600, 540)],
         "exit": [(620, 0), (960, 540)]}


def walk(path, conf=0.9):
    """path: [(x, seconds, height)]. Returns (flags, zone mapper, scorer)."""
    zones, scorer, flags, now = ZoneMapper(ZONES), SuspicionScorer(), [], 0.0
    for x, seconds, height in path:
        for _ in range(int(seconds * 15)):
            objects = {1: [x - 40, 400 - height, x + 40, 400, conf]}
            where, _ = zones.update(objects, now)
            flags += scorer.update(objects, where, zones, now)[1]
            now += 1 / 15
    return flags, zones, scorer


def test_picture_is_not_stretched():
    tile, scale, px, py = fit_to_tile(np.full((1080, 810, 3), 255, np.uint8))
    assert tile.shape == (TILE_H, TILE_W, 3)
    assert (px, py) == ((960 - 405) // 2, 0) and scale == 0.5


def test_box_maps_into_its_own_tile():
    _, transforms = compose([None, np.zeros((540, 960, 3), np.uint8)])
    assert transforms[0] is None
    assert to_mosaic([10, 20, 30, 40, 0.9], transforms[1]) == [970, 20, 990, 40, 0.9]


def test_no_zones_unless_drawn(tmp_path):
    from zone_mapping import load_zones
    assert load_zones(str(tmp_path / "none.json")) == {}


def test_dwell_time_counts_seconds():
    _, zones, _ = walk([(150, 4, 300)])
    assert zones.dwell_in(1, "shelf_1") == pytest.approx(4, abs=0.2)


def test_paying_customer_is_not_flagged():
    flags, _, _ = walk([(150, 5, 300), (450, 8, 300), (800, 3, 300)])
    assert flags == []


def test_bending_at_a_shelf_is_not_flagged():
    flags, _, scorer = walk([(150, 3, 300), (150, 3, 150)])
    assert flags == []
    assert "crouched" in scorer.people[1]["signals"]


def test_shelf_to_exit_without_billing_is_flagged_once():
    flags, _, _ = walk([(150, 5, 300), (800, 5, 300)])
    assert len(flags) == 1
    assert "skipped_billing" in flags[0]["signals"]


def test_walking_past_is_not_flagged():
    flags, _, _ = walk([(150, 0.4, 300), (800, 3, 300)])
    assert flags == []


def person(colour):
    image = np.zeros((540, 960, 3), np.uint8)
    image[100:400, 100:200] = colour
    return image, [100, 100, 200, 400, 0.9]


def test_returning_person_keeps_their_number():
    ids = IdentityManager()
    red, box = person((0, 0, 200))
    first = list(ids.assign(red, {"c0_1": box}, 0.0))
    ids.assign(red, {}, 1.0)
    assert list(ids.assign(red, {"c0_9": box}, 2.0)) == first


def test_differently_dressed_person_gets_a_new_number():
    ids = IdentityManager()
    red, box = person((0, 0, 200))
    blue, _ = person((200, 0, 0))
    first = list(ids.assign(red, {"c0_1": box}, 0.0))
    assert list(ids.assign(blue, {"c0_9": box}, 2.0)) != first


def test_dashboard_reports_offline_instead_of_old_numbers():
    now = [1000.0]
    state = LiveState(clock=lambda: now[0])
    state.add_telemetry({"session": "a", "people_count": 2, "people": [
        {"id": 1, "zone": "shelf_1", "dwell": 4.0}, {"id": 2, "zone": None}]})
    live = state.summary()
    assert (live["engine_online"], live["people_count"], live["total_ids"]) == (True, 2, 2)
    assert live["zones"] == [{"zone": "shelf_1", "now": 1, "visitors": 1, "avg_seconds": 4.0}]
    now[0] += 10
    assert (state.summary()["engine_online"], state.summary()["people_count"]) == (False, 0)


def test_backend_starts_and_answers_without_any_settings():
    from app import create_app
    api = create_app().test_client()
    assert api.get("/api/summary").status_code == 200
    assert api.get("/api/video").status_code == 503
    assert api.post("/api/detect", data="junk").status_code == 400
    assert api.post("/api/incident", json={"type": "FIRE", "score": 0.6}).status_code == 200
    assert api.get("/api/summary").json["incidents"][0]["type"] == "FIRE"
    assert api.get("/api/evidence/../main.py").status_code == 404
