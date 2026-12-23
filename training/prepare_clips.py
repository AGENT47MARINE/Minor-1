"""Cut the shopper out of every dataset video.

    python training/prepare_clips.py VIDEO_ROOT OUTPUT_FOLDER [part/parts]

VIDEO_ROOT holds one folder per class. For each video this saves person-centred
crops, 5 per second, using the same detector and crop as the live engine.
"""
import glob
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai-engine"))
from action_model import CROPS_PER_SECOND, can_judge, crop_person  # noqa: E402
from tracking import MIN_SHOWN, PERSON_CLASS  # noqa: E402


def shopper_crops(path, detector):
    """Return (crops, share of sampled moments with a shopper)."""
    video = cv2.VideoCapture(path)
    fps = video.get(cv2.CAP_PROP_FPS) or 30.0
    frames, index, due = [], 0, 0.0
    while True:
        ok = video.grab()
        if not ok:
            break
        if index / fps >= due:
            frames.append(video.retrieve()[1])
            due += 1 / CROPS_PER_SECOND
        index += 1
    video.release()
    crops = []
    for start in range(0, len(frames), 16):
        batch = frames[start:start + 16]
        for frame, result in zip(batch, detector.predict(
                batch, classes=[PERSON_CLASS], conf=MIN_SHOWN, imgsz=640, verbose=False)):
            boxes = [b for b in result.boxes.xyxy.tolist() if can_judge(frame, b)]
            if boxes:
                box = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
                crops.append(crop_person(frame, box))
    return np.array(crops, np.uint8), len(crops) / max(len(frames), 1)


def main(root, out, part="0/1"):
    from ultralytics import YOLO

    detector = YOLO(os.path.join(os.path.dirname(__file__), "..", "ai-engine", "yolov8n.pt"))
    os.makedirs(out, exist_ok=True)
    index, parts = map(int, part.split("/"))
    for path in sorted(glob.glob(os.path.join(root, "*", "*.mp4")))[index::parts]:
        name = os.path.splitext(os.path.basename(path))[0]
        crops, share = shopper_crops(path, detector)
        np.savez(os.path.join(out, name + ".npz"), crops=crops, share=share,
                 label=os.path.basename(os.path.dirname(path)))
        print(f"{name}: {len(crops)} crops, shopper visible {share:.0%}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
