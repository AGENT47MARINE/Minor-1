"""Run the full Watchr engine on the videos the saved model never saw.

    python training/check_live.py VIDEO_ROOT OUTPUT_FOLDER [part/parts] [live]

Saves one annotated video per clip and prints whether an alert was raised, and
whether it was about the shopper (the largest person) or somebody else.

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
from action_model import ActionRecogniser, HidingModel  # noqa: E402
from mnnit import videos  # noqa: E402
from pipeline import Pipeline  # noqa: E402

DEMO_PEOPLE = ("red shirt", "navy shirts")  # the same as in train_review2.py


def main(root, out, part="0/1", mode=""):
    index, parts = map(int, part.split("/"))
    os.makedirs(out, exist_ok=True)
    model = HidingModel()  # shared, because each copy takes 1 GB of GPU memory
    for name, hiding, *_ in [r for r in videos() if r[2] in DEMO_PEOPLE][index::parts]:
        path = os.path.join(root, name.split(" ")[0], name + ".mp4")
        video, pipeline = cv2.VideoCapture(path), Pipeline(1, detect_fire=False, detect_actions=False)
        pipeline.actions = ActionRecogniser(model, background=mode == "live")
        fps, step, first, best, spent = video.get(cv2.CAP_PROP_FPS) or 30, 0, None, 0.0, 0.0
        others = 0
        writer = None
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
                best = max(best, shopper["hiding"] or 0)
                for alert in result["incidents"]:
                    if alert["person"] != shopper["id"]:
                        others += 1
                    elif first is None:
                        first = step / fps
            if writer is None:
                h, w = result["frame"].shape[:2]
                writer = cv2.VideoWriter(os.path.join(out, name + ".mp4"),
                                         cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
            writer.write(result["frame"])
            step += 1
            if mode == "live":
                time.sleep(max(0.0, 1 / fps - (time.perf_counter() - start)))
        writer.release()
        alert = f"alert at {first:.1f}s" if first is not None else "no alert"
        print(f"{name}: hiding={hiding} score={best:.2f} {alert} "
              f"{'OK' if hiding == (first is not None) else 'WRONG'} "
              f"alerts on others: {others}, {1000 * spent / step:.0f} ms/frame", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
