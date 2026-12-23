"""Make results/demo.gif from the annotated videos that check_live.py saves.

    python training/make_demo_gif.py CHECK_LIVE_OUTPUT_FOLDER
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

SCENES = [  # video, start and end in seconds, caption
    ("Normal (15)", 3.0, 7.0, "Normal shopping: no alert"),
    ("Shoplifting (30)", 3.6, 8.6, "Item hidden in clothes: alert"),
    ("Shoplifting (43)", 6.4, 11.4, "Item hidden in a bag: alert"),
]
PER_SECOND, SIZE, BAR = 5, (480, 480), 34


def square(frame):
    """Cut off the black bars at the sides."""
    h, w = frame.shape[:2]
    return frame[:, (w - h) // 2:(w + h) // 2]


def main(folder):
    pictures = []
    for name, start, end, caption in SCENES:
        video = cv2.VideoCapture(os.path.join(folder, name + ".mp4"))
        fps, i, due = video.get(cv2.CAP_PROP_FPS), 0, start
        while (ok_frame := video.read())[0] and i / fps < end:
            if i / fps >= due:
                due += 1 / PER_SECOND
                picture = np.full((SIZE[1] + BAR, SIZE[0], 3), 28, np.uint8)
                picture[BAR:] = cv2.resize(square(ok_frame[1]), SIZE, interpolation=cv2.INTER_AREA)
                cv2.putText(picture, caption, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
                pictures.append(Image.fromarray(picture[..., ::-1]))
            i += 1
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "demo.gif")
    pictures = [p.quantize(96, dither=Image.Dither.NONE) for p in pictures]
    pictures[0].save(out, save_all=True, append_images=pictures[1:], duration=1000 // PER_SECOND, loop=0, optimize=True)
    print(len(pictures), "pictures,", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
