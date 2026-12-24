"""The action model's plumbing. Accuracy is measured in training/train_review2.py and
train_review3.py."""
import threading

import numpy as np
import pytest
import torch

import action_model as am


def recogniser(score, background=False):
    def model(crops):
        assert len(crops) == am.WINDOW and crops[0].shape == (256, 256, 3)
        return score if isinstance(score, dict) else {"hiding": score}
    return am.ActionRecogniser(model, background)


def watch(r, seconds, start=0.0, height=300, fps=30, left=200):
    frame, chance, alerts = np.zeros((480, 640, 3), np.uint8), None, []
    for i in range(int(seconds * fps)):
        chances, new = r.update({1: (frame, [left, 50, left + 100, 50 + height, 0.9])}, start + i / fps)
        chance = chances[1] and chances[1]["hiding"]
        alerts += [(start + i / fps, action) for _, action in new]
    return chance, alerts


def test_waits_for_enough_video_before_deciding():
    chance, alerts = watch(recogniser(3.0), 3.5)
    assert chance is None and alerts == []


def test_hiding_is_reported_once_then_again_only_after_a_pause():
    chance, alerts = watch(recogniser(3.0), 16)
    assert chance == pytest.approx(0.95, abs=0.01)
    assert len(alerts) == 2 and alerts[1][0] - alerts[0][0] >= 10


def test_normal_is_not_reported():
    chance, alerts = watch(recogniser(-3.0), 8)
    assert chance < 0.5 and alerts == []


def test_each_action_is_reported_on_its_own():
    _, alerts = watch(recogniser({"hiding": 3.0, "throwing": 2.0}), 8)
    assert [action for _, action in alerts] == ["hiding", "throwing"]


def test_eating_is_experimental_so_it_is_shown_but_never_reported():
    r, frame, box = recogniser({"hiding": -3.0, "eating": 3.0}), np.zeros((480, 640, 3), np.uint8), [200, 50, 300, 350, 0.9]
    alerts = []
    for i in range(240):
        chances, new = r.update({1: (frame, box)}, i / 30)
        alerts += new
    assert chances[1]["eating"] > 0.9 and alerts == []


def test_the_saved_model_has_all_three_actions():
    assert set(torch.load(am.WEIGHTS, map_location="cpu", weights_only=True)) == {"hiding", "eating", "throwing"}


def test_saving_one_action_keeps_the_others(tmp_path):
    path = str(tmp_path / "layers.pt")
    am.save_layers({"hiding": {"b": torch.tensor(1.0)}, "eating": {"b": torch.tensor(2.0)}}, path)
    am.save_layers({"eating": {"b": torch.tensor(5.0)}}, path)
    saved = torch.load(path, weights_only=True)
    assert saved["hiding"]["b"] == 1 and saved["eating"]["b"] == 5


def test_leaving_the_picture_starts_again():
    r = recogniser(3.0)
    watch(r, 6)
    assert watch(r, 2, start=20.0)[0] is None


def test_far_away_people_are_not_judged():
    assert watch(recogniser(3.0), 8, height=100) == (None, [])


def test_people_cut_off_at_the_side_are_not_judged():
    assert watch(recogniser(3.0), 8, left=0) == (None, [])
    assert watch(recogniser(3.0), 8, left=540) == (None, [])


@pytest.mark.parametrize("box", [[-50, -20, 100, 400], [600, 100, 700, 500], [100, 50, 200, 350]])
def test_crop_is_always_the_same_size(box):
    assert am.crop_person(np.zeros((480, 640, 3), np.uint8), box).shape == (256, 256, 3)


def test_a_slow_model_never_holds_up_the_video():
    started, release = threading.Event(), threading.Event()

    def slow(crops):
        started.set()
        release.wait(5)
        return {"hiding": 3.0}
    r = am.ActionRecogniser(slow, background=True)
    chance, _ = watch(r, 6)  # returns although the model has not answered yet
    assert started.is_set() and chance is None
    release.set()


def test_background_answers_reach_the_right_person():
    done = threading.Semaphore(0)

    def model(crops):
        done.release()
        return {"hiding": 3.0 if crops[0].mean() > 100 else -3.0}
    r = am.ActionRecogniser(model, background=True)
    dark, bright = np.zeros((480, 640, 3), np.uint8), np.full((480, 640, 3), 200, np.uint8)
    box, chances = [200, 50, 300, 350, 0.9], {}
    for i in range(24):
        chances, _ = r.update({"a": (dark, box), "b": (bright, box)}, i / 5)
        if i in (15, 19):
            assert done.acquire(timeout=5) and done.acquire(timeout=5)
    for _ in range(200):
        chances, _ = r.update({"a": (dark, box), "b": (bright, box)}, 4.6)
        if None not in chances.values():
            break
        threading.Event().wait(0.01)
    assert chances["a"]["hiding"] < 0.1 and chances["b"]["hiding"] > 0.9


def test_engine_still_runs_without_the_video_model(monkeypatch, tmp_path):
    monkeypatch.setattr(am, "VIDEO_MODEL", str(tmp_path))
    assert am.load_recogniser() is None
