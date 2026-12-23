"""Clips are complete, and saving one never holds up the video."""
import os
import time

import cv2
import numpy as np

from evidence import EvidenceRecorder


def frames_in(path):
    video, count = cv2.VideoCapture(path), 0
    while video.read()[0]:
        count += 1
    return count


def test_clip_holds_the_seconds_before_and_after(tmp_path):
    recorder, frame = EvidenceRecorder(str(tmp_path)), np.full((240, 320, 3), 90, np.uint8)
    for i in range(80):  # 8 seconds before, of which 5 are kept
        recorder.add(frame, i / 10)
    name = recorder.start("test", frame, 8.0)
    for i in range(80, 200):  # 12 seconds after, of which 10 are kept
        recorder.add(frame, i / 10)
    recorder.close()
    assert 145 <= frames_in(os.path.join(tmp_path, name)) <= 152


def test_starting_a_clip_does_not_wait_for_the_encoder(tmp_path, monkeypatch):
    class SlowWriter:
        def __init__(self, *args): pass
        def write(self, frame): time.sleep(0.02)
        def release(self): pass
    monkeypatch.setattr(cv2, "VideoWriter", SlowWriter)
    recorder, frame = EvidenceRecorder(str(tmp_path)), np.zeros((240, 320, 3), np.uint8)
    for i in range(50):
        recorder.add(frame, i / 10)
    start = time.perf_counter()
    recorder.start("test", frame, 5.0)
    assert time.perf_counter() - start < 0.3  # encoding here would take a second
    recorder.close()
