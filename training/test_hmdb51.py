"""Do the Charades-trained layers also work on another dataset?

    python training/test_hmdb51.py HMDB51_CLIPS_FOLDER CHARADES_FOLDER

HMDB51 has short clips from films and the web, one folder per action. Nothing
from it is used for training. "chew" is left out because it is so close to eating.
"""
import json
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "ai-engine"), HERE]
import action_model as am  # noqa: E402
from train_review3 import ACTIONS, DEVICE, OUT, choose_penalty, cut_out, load, sampled, training_set, windows  # noqa: E402
from train_review2 import Linear, auc  # noqa: E402

FOLDERS = {"eating": "eat", "throwing": "throw"}
OTHERS = ("drink", "smoke", "pick", "pour", "brush_hair", "talk", "walk", "stand", "sit", "turn", "wave", "shake_hands")
PER_FOLDER = 60


def clips(folder):
    rng, out = np.random.default_rng(0), []
    for name in (*FOLDERS.values(), *OTHERS):
        files = sorted(f for f in os.listdir(os.path.join(folder, name)) if f.lower().endswith((".avi", ".mp4")))
        out += [(name, files[i]) for i in rng.permutation(len(files))[:PER_FOLDER]]
    return out


def features(folder, cache):
    from ultralytics import YOLO

    detector, video_net, done = None, None, torch.load(cache, weights_only=True) if os.path.exists(cache) else {}
    for n, (name, file) in enumerate(clips(folder)):
        if file in done:
            continue
        if detector is None:
            detector, video_net = YOLO(os.path.join(HERE, "..", "ai-engine", "yolov8n.pt")), am.ClipEncoder()
        crops = cut_out(sampled(os.path.join(folder, name, file)), detector)
        index = windows(crops)
        if crops and not index:  # shorter than 3.2 seconds: hold the first picture
            index = [[0] * (am.WINDOW - len(crops)) + list(range(len(crops)))] if len(crops) < am.WINDOW else []
        x = [video_net(np.stack([crops[i][1] for i in w])[None]).float().cpu() for w in index]
        done[file] = torch.cat(x) if x else torch.zeros(0, 1024)
        if n % 50 == 0:
            print(n, name, flush=True)
            torch.save(done, cache)
    torch.save(done, cache)
    return done


def main(folder, charades):
    data, rows, train = features(folder, os.path.join(os.path.dirname(folder), "features.pt")), clips(folder), load(charades, "train")
    seen = [r for r in rows if len(data[r[1]])]
    names, report = np.array([r[0] for r in seen]), {"clips": len(rows), "clips with a person in view": len(seen)}
    for action in ACTIONS:
        x, y, fold = training_set(train, action)
        layer = Linear(x, y, choose_penalty(x, y, fold)[0])
        score = np.array([layer(data[r[1]].to(DEVICE)).max().item() for r in seen])
        truth = names == FOLDERS[action]
        report[action] = {
            "clips": int(truth.sum()), "AUC against all other actions": auc(truth, score),
            "AUC against each action": {n: round(auc(truth[(names == n) | truth], score[(names == n) | truth]), 3)
                                        for n in dict.fromkeys(names) if n != FOLDERS[action]}}
    print(json.dumps(report, indent=1))
    os.makedirs(OUT, exist_ok=True)
    json.dump(report, open(os.path.join(OUT, "hmdb51.json"), "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
