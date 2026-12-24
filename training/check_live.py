"""Run the full Watchr engine on videos of people the saved model never saw.

    python training/check_live.py VIDEO_ROOT OUTPUT_FOLDER [part/parts] [live]

VIDEO_ROOT is the MNNIT dataset folder (22 shopping videos, saved with the engine's
drawings on them) or the Charades folder (30 home videos, 10 each of eating, throwing
and neither; nothing is saved, as Charades may not be passed on).

Without "live" the video waits for every answer of the action model, so results
repeat exactly. With "live" it plays at normal speed, as in a demo or a shop: the
model skips moments when the computer is busy, so results can differ slightly.
"""
import os
import sys
import time

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "ai-engine")]
from action_model import ActionModel, ActionRecogniser  # noqa: E402
from charades import EATING, THROWING, chosen_videos, times  # noqa: E402
from mnnit import videos  # noqa: E402
from pipeline import Pipeline  # noqa: E402

DEMO_PEOPLE = ("red shirt", "navy shirts")  # the same as in train_review2.py
HOME_VIDEOS = 10  # of each kind


def shop_videos(root):
    return [(name, os.path.join(root, name.split(" ")[0], name + ".mp4"), {"hiding"} if hiding else set())
            for name, hiding, group, _ in videos() if group in DEMO_PEOPLE]


def home_videos(root):
    count, out = {}, []
    for r in [r for r in chosen_videos(root) if r["half"] == "test"]:
        count[r["picked for"]] = count.get(r["picked for"], 0) + 1
        if count[r["picked for"]] <= HOME_VIDEOS:
            real = {n for n, group in (("eating", EATING), ("throwing", THROWING)) if times(r, group)}
            out.append((r["name"], os.path.join(root, "videos", r["name"] + ".mp4"), real))
    return out


def main(root, out, part="0/1", mode=""):
    index, parts = map(int, part.split("/"))
    home = os.path.isdir(os.path.join(root, "labels"))
    os.makedirs(out, exist_ok=True)
    model = ActionModel()  # shared, because each copy takes 1 GB of GPU memory
    for name, path, real in (home_videos if home else shop_videos)(root)[index::parts]:
        video, pipeline = cv2.VideoCapture(path), Pipeline(1, detect_fire=False, detect_actions=False)
        pipeline.actions = ActionRecogniser(model, background=mode == "live")
        fps, step, spent, others, writer = video.get(cv2.CAP_PROP_FPS) or 30, 0, 0.0, 0, None
        alerts, shown, judged = {}, {}, False
        while True:
            ok, frame = video.read()
            if not ok:
                break
            start = time.perf_counter()
            result = pipeline.process([frame], step / fps)
            spent += time.perf_counter() - start
            if result["people"]:
                shopper = max(result["people"], key=lambda p: (p["box"][2] - p["box"][0])
                              * (p["box"][3] - p["box"][1]))
                for action, chance in (shopper["actions"] or {}).items():
                    judged, shown[action] = True, max(shown.get(action, 0), chance)
                for alert in result["incidents"]:
                    if not alert["type"].startswith("POSSIBLE_"):
                        continue
                    if alert["person"] != shopper["id"]:
                        others += 1
                    else:
                        alerts.setdefault(alert["type"][len("POSSIBLE_"):].lower(), round(step / fps, 1))
            if not home:
                if writer is None:
                    h, w = result["frame"].shape[:2]
                    writer = cv2.VideoWriter(os.path.join(out, name + ".mp4"),
                                             cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
                writer.write(result["frame"])
            step += 1
            if mode == "live":
                time.sleep(max(0.0, 1 / fps - (time.perf_counter() - start)))
        if writer:
            writer.release()
        print(f"{name}: real={sorted(real)} alerts={alerts} highest={shown} judged={judged} "
              f"alerts on others={others}, {1000 * spent / max(step, 1):.0f} ms/frame", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
