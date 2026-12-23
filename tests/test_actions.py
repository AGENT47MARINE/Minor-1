"""The action model's plumbing. Accuracy is measured in training/train_actions.py."""
import numpy as np
import pytest
import torch

import action_model as am


class FixedNet:
    def __init__(self, logit):
        self.logit = logit

    def __call__(self, window):
        assert window.shape == (1, am.WINDOW, 4)
        return torch.full((1,), self.logit)


def recogniser(logit):
    r = am.ActionRecogniser.__new__(am.ActionRecogniser)
    r.encoder, r.nets, r.people = (lambda crops: torch.zeros(len(crops), 4)), [FixedNet(logit)], {}
    return r


def watch(r, seconds, start=0.0, height=300, fps=30, left=200):
    frame, chance, alerts = np.zeros((480, 640, 3), np.uint8), None, []
    for i in range(int(seconds * fps)):
        chances, new = r.update({1: (frame, [left, 50, left + 100, 50 + height, 0.9])}, start + i / fps)
        chance = chances[1]
        alerts += [(start + i / fps, k) for k in new]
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
    assert am.crop_person(np.zeros((480, 640, 3), np.uint8), box).shape == (224, 224, 3)
