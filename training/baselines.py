"""The Review 1 model parts, kept to compare against."""
import os

import numpy as np
import torch
from torch import nn

GRID = 3  # each picture is described on a 3x3 grid, to keep where the hands are


class CropEncoder:
    """Frozen YOLOv8n backbone: pictures in, one row of numbers per picture out."""

    def __init__(self, device=None):
        from ultralytics import YOLO

        weights = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai-engine", "yolov8n.pt")
        self.device = torch.device(device or ("cuda:0" if torch.cuda.is_available() else "cpu"))
        self.net = YOLO(weights).model.model[:10].to(self.device).eval().float()

    @torch.inference_mode()
    def __call__(self, crops):
        x = torch.from_numpy(np.ascontiguousarray(crops[..., ::-1])).to(self.device)
        x = self.net(x.permute(0, 3, 1, 2).float() / 255)
        return nn.functional.adaptive_avg_pool2d(x, GRID).flatten(1)


class ActionNet(nn.Module):
    """Reads a sequence of descriptions with a GRU. Higher means more like hiding."""

    def __init__(self, inputs, size=64):
        super().__init__()
        self.register_buffer("mean", torch.zeros(inputs))
        self.register_buffer("std", torch.ones(inputs))
        self.project = nn.Sequential(nn.Dropout(0.5), nn.Linear(inputs, size), nn.ReLU())
        self.gru = nn.GRU(size, size, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(0.5), nn.Linear(size, 1))

    def forward(self, x):  # (windows, length, inputs) -> (windows,)
        states, _ = self.gru(self.project((x - self.mean) / self.std))
        return self.head(states.mean(1)).squeeze(-1)
