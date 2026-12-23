"""Cut the shopper out of every video we use and find their body pose.

    python training/prepare_clips.py VIDEO_ROOT OUTPUT_FOLDER POSE_MODEL [part/parts]

VIDEO_ROOT holds one folder per class. For each video this saves, 5 times per
second: a 256x256 picture around the shopper, using the same detector and
cut-out as the live engine, and 17 body points (x, y, confidence) measured
from the shopper's box (0 to 1 across it).
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai-engine"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from action_model import CROPS_PER_SECOND, can_judge, crop_person  # noqa: E402
from mnnit import videos  # noqa: E402
from tracking import MIN_SHOWN, PERSON_CLASS  # noqa: E402

SIZE = 256


def sampled_frames(path):
    video = cv2.VideoCapture(path)
    fps = video.get(cv2.CAP_PROP_FPS) or 30.0
    frames, index, due = [], 0, 0.0
    while video.grab():
        if index / fps >= due:
            frames.append(video.retrieve()[1])
            due += 1 / CROPS_PER_SECOND
        index += 1
    video.release()
    return frames


def overlap(box, others):
    x1, y1 = np.maximum(box[:2], others[:, :2]).T
    x2, y2 = np.minimum(box[2:], others[:, 2:]).T
    inside = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda b: (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])  # noqa: E731
    return inside / (area(np.asarray(box)) + area(others) - inside)


def shopper(path, detector, pose_model):
    crops, poses = [], []
    frames = sampled_frames(path)
    for start in range(0, len(frames), 16):
        batch = frames[start:start + 16]
        found = detector.predict(batch, classes=[PERSON_CLASS], conf=MIN_SHOWN, imgsz=640, verbose=False)
        bodies = pose_model.predict(batch, conf=0.1, imgsz=640, verbose=False)
        for frame, result, body in zip(batch, found, bodies):
            boxes = [b for b in result.boxes.xyxy.tolist() if can_judge(frame, b)]
            if not boxes:
                continue
            box = np.array(max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])))
            crops.append(crop_person(frame, box, SIZE))
            pose = np.zeros((17, 3), np.float32)
            others = body.boxes.xyxy.cpu().numpy()
            if len(others) and overlap(box, others).max() > 0.5:
                pose = body.keypoints.data[int(overlap(box, others).argmax())].cpu().numpy().copy()
                pose[:, :2] = (pose[:, :2] - box[:2]) / (box[2:] - box[:2])
            poses.append(pose)
    return np.array(crops, np.uint8), np.array(poses, np.float32)


def main(root, out, pose_weights, part="0/1"):
    from ultralytics import YOLO

    detector = YOLO(os.path.join(os.path.dirname(__file__), "..", "ai-engine", "yolov8n.pt"))
    pose_model = YOLO(pose_weights)
    os.makedirs(out, exist_ok=True)
    index, parts = map(int, part.split("/"))
    for name, *_ in videos()[index::parts]:
        path = os.path.join(root, name.split(" ")[0], name + ".mp4")
        crops, poses = shopper(path, detector, pose_model)
        np.savez(os.path.join(out, name + ".npz"), crops=crops, poses=poses)
        print(f"{name}: {len(crops)} moments, body found in {(poses[..., 2].max(1) > 0).mean():.0%}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
