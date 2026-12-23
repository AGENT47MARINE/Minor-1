"""Saves a short clip around an incident, including the seconds before it.

Encoding is slow, so it happens in its own thread and never holds up the video.
"""
import os
import queue
import threading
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
        self.pictures = None  # waiting to be written to the clip being recorded
        self.threads = []
        self.stop_at = 0.0

    def add(self, frame, now):
        if self.last_kept is not None and now - self.last_kept < 0.95 / self.FPS:
            return
        self.last_kept = now
        jpeg = cv2.imencode(".jpg", frame)[1].tobytes()
        if self.pictures is None:
            self.buffer.append(jpeg)
            return
        self.pictures.put(jpeg)
        if now >= self.stop_at:
            self._finish()

    def start(self, kind, frame, now):
        """Start a clip and return its file name. While one is recording, extend it."""
        self.stop_at = now + self.AFTER
        if self.pictures is not None:
            return self.name
        os.makedirs(self.folder, exist_ok=True)
        self.name = f"{kind}_{time.strftime('%Y%m%d_%H%M%S')}.webm"  # VP8 plays in browsers
        self.pictures = queue.Queue()
        for jpeg in self.buffer:
            self.pictures.put(jpeg)
        self.buffer.clear()
        h, w = frame.shape[:2]
        thread = threading.Thread(target=self._write, args=(
            os.path.join(self.folder, self.name), (w, h), self.pictures))
        thread.start()
        self.threads = [t for t in self.threads if t.is_alive()] + [thread]
        return self.name

    def _write(self, path, size, pictures):
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"VP80"), self.FPS, size)
        while (jpeg := pictures.get()) is not None:
            writer.write(cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR))
        writer.release()

    def _finish(self):
        if self.pictures is not None:
            self.pictures.put(None)
            self.pictures = None

    def close(self):
        """Finish every clip. Waits until the files are complete."""
        self._finish()
        for thread in self.threads:
            thread.join()
