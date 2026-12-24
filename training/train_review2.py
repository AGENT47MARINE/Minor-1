"""Review 2: compare three ways of describing a person, on people never seen in training.

    python training/train_review2.py CLIPS_FOLDER ACTION_MODEL_FOLDER features|video|pose|yolo|random|save

  yolo   Review 1's picture description + GRU
  pose   17 body points + GRU
  video  V-JEPA 2, pretrained on hand-and-object actions, frozen + a linear layer

All three get the same videos, the same hiding times and the same tests. One
group of people is left out at a time ("random" mixes them, to show how
misleading that is). The alarm threshold, and the strength
of the penalty on the linear layer, are chosen inside the training people only.
"""
import json
import os
import sys

import numpy as np
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ai-engine"))
sys.path.insert(0, HERE)
import action_model as am  # noqa: E402
from baselines import ActionNet, CropEncoder  # noqa: E402
from mnnit import hiding_times, videos  # noqa: E402

STEP, WINDOW, SMOOTH = am.STEP, am.WINDOW, am.SMOOTH
MIN_HIDING = 4            # crops of hiding (0.8 s) a window needs to count as hiding
PENALTIES = (1e-3, 1e-2, 1e-1, 1.0)
EPOCHS, SEEDS = 15, 3     # for the two GRU models
OUT = os.path.join(HERE, "..", "results", "review2")
DEMO_PEOPLE = ("red shirt", "navy shirts")  # not used to train the saved model, so demos are fair
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MIRROR = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]  # swap left and right joints


def starts(n):
    return list(range(0, max(n - WINDOW, 0) + 1, STEP))


def window(x, start):
    part = x[start:start + WINDOW]
    return part if len(part) == WINDOW else np.concatenate([np.repeat(part[:1], WINDOW - len(part), 0), part])


def pose_numbers(poses):
    """Body points around the box centre; points the pose model is unsure of become 0."""
    seen = poses[..., 2:] >= 0.3
    return np.concatenate([np.where(seen, poses[..., :2] - 0.5, 0), seen], -1).reshape(len(poses), -1).astype(np.float32)


def build_features(folder, model_folder):
    """Save, per video: [as filmed, mirrored] features for each of the three models.

    Takes about 35 minutes on our laptop. Finished videos are kept, so it can be stopped.
    """
    parts = os.path.join(folder, "features")
    os.makedirs(parts, exist_ok=True)
    video_net, picture_net = am.ClipEncoder(model_folder), CropEncoder()
    data = {"yolo": {}, "pose": {}, "video": {}}
    for n, (name, *_) in enumerate(videos()):
        path = os.path.join(parts, name + ".pt")
        if not os.path.exists(path):
            saved = np.load(os.path.join(folder, name + ".npz"))
            crops, poses = saved["crops"], saved["poses"]
            flipped = poses[:, MIRROR].copy()
            flipped[..., 0] = np.where(flipped[..., 2] > 0, 1 - flipped[..., 0], 0)
            row = {key: [] for key in data}
            for c, p in ((crops, poses), (crops[:, :, ::-1], flipped)):
                row["yolo"].append(torch.cat([picture_net(c[i:i + 64]) for i in range(0, len(c), 64)]).cpu())
                row["pose"].append(torch.from_numpy(pose_numbers(p)))
                clips = [window(c, s) for s in starts(len(c))]
                row["video"].append(torch.cat([video_net(clip[None]) for clip in clips]).float().cpu())
            torch.save(row, path + ".tmp")
            os.replace(path + ".tmp", path)
        for key, value in torch.load(path, weights_only=True).items():
            data[key][name] = value
        print(n + 1, name, flush=True)
    torch.save(data, os.path.join(folder, "features.pt"))


def window_labels(rows, data):
    """1 = hiding in the window, 0 = none, -1 = too little to say."""
    times, labels = hiding_times(), {}
    for name, hiding, *_ in rows:
        n = len(data["pose"][name][0])
        marked = np.zeros(max(n, WINDOW), bool)
        for a, b in times.get(name, []):
            marked[a:b + 1] = True
        seen = np.array([marked[s:s + WINDOW].sum() for s in starts(n)])
        labels[name] = np.where(seen >= MIN_HIDING, 1, np.where(seen == 0, 0, -1))
    return labels


