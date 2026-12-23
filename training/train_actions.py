"""Train and test the normal-vs-hiding model.

    python training/train_actions.py CROPS_FOLDER

Testing leaves out one group of people at a time, so every score comes from
people the model has never seen. The dataset only says whether a video contains
hiding, not when, so a video's score is its highest score over time.
"""
import json
import os
import sys

import numpy as np
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ai-engine"))
from action_model import SMOOTH, STEP, WEIGHTS, WINDOW, ActionNet, CropEncoder  # noqa: E402
from mnnit import videos  # noqa: E402

EPOCHS, BATCH, SEEDS = 40, 16, 3
DEMO_PEOPLE = ("red shirt", "navy shirts")  # not used to train the saved model, so demos are fair
THRESHOLD = 0.5


def load(folder):
    cache = os.path.join(folder, "features.pt")
    if os.path.exists(cache):
        return torch.load(cache, weights_only=True)
    encoder, data = CropEncoder(), {}
    for name, *_ in videos():
        crops = np.load(os.path.join(folder, name + ".npz"))["crops"]
        data[name] = [torch.cat([encoder(c[i:i + 64]) for i in range(0, len(c), 64)]).cpu()
                      for c in (crops, crops[:, :, ::-1])]  # as filmed, and mirrored
    torch.save(data, cache)
    return data


def windows(x):
    if len(x) < WINDOW:
        x = torch.cat([x[:1].expand(WINDOW - len(x), -1), x])
    return x.unfold(0, WINDOW, STEP).transpose(1, 2)


def video_logits(net, videos_):
    """Highest smoothed window score per video, the same rule the live engine uses."""
    parts = [windows(x) for x in videos_]
    scores = net(torch.cat(parts)).split([len(p) for p in parts])
    return torch.stack([s.unfold(0, min(SMOOTH, len(s)), 1).mean(1).max() for s in scores])


def train(rows, data, seed, device):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = ActionNet().to(device)
    stacked = torch.cat([data[r[0]][0] for r in rows])
    net.mean.copy_(stacked.mean(0))
    net.std.copy_(stacked.std(0) + 1e-3)
    hiding = sum(r[1] for r in rows)
    loss_fn = nn.BCEWithLogitsLoss(
        pos_weight=torch.tensor((len(rows) - hiding) / hiding, device=device))
    optimiser = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-2)
    for _ in range(EPOCHS):
        order = rng.permutation(len(rows))
        for start in range(0, len(order), BATCH):
            batch = [rows[i] for i in order[start:start + BATCH]]
            logits = video_logits(net, [data[r[0]][rng.integers(2)] for r in batch])
            target = torch.tensor([float(r[1]) for r in batch], device=device)
            loss = loss_fn(logits, target)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
    return net.eval()


@torch.inference_mode()
def predict(nets, rows, data):
    clips = [data[r[0]][0] for r in rows]
    return torch.stack([torch.sigmoid(video_logits(n, clips)) for n in nets]).mean(0).cpu().numpy()


def measure(truth, scores, threshold=THRESHOLD):
    truth, scores = np.asarray(truth, bool), np.asarray(scores, float)
    alarm = scores >= threshold
    pos, neg = scores[truth], scores[~truth]
    auc = ((pos[:, None] > neg).mean() + 0.5 * (pos[:, None] == neg).mean()) if len(pos) and len(neg) else None
    tp, fp = int((alarm & truth).sum()), int((alarm & ~truth).sum())
    return {"videos": len(truth), "hiding": int(truth.sum()), "normal": int((~truth).sum()),
            "found": tp, "missed": int(truth.sum()) - tp, "false_alarms": fp,
            "accuracy": float((alarm == truth).mean()),
            "recall": tp / max(int(truth.sum()), 1), "precision": tp / max(tp + fp, 1),
            "false_alarm_rate": fp / max(int((~truth).sum()), 1), "auc": auc}


def cross_validate(rows, folds, data, device):
    scores = np.zeros(len(rows))
    for fold in sorted(set(folds)):
        test = [i for i, f in enumerate(folds) if f == fold]
        rest = [rows[i] for i, f in enumerate(folds) if f != fold]
        nets = [train(rest, data, s, device) for s in range(SEEDS)]
        scores[test] = predict(nets, [rows[i] for i in test], data)
        print(f"  tested on {fold}: {len(test)} videos", flush=True)
    return scores


def main(folder, mode="all"):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = videos()
    data = {k: [x.to(device) for x in v] for k, v in load(folder).items()}
    truth = np.array([r[1] for r in rows])
    out = os.path.join(HERE, "..", "results", "review1")
    os.makedirs(out, exist_ok=True)

    if mode in ("all", "people"):
        scores = cross_validate(rows, [r[2] for r in rows], data, device)
        bag = np.array([r[3] for r in rows])
        report = {
            "unseen people": measure(truth, scores),
            "bag rule (bag visible = hiding)": measure(truth, bag),
            "always says hiding": measure(truth, np.ones(len(rows))),
            "hiding in a bag, recall": float((scores[truth & bag] >= THRESHOLD).mean()),
            "hiding in clothes, recall": float((scores[truth & ~bag] >= THRESHOLD).mean()),
            "normal with a bag, false alarm rate": float((scores[~truth & bag] >= THRESHOLD).mean()),
            "normal without a bag, false alarm rate": float((scores[~truth & ~bag] >= THRESHOLD).mean()),
            "no-bag videos only, AUC": measure(truth[~bag], scores[~bag])["auc"],
            "per group": {g: measure(truth[m], scores[m]) for g in dict.fromkeys(r[2] for r in rows)
                          for m in [np.array([r[2] == g for r in rows])]},
            "videos": [{"name": r[0], "hiding": bool(r[1]), "people": r[2], "bag": bool(r[3]),
                        "score": round(float(s), 3)} for r, s in zip(rows, scores)],
        }
        json.dump(report, open(os.path.join(out, "metrics.json"), "w"), indent=1)
        print(json.dumps({k: v for k, v in report.items() if k != "videos"}, indent=1))
    if mode in ("all", "random"):
        folds = np.random.default_rng(0).permutation(len(rows)) % 8
        report = measure(truth, cross_validate(rows, folds.tolist(), data, device))
        json.dump(report, open(os.path.join(out, "metrics_random_split.json"), "w"), indent=1)
        print("same people in training and test:", json.dumps(report))
    if mode in ("all", "save"):
        rest = [r for r in rows if r[2] not in DEMO_PEOPLE]
        nets = [train(rest, data, s, device) for s in range(SEEDS)]
        torch.save([net.state_dict() for net in nets], WEIGHTS)
        demo = [r for r in rows if r[2] in DEMO_PEOPLE]
        for r, s in zip(demo, predict(nets, demo, data)):
            print(f"{r[0]}: hiding={r[1]} score={s:.2f}")
        print("saved", WEIGHTS)


if __name__ == "__main__":
    main(*sys.argv[1:3])
