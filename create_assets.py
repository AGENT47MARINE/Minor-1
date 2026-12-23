"""Makes the README pictures by running the real engine on real photos.

    python create_assets.py                    sample photos shipped with ultralytics
    python create_assets.py shop.jpg ...       your own photos
"""
import os
import sys

import cv2

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "ai-engine"))


def main(paths):
    from pipeline import Pipeline
    if not paths:
        from ultralytics.utils import ASSETS
        paths = [str(ASSETS / "bus.jpg"), str(ASSETS / "zidane.jpg")]
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    for n, path in enumerate(paths, 1):
        image = cv2.imread(path)
        if image is None:
            raise SystemExit(f"Cannot read image: {path}")
        result = Pipeline(1, detect_fire=False, detect_actions=False).process([image], 0.0)
        out = os.path.join(ROOT, "results", f"sample_{n}.jpg")
        cv2.imwrite(out, result["frame"])
        print(f"{out}: {result['people_count']} people")


if __name__ == "__main__":
    main(sys.argv[1:])