class Linear(nn.Module):
    """One weight per number: the smallest model that can be trained."""

    def __init__(self, x, y, penalty):
        super().__init__()
        self.mean, self.std = x.mean(0), x.std(0) + 1e-3
        self.w = nn.Parameter(torch.zeros(x.shape[1], device=x.device))
        self.b = nn.Parameter(torch.zeros((), device=x.device))
        weight = torch.where(y > 0, 0.5 / y.mean(), 0.5 / (1 - y.mean()))
        x = (x - self.mean) / self.std
        opt = torch.optim.LBFGS([self.w, self.b], max_iter=200, line_search_fn="strong_wolfe")

        def closure():
            opt.zero_grad()
            loss = (nn.functional.binary_cross_entropy_with_logits(x @ self.w + self.b, y, reduction="none")
                    * weight).mean() + penalty * self.w.square().sum() / 2
            loss.backward()
            return loss
        opt.step(closure)

    def forward(self, x):
        return (x - self.mean) / self.std @ self.w + self.b


def train_gru(x, y, seed):
    torch.manual_seed(seed)
    net = ActionNet(x.shape[-1]).to(x.device)
    net.mean.copy_(x.mean((0, 1)))
    net.std.copy_(x.std((0, 1)) + 1e-3)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=(1 - y.mean()) / y.mean())
    opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-2)
    for _ in range(EPOCHS):
        for i in torch.randperm(len(x), device=x.device).split(64):
            loss = loss_fn(net(x[i]), y[i])
            opt.zero_grad()
            loss.backward()
            opt.step()
    return net.eval()


class Bank:
    """All windows of one kind of feature, ready on the GPU."""

    def __init__(self, kind, rows, data, labels):
        self.kind, self.x, self.y = kind, {}, {}
        for r in rows:
            views = data[kind][r[0]]
            if kind != "video":
                views = [torch.stack([torch.from_numpy(window(v.numpy(), s)) for s in starts(len(v))]) for v in views]
            self.x[r[0]] = [v.to(DEVICE) for v in views]
            self.y[r[0]] = torch.from_numpy(labels[r[0]]).to(DEVICE)

    def fit(self, rows, penalty, seeds=SEEDS):
        x = torch.cat([v for r in rows for v in self.x[r[0]]])
        y = torch.cat([self.y[r[0]] for r in rows for _ in (0, 1)])
        x, y = x[y >= 0], y[y >= 0].float()
        return [Linear(x, y, penalty)] if self.kind == "video" else [train_gru(x, y, s) for s in range(seeds)]

    @torch.no_grad()
    def timeline(self, nets, row):
        return torch.stack([n(self.x[row[0]][0]) for n in nets]).mean(0)

    def score(self, nets, rows):
        """Highest smoothed window score per video, the same rule the live engine uses."""
        out = []
        for r in rows:
            t = self.timeline(nets, r)
            out.append(t.unfold(0, min(SMOOTH, len(t)), 1).mean(1).max().item())
        return np.array(out)


def auc(truth, scores):
    pos, neg = scores[truth], scores[~truth]
    return float((pos[:, None] > neg).mean() + 0.5 * (pos[:, None] == neg).mean())


