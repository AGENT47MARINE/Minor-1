"""Saves a short clip around an incident, including the seconds before it."""
import os
import time
from collections import deque

import cv2
import numpy as np

EVIDENCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidence")


class EvidenceRecorder:
    FPS = 10
    BEFORE, AFTER = 5, 10  # seconds

    def __init__(self, folder=EVIDENCE_DIR):
        self.folder = folder
        self.buffer = deque(maxlen=self.BEFORE * self.FPS)  # JPEG bytes: small in memory
        self.last_kept = None
        self.writer = None
        self.stop_at = 0.0

    def add(self, frame, now):
        if self.last_kept is not None and now - self.last_kept < 0.95 / self.FPS:
            return
        self.last_kept = now
        if self.writer is None:
            self.buffer.append(cv2.imencode(".jpg", frame)[1].tobytes())
            return
        self.writer.write(frame)
        if now >= self.stop_at:
            self.close()

    def start(self, kind, frame, now):
        """Start a clip and return its file name. While one is recording, extend it."""
        self.stop_at = now + self.AFTER
        if self.writer is not None:
            return self.name
        os.makedirs(self.folder, exist_ok=True)
        self.name = f"{kind}_{time.strftime('%Y%m%d_%H%M%S')}.webm"  # VP8 plays in browsers
        h, w = frame.shape[:2]
        self.writer = cv2.VideoWriter(os.path.join(self.folder, self.name),
                                      cv2.VideoWriter_fourcc(*"VP80"), self.FPS, (w, h))
        for jpeg in self.buffer:
            self.writer.write(cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR))
        self.buffer.clear()
        return self.name

    def close(self):
        if self.writer is not None:
            self.writer.release()
            self.writer = None
