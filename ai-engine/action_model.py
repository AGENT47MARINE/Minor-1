"""Recognises what a tracked person is doing from a few seconds of video.

1. Every 0.2 s the person is cut out of the picture.
2. The first ten layers of YOLOv8n, unchanged, describe each cut-out as numbers.
3. A small recurrent network (GRU), trained by us, reads the last few seconds
   and gives the chance that the person is hiding an item.
"""
import os
from collections import deque

import cv2
import numpy as np
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = os.path.join(HERE, "action_model.pt")
CROPS_PER_SECOND = 5
WINDOW = 16        # crops the model looks at: 3.2 seconds
CROP_SIZE = 224
GRID = 3           # each crop is described on a 3x3 grid, to keep where the hands are
STEP = 2           # a new decision every 2 crops: 0.4 seconds
SMOOTH = 3         # decisions averaged together before raising an alert

# Only judge people who are close and not cut off at the side of the picture. In the
# MNNIT videos 95% of shoppers fill at least 61% of the height and 99.9% are not cut off.
MIN_HEIGHT = 0.6
SIDE_MARGIN = 0.01


def can_judge(frame, box):
    h, w = frame.shape[:2]
    return (box[3] - box[1] >= MIN_HEIGHT * h
            and box[0] >= SIDE_MARGIN * w and box[2] <= (1 - SIDE_MARGIN) * w)


def crop_person(frame, box):
    """Square cut-out around the person, with room for the arms."""
    x1, y1, x2, y2 = box[:4]
    half = int(max(x2 - x1, y2 - y1) * 0.55)
    cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
    h, w = frame.shape[:2]
    left, top, right, bottom = cx - half, cy - half, cx + half, cy + half
    cut = frame[max(top, 0):min(bottom, h), max(left, 0):min(right, w)]
    cut = cv2.copyMakeBorder(cut, max(-top, 0), max(bottom - h, 0), max(-left, 0),
                             max(right - w, 0), cv2.BORDER_CONSTANT, value=(114, 114, 114))
    return cv2.resize(cut, (CROP_SIZE, CROP_SIZE), interpolation=cv2.INTER_AREA)


class CropEncoder:
    """Frozen YOLOv8n backbone: crops in, one row of numbers per crop out."""

    def __init__(self, device=None):
        from ultralytics import YOLO

        self.device = torch.device(device or ("cuda:0" if torch.cuda.is_available() else "cpu"))
        layers = YOLO(os.path.join(HERE, "yolov8n.pt")).model.model[:10]
        self.net = layers.to(self.device).eval().float()

    @torch.inference_mode()
    def __call__(self, crops):
        x = torch.from_numpy(np.ascontiguousarray(crops[..., ::-1])).to(self.device)
        x = self.net(x.permute(0, 3, 1, 2).float() / 255)
        return nn.functional.adaptive_avg_pool2d(x, GRID).flatten(1)


class ActionNet(nn.Module):
    """Scores a sequence of crop descriptions. Higher means more like hiding."""

    def __init__(self, inputs=256 * GRID * GRID, size=64):
        super().__init__()
        self.register_buffer("mean", torch.zeros(inputs))
        self.register_buffer("std", torch.ones(inputs))
        self.project = nn.Sequential(nn.Dropout(0.5), nn.Linear(inputs, size), nn.ReLU())
        self.gru = nn.GRU(size, size, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(0.5), nn.Linear(size, 1))

    def forward(self, x):  # (windows, WINDOW, inputs) -> (windows,)
        states, _ = self.gru(self.project((x - self.mean) / self.std))
        return self.head(states.mean(1)).squeeze(-1)


class ActionRecogniser:
    """Follows several people at once and scores each one's last few seconds."""

    THRESHOLD = 0.5
    REPEAT_AFTER = 10.0  # seconds before the same person can be reported again

    def __init__(self, weights=WEIGHTS, device=None):
        self.encoder = CropEncoder(device)
        self.nets = []
        for state in torch.load(weights, map_location=self.encoder.device, weights_only=True):
            net = ActionNet().to(self.encoder.device).eval()
            net.load_state_dict(state)
            self.nets.append(net)
        self.people = {}

    @torch.inference_mode()
    def update(self, objects, now):
        """objects: {person: (frame, box)} in the frame's own pixels.

        Returns ({person: chance of hiding, or None while still watching},
                 [people to report now]).
        """
        self.people = {k: p for k, p in self.people.items() if now - p["seen"] <= 1.0}
        due = []
        for key, (frame, box) in objects.items():
            if not can_judge(frame, box):
                continue
            p = self.people.setdefault(key, {
                "next": now, "count": 0, "crops": deque(maxlen=WINDOW),
                "logits": deque(maxlen=SMOOTH), "chance": None, "reported": None})
            p["seen"] = now
            if now >= p["next"] - 1e-6:
                p["next"] = max(p["next"] + 1 / CROPS_PER_SECOND, now)
                due.append((p, crop_person(frame, box)))
        if due:
            for (p, _), row in zip(due, self.encoder(np.stack([c for _, c in due]))):
                p["crops"].append(row)
                p["count"] += 1
                if len(p["crops"]) == WINDOW and (p["count"] - WINDOW) % STEP == 0:
                    window = torch.stack(list(p["crops"]))[None]
                    p["logits"].append(torch.cat([net(window) for net in self.nets]))
                    if len(p["logits"]) == SMOOTH:
                        mean = torch.stack(list(p["logits"])).mean(0)
                        p["chance"] = round(torch.sigmoid(mean).mean().item(), 2)
        alerts = []
        for key in objects:
            p = self.people.get(key)
            if p and p["chance"] is not None and p["chance"] >= self.THRESHOLD and (
                    p["reported"] is None or now - p["reported"] >= self.REPEAT_AFTER):
                p["reported"] = now
                alerts.append(key)
        return {k: self.people[k]["chance"] if k in self.people else None for k in objects}, alerts
