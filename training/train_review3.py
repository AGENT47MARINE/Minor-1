"""Review 3: recognise eating and throwing, tested on people never seen in training.

    python training/train_review3.py CHARADES_FOLDER features     turn the videos into numbers (hours)
    python training/train_review3.py CHARADES_FOLDER test         train on one half, test on the other
    python training/train_review3.py CHARADES_FOLDER save         save the two layers the engine uses
    python training/train_review3.py CHARADES_FOLDER table REVIEW2_CLIPS_FOLDER
                                          which alerts each kind of video raises, over both datasets

Works like Review 2: V-JEPA 2 is used unchanged and one small layer is trained
for each action. The training and test halves of Charades share no people.

The alarm threshold needs whole videos, and only the test half has them. So the
test people are split into 5 groups, and each group is judged with a threshold
chosen on the other four.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "ai-engine"), HERE]
import action_model as am  # noqa: E402
from charades import EATING, SMALL_THROWS, THROWING, chosen_videos, times  # noqa: E402
from tracking import MIN_SHOWN, PERSON_CLASS  # noqa: E402
from train_review2 import Linear, auc  # noqa: E402

ACTIONS = {"eating": EATING, "throwing": THROWING}
PENALTIES = (1e-2, 1e-1, 1.0, 10.0)
MIN_HEIGHT = 0.5    # people filmed at home are often cut off at the side, so only size matters here
MIN_CROPS = 8       # crops of the action (1.6 of 3.2 seconds) a window needs to count
PER_LABEL = 2       # windows per training video of each action, and of neither
OUT = os.path.join(HERE, "..", "results", "review3")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MAX_GAP = 1.0       # seconds without the person before the engine starts again


def sampled(path):
    """5 pictures per second, with their times."""
    while not os.path.exists(path):  # still downloading
        time.sleep(2)
    video = cv2.VideoCapture(path)
    fps, frames, index, due = video.get(cv2.CAP_PROP_FPS) or 30.0, [], 0, 0.0
    while video.grab():
        if index / fps >= due:
            ok, frame = video.retrieve()
            if ok:
                frames.append((index / fps, frame))
            due += 1 / am.CROPS_PER_SECOND
        index += 1
    video.release()
    return frames


def cut_out(frames, detector):
    """The largest person in each picture: (time, cut-out, would the engine judge it)."""
    out = []
    for i in range(0, len(frames), 16):
        batch = frames[i:i + 16]
        found = detector.predict([f for _, f in batch], classes=[PERSON_CLASS], conf=MIN_SHOWN,
                                 imgsz=640, verbose=False)
        for (t, frame), result in zip(batch, found):
            boxes = [b for b in result.boxes.xyxy.tolist() if b[3] - b[1] >= MIN_HEIGHT * frame.shape[0]]
            if boxes:
                box = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
                out.append((t, am.crop_person(frame, box), am.can_judge(frame, box)))
    return out


def windows(crops):
    """Index of the 16 crops of every window the engine would look at."""
    out, start = [], 0
    for i in range(1, len(crops) + 1):
        if i == len(crops) or crops[i][0] - crops[i - 1][0] > MAX_GAP:
            out += [range(s, s + am.WINDOW) for s in range(start, i - am.WINDOW + 1, am.STEP)]
            start = i
    return out


def label(row, crops, index):
    """How many of the crops in this window fall inside each marked action."""
    t = [crops[i][0] for i in index]
    return [sum(any(a <= x <= b for a, b in times(row, group)) for x in t) for group in ACTIONS.values()]


def spread(items, count):
    return [items[i] for i in np.unique(np.linspace(0, len(items) - 1, min(count, len(items))).round().astype(int))]


def describe(row, crops, video_net):
    index = windows(crops)
    counts = [label(row, crops, w) for w in index]
    if row["half"] == "train":  # a few windows are enough to learn from; testing uses all of them
        groups = [[i for i, c in enumerate(counts) if c[k] >= MIN_CROPS] for k in range(len(ACTIONS))]
        groups.append([i for i, c in enumerate(counts) if not any(c)])
        keep = sorted({i for g in groups if g for i in spread(g, PER_LABEL)})
        index, counts = [index[i] for i in keep], [counts[i] for i in keep]
    x = [video_net(np.stack([crops[i][1] for i in w])[None]).float().cpu() for w in index]
    return {"x": torch.cat(x) if x else torch.zeros(0, 1024),
            "counts": torch.tensor(counts, dtype=torch.int64).reshape(-1, len(ACTIONS)),
            "end": torch.tensor([crops[w[-1]][0] for w in index]),
            "judged": torch.tensor([all(crops[i][2] for i in w) for w in index], dtype=torch.bool)}


def work_order(folder):
    """Half of the training videos, then the test videos, then the rest; kinds take turns."""
    rows, place, seen = chosen_videos(folder), {}, {}
    for r in rows:
        key = r["half"], r["picked for"]
        place[r["name"]] = seen[key] = seen.get(key, -1) + 1
    return sorted(rows, key=lambda r: ((1 if r["half"] == "test" else 0 if place[r["name"]] < 250 else 2),
                                       place[r["name"]]))


def build_features(folder):
    from ultralytics import YOLO

    out = os.path.join(folder, "features")
    os.makedirs(out, exist_ok=True)
    rows = [r for r in work_order(folder) if not os.path.exists(os.path.join(out, r["name"] + ".pt"))]
    detector, video_net = YOLO(os.path.join(HERE, "..", "ai-engine", "yolov8n.pt")), am.ClipEncoder()
    path = lambda r: os.path.join(folder, "videos", r["name"] + ".mp4")  # noqa: E731
    with ThreadPoolExecutor(2) as pool:  # read the next videos while the GPU works
        waiting = [pool.submit(sampled, path(r)) for r in rows[:3]]
        for n, row in enumerate(rows):
            frames = waiting.pop(0).result()
            if n + 3 < len(rows):
                waiting.append(pool.submit(sampled, path(rows[n + 3])))
            result = describe(row, cut_out(frames, detector), video_net)
            target = os.path.join(out, row["name"] + ".pt")
            torch.save(result, target + ".tmp")
            os.replace(target + ".tmp", target)
            print(f"{n + 1}/{len(rows)} {row['half']} {row['name']} {len(result['x'])} windows", flush=True)


def load(folder, half):
    """Rows of one half that are ready, each with its features."""
    out = []
    for r in chosen_videos(folder):
        path = os.path.join(folder, "features", r["name"] + ".pt")
        if r["half"] == half and os.path.exists(path):
            out.append({**r, **torch.load(path, weights_only=True)})
    return out


def people_folds(rows, count=5):
    """Number of the group each row's person belongs to, with groups of similar size."""
    people, sizes, group = {}, [0] * count, {}
    for r in rows:
        people[r["person"]] = people.get(r["person"], 0) + 1
    for person in sorted(people, key=lambda p: (-people[p], p)):
        group[person] = int(np.argmin(sizes))
        sizes[group[person]] += people[person]
    return np.array([group[r["person"]] for r in rows])


