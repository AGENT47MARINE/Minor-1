"""Recognises what a tracked person does, from a few seconds of video.

1. Every 0.2 s the person is cut out of the picture.
2. Every 0.8 s the last 16 cut-outs (3.2 s) go through V-JEPA 2, a video model
   from Meta that already knows hand actions such as "putting something into
   something". It is used unchanged and gives 1024 numbers.
3. Small layers trained by us, one per action, turn those numbers into the chance
   of hiding, eating and throwing. They share step 2, so they add almost no time.

Step 2 takes longer than one frame, so live video runs it in the background.
"""
import logging
import os
import threading
from collections import deque

import cv2
import numpy as np
import torch

logger = logging.getLogger(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = os.path.join(HERE, "action_model.pt")
VIDEO_MODEL = os.environ.get("WATCHR_VIDEO_MODEL") or os.path.join(
    os.path.expanduser("~"), "watchr-data", "models", "vjepa2-ssv2")
CROPS_PER_SECOND = 5
WINDOW = 16        # crops the model looks at: 3.2 seconds
CROP_SIZE = 256
STEP = 4           # a new decision every 4 crops: 0.8 seconds
SMOOTH = 2         # decisions averaged together before raising an alert
# Shown on screen but never reported: "eating" also fires on 41% of normal shopping
# videos, mostly when somebody holds a product up to read it.
EXPERIMENTAL = {"eating"}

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


class ClipEncoder:
    """Frozen V-JEPA 2: a few seconds of cut-outs in, one row of 1024 numbers out."""

    def __init__(self, folder=VIDEO_MODEL, device=None):
        from transformers import VJEPA2ForVideoClassification
        from transformers.utils import logging as hf_logging

        hf_logging.disable_progress_bar()
        self.device = torch.device(device or ("cuda:0" if torch.cuda.is_available() else "cpu"))
        self.dtype = torch.float16 if self.device.type == "cuda" else torch.float32
        self.net = VJEPA2ForVideoClassification.from_pretrained(folder, dtype=self.dtype).to(self.device).eval()
        if self.device.type == "cuda":
            # Wait after every layer (about 20 ms), so person tracking can use the GPU in
            # between. Without this the live picture stops for half a second per decision.
            for layer in self.net.vjepa2.encoder.layer:
                layer.register_forward_hook(lambda *_: torch.cuda.synchronize(self.device))
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.device).view(3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225], device=self.device).view(3, 1, 1)

    @torch.inference_mode()
    def __call__(self, clips):  # (clips, 16, 256, 256, 3), blue-green-red
        x = torch.from_numpy(np.ascontiguousarray(clips[..., ::-1])).to(self.device)
        x = (x.permute(0, 1, 4, 2, 3).float() / 255 - self.mean) / self.std
        tokens = self.net.vjepa2(pixel_values_videos=x.to(self.dtype), skip_predictor=True).last_hidden_state
        return self.net.pooler(tokens)


class ActionModel:
    """Cut-outs in, one score per action out. Above 0 means the action is happening."""

    def __init__(self, weights=WEIGHTS, device=None):
        self.encoder = ClipEncoder(device=device)
        self.layers = torch.load(weights, map_location=self.encoder.device, weights_only=True)

    def __call__(self, crops):
        x = self.encoder(np.stack(crops)[None]).float()[0]
        return {action: float((x - m["mean"]) / m["std"] @ m["w"] + m["b"] - m["threshold"])
                for action, m in self.layers.items()}


def save_layers(layers, path=WEIGHTS):
    """Add or replace trained layers, keeping those of the other actions."""
    saved = torch.load(path, map_location="cpu", weights_only=True) if os.path.exists(path) else {}
    saved.update({a: {k: v.detach().cpu().clone() for k, v in m.items()} for a, m in layers.items()})
    torch.save(saved, path)


def load_recogniser(device=None, background=False):
    """Return an ActionRecogniser, or None (with the reason in the log) if it cannot run."""
    if not os.path.exists(os.path.join(VIDEO_MODEL, "model.safetensors")):
        logger.warning("Action detection is off: run ai-engine\\get_video_model.py once to download its model.")
        return None
    if not (torch.cuda.is_available() if device is None else str(device).startswith(("cuda", "0"))):
        logger.warning("Action detection is off: it needs an NVIDIA GPU.")
        return None
    return ActionRecogniser(ActionModel(), background)


class ActionRecogniser:
    """Follows several people at once and scores each one's last few seconds."""

    THRESHOLD = 0.5
    REPEAT_AFTER = 10.0  # seconds before the same person can be reported again

    def __init__(self, model, background=False):
        self.model, self.people = model, {}
        self.waiting, self.wake = {}, threading.Condition()
        self.background = background
        if background:
            threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        while True:
            with self.wake:
                while not self.waiting:
                    self.wake.wait()
                key = next(iter(self.waiting))  # whoever has waited longest
                person, crops = self.waiting.pop(key)
            try:
                self._judge(person, crops)
            except Exception:
                logger.exception("Action detection failed on one clip")

    def _judge(self, person, crops):
        person["scores"].append(self.model(crops))
        if len(person["scores"]) == SMOOTH:
            person["chances"] = {
                action: round(float(1 / (1 + np.exp(-np.mean([s[action] for s in person["scores"]])))), 2)
                for action in person["scores"][0]}

    def update(self, objects, now):
        """objects: {person: (frame, box)} in the frame's own pixels.

        Returns ({person: {action: chance}, or None while still watching},
                 [(person, action) to report now]).
        """
        self.people = {k: p for k, p in self.people.items() if now - p["seen"] <= 1.0}
        for key, (frame, box) in objects.items():
            if not can_judge(frame, box):
                continue
            p = self.people.setdefault(key, {
                "next": now, "count": 0, "crops": deque(maxlen=WINDOW),
                "scores": deque(maxlen=SMOOTH), "chances": None, "reported": {}})
            p["seen"] = now
            if now < p["next"] - 1e-6:
                continue
            p["next"] = max(p["next"] + 1 / CROPS_PER_SECOND, now)
            p["crops"].append(crop_person(frame, box))
            p["count"] += 1
            if len(p["crops"]) < WINDOW or (p["count"] - WINDOW) % STEP:
                continue
            if self.background:
                with self.wake:  # a newer clip replaces one that is still waiting
                    self.waiting[key] = (p, list(p["crops"]))
                    self.wake.notify()
            else:
                self._judge(p, list(p["crops"]))
        alerts = []
        for key in objects:
            p = self.people.get(key)
            for action, chance in ((p and p["chances"]) or {}).items():
                last = p["reported"].get(action)
                if chance >= self.THRESHOLD and action not in EXPERIMENTAL and (
                        last is None or now - last >= self.REPEAT_AFTER):
                    p["reported"][action] = now
                    alerts.append((key, action))
        return {k: self.people[k]["chances"] if k in self.people else None for k in objects}, alerts
