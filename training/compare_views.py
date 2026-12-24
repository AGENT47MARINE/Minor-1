"""What should the video model look at to recognise eating and throwing?

    python training/compare_views.py CHARADES_FOLDER [videos]

Compares the whole person with a close-up of the upper body, and two ways of
summing up a clip. Uses training people only, each judged by a layer that never
saw them, so the test people play no part in the choice.

Rule, fixed before the first run: replace the whole-person view only if the
average AUC of the two actions rises by at least 0.02 and the 95% range of the
rise, over people, stays above 0.
"""
import json
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "ai-engine"), HERE]
import action_model as am  # noqa: E402
import train_review3 as t  # noqa: E402
from train_review2 import Linear, auc  # noqa: E402
from tracking import MIN_SHOWN, PERSON_CLASS  # noqa: E402

UPPER = 0.5  # share of the person's height in the close-up
PENALTIES = (1e-1, 1.0, 10.0, 100.0)
VIEWS = {"whole (now)": ["whole"], "upper": ["upper"], "whole + upper": ["whole", "upper"],
         "whole, more detail": ["whole", "whole tokens"],
         "whole + upper, more detail": ["whole", "whole tokens", "upper", "upper tokens"]}


def cut_both(frames, detector):
    """Same person and pictures as train_review3.cut_out, cut out twice."""
    out = []
    for i in range(0, len(frames), 16):
        batch = frames[i:i + 16]
        found = detector.predict([f for _, f in batch], classes=[PERSON_CLASS], conf=MIN_SHOWN, imgsz=640, verbose=False)
        for (time, frame), result in zip(batch, found):
            boxes = [b for b in result.boxes.xyxy.tolist() if b[3] - b[1] >= t.MIN_HEIGHT * frame.shape[0]]
            if boxes:
                x1, y1, x2, y2 = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
                out.append((time, am.crop_person(frame, (x1, y1, x2, y2)),
                            am.crop_person(frame, (x1, y1, x2, y1 + UPPER * (y2 - y1)))))
    return out


@torch.inference_mode()
def encode(net, clip):
    """The 1024 numbers used now, and the average and highest value over the clip's patches."""
    x = torch.from_numpy(np.ascontiguousarray(clip[None][..., ::-1])).to(net.device)
    x = (x.permute(0, 1, 4, 2, 3).float() / 255 - net.mean) / net.std
    tokens = net.net.vjepa2(pixel_values_videos=x.to(net.dtype), skip_predictor=True).last_hidden_state
    return net.net.pooler(tokens).float().cpu(), torch.cat([tokens.float().mean(1), tokens.float().amax(1)], 1).cpu()


def build(folder, count):
    from ultralytics import YOLO

    out = os.path.join(folder, "views")
    os.makedirs(out, exist_ok=True)
    rows = [r for r in t.work_order(folder) if r["half"] == "train"][:count]
    todo = [r for r in rows if not os.path.exists(os.path.join(out, r["name"] + ".pt"))]
    detector, net = (YOLO(os.path.join(HERE, "..", "ai-engine", "yolov8n.pt")), am.ClipEncoder()) if todo else (None, None)
    for n, r in enumerate(todo):
        old = torch.load(os.path.join(folder, "features", r["name"] + ".pt"), weights_only=True)
        crops = cut_both(t.sampled(os.path.join(folder, "videos", r["name"] + ".mp4")), detector)
        ends = {round(crops[w[-1]][0], 3): w for w in t.windows(crops)}
        parts = {v: [] for v in ("whole", "whole tokens", "upper", "upper tokens")}
        for end in old["end"].tolist():  # the same windows as the main run
            w = ends[round(end, 3)]
            for k, name in ((1, "whole"), (2, "upper")):
                a, b = encode(net, np.stack([crops[i][k] for i in w]))
                parts[name].append(a)
                parts[name + " tokens"].append(b)
        data = {v: torch.cat(p) if p else torch.zeros(0, 2048 if "tokens" in v else 1024) for v, p in parts.items()}
        if len(old["x"]):
            data["same as main run"] = torch.nn.functional.cosine_similarity(data["whole"], old["x"]).min()
        target = os.path.join(out, r["name"] + ".pt")
        torch.save({**data, "counts": old["counts"]}, target + ".tmp")
        os.replace(target + ".tmp", target)
        print(f"{n + 1}/{len(todo)} {r['name']} {len(old['x'])} windows", flush=True)
    return [{**r, **torch.load(os.path.join(out, r["name"] + ".pt"), weights_only=True)} for r in rows]


def left_out_scores(rows, action, names):
    """Scores for people the layer has not seen; the penalty is chosen on the other people too."""
    x, y, fold = t.training_set([{**r, "x": torch.cat([r[n] for n in names], 1)} for r in rows], action)
    best = None
    for penalty in PENALTIES:
        out = torch.zeros_like(y)
        for f in fold.unique():
            with torch.enable_grad():
                layer = Linear(x[fold != f], y[fold != f], penalty)
            out[fold == f] = layer(x[fold == f]).detach()
        score = auc((y > 0).cpu().numpy(), out.cpu().numpy())
        if best is None or score > best[0]:
            best = score, penalty, out.cpu().numpy()
    return best, (y > 0).cpu().numpy()


def main(folder, count=400):
    rows, report, scores = build(folder, int(count)), {}, {}
    for action, group in enumerate(t.ACTIONS):
        c = torch.cat([r["counts"][:, action] for r in rows]).numpy()
        person = np.repeat([r["person"] for r in rows], [len(r["counts"]) for r in rows])[(c == 0) | (c >= t.MIN_CROPS)]
        for view, names in VIEWS.items():
            (value, penalty, out), truth = left_out_scores(rows, group, names)
            report.setdefault(view, {})[group] = {"AUC": round(value, 3), "penalty": penalty}
            scores[view, group] = out, truth, person
    rng, people = np.random.default_rng(0), sorted({r["person"] for r in rows})
    draws = [rng.choice(people, len(people)) for _ in range(300)]
    where = {g: {p: np.flatnonzero(scores["whole (now)", g][2] == p) for p in people} for g in t.ACTIONS}
    for view in VIEWS:
        rise = []
        for d in draws:
            each = []
            for g in t.ACTIONS:
                i = np.concatenate([where[g][p] for p in d])
                truth = scores[view, g][1][i]
                each.append(auc(truth, scores[view, g][0][i]) - auc(truth, scores["whole (now)", g][0][i]))
            rise.append(np.mean(each))
        report[view]["average AUC"] = round(float(np.mean([report[view][g]["AUC"] for g in t.ACTIONS])), 3)
        report[view]["rise, 95% range"] = [round(float(v), 3) for v in np.percentile(rise, [2.5, 97.5])]
    report["videos"], report["people"] = len(rows), len(people)
    print(json.dumps(report, indent=1))
    os.makedirs(t.OUT, exist_ok=True)
    json.dump(report, open(os.path.join(t.OUT, "views.json"), "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
