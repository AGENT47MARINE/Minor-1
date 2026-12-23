"""Does a body-pose model trained on lab videos work in a real shop?

    python training/test_real_shop.py CLIPS_FOLDER POSELIFT_FOLDER

Trains the Review 2 pose model on every MNNIT video, then scores each frame of
PoseLift's test videos. Nothing from PoseLift is used for training. A frame's
score is the highest among the people in it, as in the PoseLift paper.
"""
import json
import os
import sys

import numpy as np
import torch

from mnnit import videos
from poselift import load
from train_review2 import DEVICE, OUT, WINDOW, Bank, auc, pose_numbers, window_labels

FRAMES_PER_SECOND, EVERY = 15, 3  # PoseLift is 15 per second; our model expects 5


def person_tracks(frames):
    tracks = {}
    for t, people in frames.items():
        for person, (box, points) in (people or {}).items():
            box, points = np.asarray(box, np.float32), np.asarray(points, np.float32)
            size = np.maximum(box[2:] - box[:2], 1)
            pose = np.stack([(points[:, 1] - box[0]) / size[0], (points[:, 0] - box[1]) / size[1], points[:, 2]], 1)
            tracks.setdefault(person, {})[int(t)] = pose
    return tracks


@torch.no_grad()
def frame_scores(nets, frames, length):
    best = np.full(length, np.nan)
    for poses in person_tracks(frames).values():
        times = np.array(sorted(poses))
        numbers = pose_numbers(np.stack([poses[t] for t in times]))
        offsets = (np.arange(WINDOW) - WINDOW // 2) * EVERY
        nearest = np.abs(times[None, None] - np.clip(times[:, None] + offsets, times[0], times[-1])[..., None]).argmin(-1)
        x = torch.from_numpy(numbers[nearest]).to(DEVICE)
        scores = torch.stack([n(x) for n in nets]).mean(0).cpu().numpy()
        for t, s in zip(times, scores):
            if t < length:
                best[t] = np.fmax(best[t], s)
    return best


def main(clips, poselift):
    rows, data = videos(), torch.load(os.path.join(clips, "features.pt"), weights_only=True)
    nets = Bank("pose", rows, data, window_labels(rows, data)).fit(rows, None)
    truth, scores = [], []
    for frames, labels in load(poselift, "Test").values():
        s = frame_scores(nets, frames, len(labels))
        seen = ~np.isnan(s)
        truth.append(labels[seen] == 1)
        scores.append(s[seen])
    rng, spread = np.random.default_rng(0), []
    for _ in range(2000):  # resample whole videos, because frames of one video are alike
        pick = rng.integers(len(truth), size=len(truth))
        t = np.concatenate([truth[i] for i in pick])
        if 0 < t.sum() < len(t):
            spread.append(auc(t, np.concatenate([scores[i] for i in pick])))
    t, s = np.concatenate(truth), np.concatenate(scores)
    report = {"videos": len(truth), "frames with a person": len(t), "shoplifting frames": int(t.sum()),
              "frame AUC": auc(t, s), "95% range": np.percentile(spread, [2.5, 97.5]).tolist()}
    print(json.dumps(report, indent=1))
    json.dump(report, open(os.path.join(OUT, "real_shop_pose.json"), "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
