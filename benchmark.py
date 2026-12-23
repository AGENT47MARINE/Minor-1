"""Measures how long the engine takes per frame on this computer.

    python benchmark.py                 real photo, automatic device
    python benchmark.py --device cpu
    python benchmark.py --video shop.mp4
"""
import argparse
import os
import platform
import sys
import time

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "ai-engine"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--device")
    p.add_argument("--video")
    p.add_argument("--frames", type=int, default=100)
    args = p.parse_args()

    import torch
    from pipeline import Pipeline
    from ultralytics.utils import ASSETS

    pipe = Pipeline(1, device=args.device, live=True)
    cap = cv2.VideoCapture(args.video) if args.video else None
    photo = cv2.imread(str(ASSETS / "bus.jpg"))
    times, people, warmup = [], 0, 10
    for i in range(args.frames + warmup):
        if cap:
            ok, frame = cap.read()
            if not ok:
                break
        else:
            frame = np.roll(photo, 4 * i, axis=1)
        start = time.perf_counter()
        people = max(people, pipe.process([frame], i / 30)["people_count"])
        times.append(1000 * (time.perf_counter() - start))
    times = times[warmup:]  # the first frames include start-up work
    if not times:
        raise SystemExit("Not enough frames to measure.")

    device = pipe.trackers[0].model.predictor.device
    name = torch.cuda.get_device_name(0) if device.type == "cuda" else platform.processor()
    print(f"\nDevice:          {device} ({name})")
    print(f"Input:           {args.video or 'sample photo, shifted each frame'}")
    print(f"Frames measured: {len(times)}, up to {people} people")
    print("Time per frame for detection, tracking, zones, fire cues and drawing:")
    print(f"  average {np.mean(times):.1f} ms   95th percentile {np.percentile(times, 95):.1f} ms")


if __name__ == "__main__":
    main()