def best_threshold(truth, scores):
    """The cut that gets most videos right; the middle one when several tie."""
    s = np.sort(scores)
    cuts = np.concatenate([[s[0] - 1], (s[1:] + s[:-1]) / 2, [s[-1] + 1]])
    right = np.array([((scores >= c) == truth).mean() for c in cuts])
    best = np.flatnonzero(right == right.max())
    return float(cuts[best[len(best) // 2]])


def left_out_scores(bank, rows, folds, penalty, seeds):
    scores = np.zeros(len(rows))
    for fold in sorted(set(folds)):
        test = [i for i, f in enumerate(folds) if f == fold]
        nets = bank.fit([r for r, f in zip(rows, folds) if f != fold], penalty, seeds)
        scores[test] = bank.score(nets, [rows[i] for i in test])
    return scores


def choose(bank, rows, folds):
    """Pick the penalty and the threshold using only these (training) people."""
    truth, best = np.array([r[1] for r in rows]), None
    for penalty in PENALTIES if bank.kind == "video" else (None,):
        scores = left_out_scores(bank, rows, folds, penalty, 1)
        if best is None or auc(truth, scores) > best[0]:
            best = (auc(truth, scores), penalty, best_threshold(truth, scores))
    return best[1:]


def evaluate(bank, rows, folds):
    scores, cuts, times = np.zeros(len(rows)), np.zeros(len(rows)), {}
    for fold in sorted(set(folds)):
        test = [i for i, f in enumerate(folds) if f == fold]
        rest = [i for i, f in enumerate(folds) if f != fold]
        penalty, cut = choose(bank, [rows[i] for i in rest], [folds[i] for i in rest])
        nets = bank.fit([rows[i] for i in rest], penalty)
        scores[test], cuts[test] = bank.score(nets, [rows[i] for i in test]), cut
        for i in test:
            times[rows[i][0]] = bank.timeline(nets, rows[i]).cpu().numpy()
    return scores, cuts, times


def measure(truth, alarm, scores=None):
    tp, fp = int((alarm & truth).sum()), int((alarm & ~truth).sum())
    return {"videos": len(truth), "right": int((alarm == truth).sum()), "accuracy": float((alarm == truth).mean()),
            "found": tp, "hiding": int(truth.sum()), "recall": tp / max(int(truth.sum()), 1),
            "false_alarms": fp, "normal": int((~truth).sum()), "false_alarm_rate": fp / max(int((~truth).sum()), 1),
            "precision": tp / max(tp + fp, 1), "auc": auc(truth, scores) if scores is not None and 0 < truth.sum() < len(truth) else None}


def full_report(rows, scores, cuts, times, labels):
    truth, bag = np.array([r[1] for r in rows]), np.array([r[3] for r in rows])
    groups, margin = np.array([r[2] for r in rows]), scores - cuts
    alarm = margin >= 0
    when_t = np.concatenate([labels[r[0]] for r in rows if r[1]])
    when_s = np.concatenate([times[r[0]] for r in rows if r[1]])
    return {
        "all": measure(truth, alarm, scores),
        "hiding in a bag, recall": float(alarm[truth & bag].mean()),
        "hiding in clothes, recall": float(alarm[truth & ~bag].mean()),
        "normal with a bag, false alarm rate": float(alarm[~truth & bag].mean()),
        "no bag visible": measure(truth[~bag], alarm[~bag], scores[~bag]),
        "when: AUC inside hiding videos": auc(when_t[when_t >= 0] == 1, when_s[when_t >= 0]),
        "per group": {g: measure(truth[groups == g], alarm[groups == g], scores[groups == g]) for g in dict.fromkeys(groups)},
        "videos": [{"name": r[0], "hiding": r[1], "bag": r[3], "margin": round(float(m), 3)} for r, m in zip(rows, margin)],
    }


def main(folder, model_folder, mode="video"):
    os.makedirs(OUT, exist_ok=True)
    if mode == "features":
        return build_features(folder, model_folder)
    rows, data = videos(), torch.load(os.path.join(folder, "features.pt"), weights_only=True)
    labels = window_labels(rows, data)
    people = [r[2] for r in rows]
    if mode == "random":
        people = (np.random.default_rng(0).permutation(len(rows)) % 8).tolist()
    if mode in ("video", "pose", "yolo", "random"):
        bank = Bank("video" if mode == "random" else mode, rows, data, labels)
        report = full_report(rows, *evaluate(bank, rows, people), labels)
        print(mode, json.dumps({k: v for k, v in report.items() if k not in ("videos", "per group")}, indent=1))
        json.dump(report, open(os.path.join(OUT, mode + ".json"), "w"), indent=1)
    if mode == "save":
        rest = [r for r in rows if r[2] not in DEMO_PEOPLE]
        bank = Bank("video", rows, data, labels)
        penalty, cut = choose(bank, rest, [r[2] for r in rest])
        layer = bank.fit(rest, penalty)[0]
        am.save_layers({"hiding": {"mean": layer.mean, "std": layer.std, "w": layer.w, "b": layer.b,
                                   "threshold": torch.tensor(cut)}})
        print("saved", am.WEIGHTS, "penalty", penalty, "threshold", round(cut, 2))


if __name__ == "__main__":
    main(*sys.argv[1:4])