def training_set(rows, action):
    k = list(ACTIONS).index(action)
    x = torch.cat([r["x"] for r in rows]).to(DEVICE)
    count = torch.cat([r["counts"][:, k] for r in rows]).to(DEVICE)
    y = torch.where(count >= MIN_CROPS, 1, torch.where(count == 0, 0, -1))
    fold = torch.from_numpy(np.repeat(people_folds(rows), [len(r["x"]) for r in rows])).to(DEVICE)
    return x[y >= 0], y[y >= 0].float(), fold[y >= 0]


def choose_penalty(x, y, fold):
    """Compare penalties on training people the layer has not seen."""
    scores = {}
    for penalty in PENALTIES:
        out = torch.zeros_like(y)
        for f in fold.unique():
            with torch.enable_grad():
                layer = Linear(x[fold != f], y[fold != f], penalty)
            out[fold == f] = layer(x[fold == f]).detach()
        scores[penalty] = auc((y > 0).cpu().numpy(), out.cpu().numpy())
    return max(scores, key=scores.get), scores


def video_score(timeline):
    """Highest average of two decisions in a row, as in the live engine."""
    if len(timeline) < am.SMOOTH:
        return -np.inf  # not in view for long enough, so never an alert
    return float(np.convolve(timeline, np.ones(am.SMOOTH) / am.SMOOTH, "valid").max())


