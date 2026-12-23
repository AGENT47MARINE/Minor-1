"""Video sources (webcam, IP camera, file) and the tiled display."""
import os
import threading
import time

import cv2
import numpy as np

TILE_W, TILE_H = 960, 540


class LiveCamera:
    """Webcam or network stream, read on its own thread so frames are always fresh."""

    is_file = False
    RECONNECT_SECONDS = 5

    def __init__(self, src):
        self.src = src
        self.lock = threading.Lock()
        self.frame = None
        self.seq = 0
        self.status = "connecting"
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while self.running:
            cap = cv2.VideoCapture(self.src)
            if isinstance(self.src, int):
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            failures = 0
            while self.running and cap.isOpened() and failures < 10:
                ok, frame = cap.read()
                if not ok:
                    failures += 1
                    time.sleep(0.05)
                    continue
                failures = 0
                with self.lock:
                    self.frame, self.status = frame, "online"
                    self.seq += 1
            cap.release()
            with self.lock:
                self.frame, self.status = None, "offline"
            deadline = time.time() + self.RECONNECT_SECONDS
            while self.running and time.time() < deadline:
                time.sleep(0.1)

    def read(self):
        with self.lock:
            return self.frame

    def release(self):
        self.running = False
        self.thread.join(timeout=2)


class VideoFile:
    """Recorded video: every frame is processed once, in order."""

    is_file = True

    def __init__(self, path, loop=False):
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise ValueError(f"Cannot open video file: {path}")
        self.loop = loop
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
        self.status = "online"
        self.seq = 0

    def read(self):
        ok, frame = self.cap.read()
        if not ok and self.loop:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
        if not ok:
            self.status = "ended"
            return None
        self.seq += 1
        return frame

    def release(self):
        self.cap.release()


def open_source(src, loop=False):
    src = str(src).strip()
    if src.isdigit():
        return LiveCamera(int(src))
    if "://" in src:
        return LiveCamera(src)
    if not os.path.exists(src):
        raise ValueError(f"Video file not found: {src}")
    return VideoFile(src, loop)


def fit_to_tile(frame):
    """Resize without changing the aspect ratio. Returns (tile, scale, pad_x, pad_y)."""
    h, w = frame.shape[:2]
    scale = min(TILE_W / w, TILE_H / h)
    new_w, new_h = round(w * scale), round(h * scale)
    pad_x, pad_y = (TILE_W - new_w) // 2, (TILE_H - new_h) // 2
    tile = np.zeros((TILE_H, TILE_W, 3), dtype=np.uint8)
    tile[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = cv2.resize(frame, (new_w, new_h))
    return tile, scale, pad_x, pad_y


def tile_origin(cam_index):
    return (cam_index % 2) * TILE_W, (cam_index // 2) * TILE_H


def compose(frames):
    """Build the mosaic. A camera keeps its own tile even when another is offline.

    Returns (mosaic, transforms); transforms[i] = (scale, offset_x, offset_y),
    or None when camera i has no frame.
    """
    cols = 1 if len(frames) == 1 else 2
    rows = (len(frames) + cols - 1) // cols
    mosaic = np.zeros((rows * TILE_H, cols * TILE_W, 3), dtype=np.uint8)
    transforms = []
    for i, frame in enumerate(frames):
        ox, oy = tile_origin(i)
        if frame is None:
            cv2.putText(mosaic, f"CAM {i + 1} OFFLINE", (ox + 330, oy + TILE_H // 2),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2, cv2.LINE_AA)
            transforms.append(None)
            continue
        tile, scale, px, py = fit_to_tile(frame)
        mosaic[oy:oy + TILE_H, ox:ox + TILE_W] = tile
        transforms.append((scale, ox + px, oy + py))
    return mosaic, transforms


def to_mosaic(box, transform):
    scale, ox, oy = transform
    x1, y1, x2, y2 = box[:4]
    return [round(x1 * scale + ox), round(y1 * scale + oy),
            round(x2 * scale + ox), round(y2 * scale + oy), round(box[4], 3)]
