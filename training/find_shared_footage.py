"""Look for the same footage inside videos labelled Normal and videos labelled Shoplifting.

    python training/find_shared_footage.py VIDEO_ROOT

Finds runs of 1 second or more where two videos show the same pictures in the same
order. Small frames give candidates; 160x120 frames then confirm them. A person
standing still looks alike in two takes, so the most different 0.5% of each
picture must match too: under 8 out of 255, while real movement gives 20 or more.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from mnnit import hiding_times, videos

CANDIDATE, SAME = 2.0, 8.0
RUN = 30     # frames in a row: 1 second


def grey(root, name, size):
    video, out = cv2.VideoCapture(os.path.join(root, name.split(" ")[0], name + ".mp4")), []
    while True:
        ok, frame = video.read()
        if not ok:
            return np.array(out, np.int16)
        out.append(cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), size, interpolation=cv2.INTER_AREA).ravel())


def candidate_shifts(a, b):
    """Time shifts between the videos at which some moment looks the same."""
    difference = np.abs(a[::RUN // 2, None] - b[None]).mean(-1)
    return sorted({int(j - i * (RUN // 2)) for i, j in zip(*np.where(difference < CANDIDATE))})


def longest_run(a, b, shift):
    """Longest identical stretch, as (frames, start in a, start in b)."""
    i, j = max(0, -shift), max(0, shift)
    n = min(len(a) - i, len(b) - j)
    if n < RUN:
        return 0, 0, 0
    same = np.percentile(np.abs(a[i:i + n] - b[j:j + n]), 99.5, axis=1) < SAME
    edges = np.flatnonzero(np.diff(np.concatenate([[0], same, [0]])))
    if not len(edges):
        return 0, 0, 0
    k = int((edges[1::2] - edges[::2]).argmax())
    return int(edges[2 * k + 1] - edges[2 * k]), i + int(edges[2 * k]), j + int(edges[2 * k])


def main(root):
    rows, times, found = videos(), hiding_times(), []
    with ThreadPoolExecutor(4) as pool:
        tiny = dict(zip([r[0] for r in rows], pool.map(lambda r: grey(root, r[0], (32, 24)), rows)))
    clear = {}
    for a, b in [(a[0], b[0]) for a in rows for b in rows if not a[1] and b[1] and a[2] == b[2]]:
        shifts = candidate_shifts(tiny[a], tiny[b])
        # keep only shifts with a second or more of matching small frames
        shifts = [s for s in shifts if quick_run(tiny[a], tiny[b], s) >= RUN * 0.8]
        if not shifts:
            continue
        for name in (a, b):
            if name not in clear:
                clear[name] = grey(root, name, (160, 120))
        length, i, j = max(longest_run(clear[a], clear[b], s) for s in shifts)
        if length >= RUN:
            shared = sum(max(0.0, min((j + length) / 30, (last + 1) / 5) - max(j / 30, first / 5))
                         for first, last in times[b])
            found.append({"normal": a, "hiding": b, "seconds": round(length / 30, 1),
                          "seconds of marked hiding": round(float(shared), 1)})
            print(found[-1], flush=True)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "review2", "shared_footage.json")
    json.dump(found, open(out, "w"), indent=1)


def quick_run(a, b, shift):
    i, j = max(0, -shift), max(0, shift)
    n = min(len(a) - i, len(b) - j)
    return int((np.abs(a[i:i + n] - b[j:j + n]).mean(-1) < 1.2).sum()) if n > 0 else 0


if __name__ == "__main__":
    main(sys.argv[1])