def balanced_threshold(truth, scores):
    """The cut with the best average of 'found' and 'correctly left alone'."""
    s = np.unique(scores[np.isfinite(scores)])
    cuts = np.concatenate([[s[0] - 1], (s[1:] + s[:-1]) / 2, [s[-1] + 1]])
    good = np.array([(scores[truth] >= c).mean() + (scores[~truth] < c).mean() for c in cuts])
    best = np.flatnonzero(good == good.max())
    return float(cuts[best[len(best) // 2]])


def left_out_cuts(rows, truth, scores):
    fold, cuts = people_folds(rows), np.zeros(len(rows))
    for f in np.unique(fold):
        cuts[fold == f] = balanced_threshold(truth[fold != f], scores[fold != f])
    return cuts


def person_range(rows, truth, scores, repeats=1000):
    """95% range of the AUC when other people had been filmed."""
    rng, people = np.random.default_rng(0), sorted({r["person"] for r in rows})
    where = {p: np.array([i for i, r in enumerate(rows) if r["person"] == p]) for p in people}
    out = []
    for _ in range(repeats):
        i = np.concatenate([where[p] for p in rng.choice(people, len(people))])
        if 0 < truth[i].sum() < len(i):
            out.append(auc(truth[i], scores[i]))
    return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def has(row, group):
    return bool(times(row, group))


def test(folder):
    train, rows = load(folder, "train"), load(folder, "test")
    report = {"training videos": len(train), "test videos": len(rows), "test people": len({r["person"] for r in rows})}
    judged = np.array([int(r["judged"].sum()) >= am.SMOOTH for r in rows])  # close enough and not cut off
    for k, (action, group) in enumerate(ACTIONS.items()):
        x, y, fold = training_set(train, action)
        penalty, tried = choose_penalty(x, y, fold)
        layer = Linear(x, y, penalty)
        lines = [layer(r["x"].to(DEVICE)).detach().cpu().numpy() for r in rows]
        truth, scores = np.array([has(r, group) for r in rows]), np.array([video_score(t) for t in lines])
        cuts = left_out_cuts(rows, truth, scores)
        alarm = scores >= cuts
        counts = np.concatenate([r["counts"][:, k].numpy() for r in rows])
        every = np.concatenate(lines)
        clear = (counts >= MIN_CROPS) | (counts == 0)
        rate = lambda pick: [int(alarm[pick].sum()), int(pick.sum())]  # noqa: E731
        kinds = {
            "drinking": np.array([has(r, {"c106"}) for r in rows]),
            "holding or taking food": np.array([has(r, {"c061", "c067", "c063", "c069"}) for r in rows]),
            "eating": np.array([has(r, EATING) for r in rows]),
            "throwing": np.array([has(r, THROWING) for r in rows]),
            "small item thrown": np.array([has(r, SMALL_THROWS) for r in rows]),
        }
        report[action] = {
            "training windows": [int(y.sum()), len(y)], "penalty": penalty,
            "AUC on training people left out": tried,
            "video AUC": auc(truth, np.nan_to_num(scores, neginf=-1e9)),
            "video AUC, 95% range": person_range(rows, truth, np.nan_to_num(scores, neginf=-1e9)),
            "moment AUC": auc(counts[clear] >= MIN_CROPS, every[clear]),
            "found": rate(truth), "false alarms": rate(~truth),
            "accuracy": float((alarm == truth).mean()),
            "balanced accuracy": float((alarm[truth].mean() + (~alarm[~truth]).mean()) / 2),
            "never in view long enough": int(np.isinf(scores).sum()),
            "only videos with the person in view long enough": {
                "found": rate(truth & np.isfinite(scores)), "false alarms": rate(~truth & np.isfinite(scores))},
            "only videos the live engine would judge": {
                "found": rate(truth & judged), "false alarms": rate(~truth & judged)},
            "alarms by content, videos without this action": {n: rate(v & ~truth) for n, v in kinds.items() if n != action},
            "found, small item thrown": rate(kinds["small item thrown"]) if action == "throwing" else None,
            "videos": [{"name": r["name"], "true": bool(t), "margin": round(float(m), 3) if np.isfinite(m) else None}
                       for r, t, m in zip(rows, truth, scores - cuts)],
        }
        print(action, json.dumps({k: v for k, v in report[action].items() if k != "videos"}, indent=1))
    os.makedirs(OUT, exist_ok=True)
    json.dump(report, open(os.path.join(OUT, "charades.json"), "w"), indent=1)


def final_layer(folder, action):
    """Trained on the training half; threshold from all the test people."""
    x, y, fold = training_set(load(folder, "train"), action)
    layer, rows = Linear(x, y, choose_penalty(x, y, fold)[0]), load(folder, "test")
    scores = np.array([video_score(layer(r["x"].to(DEVICE)).detach().cpu().numpy()) for r in rows])
    return layer, balanced_threshold(np.array([has(r, ACTIONS[action]) for r in rows]), scores)


def save(folder):
    for action in ACTIONS:
        layer, cut = final_layer(folder, action)
        am.save_layers({action: {"mean": layer.mean, "std": layer.std, "w": layer.w, "b": layer.b,
                                 "threshold": torch.tensor(cut)}})
        print("saved", action, "threshold", round(cut, 2))


def table(folder, review2_folder):
    """How often each kind of video raises each alert.

    Every number is for people that layer never trained on: hiding on MNNIT comes
    from Review 2's left-out-people test, eating and throwing on Charades from the
    test above. The other cells use a layer trained on the other dataset only.
    """
    old = {v["name"]: v for v in json.load(open(os.path.join(OUT, "..", "review2", "video.json")))["videos"]}
    new = json.load(open(os.path.join(OUT, "charades.json")))
    mnnit = torch.load(os.path.join(review2_folder, "features.pt"), weights_only=True)["video"]
    hide = torch.load(am.WEIGHTS, map_location=DEVICE, weights_only=True)["hiding"]
    rows, margins = load(folder, "test"), {a: {v["name"]: v["margin"] for v in new[a]["videos"]} for a in ACTIONS}
    alerts, stricter = {n: {"hiding": v["margin"] >= 0} for n, v in old.items()}, {}
    for action in ACTIONS:
        layer, cut = final_layer(folder, action)
        score = lambda x: video_score(layer(x.to(DEVICE)).detach().cpu().numpy())  # noqa: E731,B023
        for name in old:
            alerts[name][action] = score(mnnit[name][0]) >= cut
        # What would be left if at most 10% of normal shopping videos raised this alert?
        shop = np.array([score(mnnit[n][0]) for n, v in old.items() if not v["hiding"]])
        home = np.array([score(r["x"]) for r in rows if has(r, ACTIONS[action])])
        higher = max(cut, float(np.sort(shop)[::-1][len(shop) // 10]) + 1e-6)
        stricter[action] = {"shopping false alarms": [int((shop >= higher).sum()), len(shop)],
                            "found at home": [int((home >= higher).sum()), len(home)]}
    for r in rows:
        x = (r["x"].to(DEVICE) - hide["mean"]) / hide["std"] @ hide["w"] + hide["b"] - hide["threshold"]
        alerts[r["name"]] = {"hiding": video_score(x.cpu().numpy()) >= 0,
                             **{a: margins[a][r["name"]] is not None and margins[a][r["name"]] >= 0 for a in ACTIONS}}
    kinds = {"MNNIT normal": [n for n, v in old.items() if not v["hiding"]],
             "MNNIT hiding": [n for n, v in old.items() if v["hiding"]],
             "Charades eating": [r["name"] for r in rows if has(r, EATING)],
             "Charades throwing": [r["name"] for r in rows if has(r, THROWING)],
             "Charades neither": [r["name"] for r in rows if not has(r, EATING | THROWING)]}
    report = {k: {"videos": len(names), **{a: round(float(np.mean([alerts[n][a] for n in names])), 3)
                                           for a in ("hiding", *ACTIONS)}} for k, names in kinds.items()}
    report["at most 10% shopping false alarms"] = stricter
    print(json.dumps(report, indent=1))
    json.dump(report, open(os.path.join(OUT, "alerts_by_video_kind.json"), "w"), indent=1)


def main(folder, mode, review2_folder=None):
    if mode == "features":
        return build_features(folder)
    if mode == "test":
        return test(folder)
    if mode == "save":
        return save(folder)
    if mode == "table":
        return table(folder, review2_folder)


if __name__ == "__main__":
    main(*sys.argv[1:4])
