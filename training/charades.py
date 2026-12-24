"""Eating and throwing videos from the Charades dataset, and how we use them.

    python training/charades.py CHARADES_FOLDER      download the videos we need

Charades shows ordinary people at home, with the time of every action. Its own
train and test halves have no person in common, so we keep that split.
Licence: academic, non-commercial. The videos must not be passed on or published.
"""
import csv
import io
import os
import struct
import sys
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

URL = "https://ai2-public-datasets.s3-us-west-2.amazonaws.com/charades/Charades_v1_480.zip"
EATING = {"c065", "c156"}
SMALL_THROWS = {"c126", "c064"}  # something on the floor, food: closest to dropping a packet
THROWING = SMALL_THROWS | {"c003", "c024", "c031", "c036", "c045", "c058", "c074", "c080", "c101"}
# Drinking, holding or taking food, opening a bag or box, putting something down.
LOOKS_ALIKE = {"c106", "c061", "c067", "c063", "c069", "c062", "c068", "c021", "c041", "c009", "c022"}
PER_KIND = {"train": 500, "test": 120}  # videos of eating, of throwing, and of neither


def all_videos(folder):
    out = []
    for half in PER_KIND:
        with open(os.path.join(folder, "labels", "Charades", f"Charades_v1_{half}.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                actions = [(a.split()[0], float(a.split()[1]), float(a.split()[2]))
                           for a in r["actions"].split(";") if a]
                out.append({"name": r["id"], "person": r["subject"], "half": half,
                            "length": float(r["length"]), "actions": actions})
    return out


def chosen_videos(folder):
    """The videos we use. Fixed by the seed, before any model was trained."""
    rng, rows, picked = np.random.default_rng(0), all_videos(folder), []
    for half, count in PER_KIND.items():
        pool = [r for r in rows if r["half"] == half and r["actions"]]
        pool = [pool[i] for i in rng.permutation(len(pool))]
        have = lambda r, group: any(a in group for a, *_ in r["actions"])  # noqa: E731
        neither = [r for r in pool if not have(r, EATING | THROWING)]
        throws = [r for r in pool if have(r, THROWING)]
        kinds = {
            "eating": [r for r in pool if have(r, EATING)],
            "throwing": sorted(throws, key=lambda r: not have(r, SMALL_THROWS)),
            "neither": ([r for r in neither if have(r, LOOKS_ALIKE)][:count // 2]
                        + [r for r in neither if not have(r, LOOKS_ALIKE)][:count // 2]),
        }
        used = set()
        for kind, videos in kinds.items():
            for r in [r for r in videos if r["name"] not in used][:count]:
                used.add(r["name"])
                picked.append({**r, "picked for": kind})
    return picked


def times(row, group):
    return [(start, end) for a, start, end in row["actions"] if a in group]


class RemoteFile(io.RawIOBase):
    """Lets zipfile read the list of contents without downloading all 16 GB."""

    def __init__(self, url):
        self.url, self.at = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD")) as r:
            self.size = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, offset, whence=0):
        self.at = {0: 0, 1: self.at, 2: self.size}[whence] + offset
        return self.at

    def readinto(self, buffer):
        count = min(len(buffer), self.size - self.at)
        if count <= 0:
            return 0
        data = part(self.url, self.at, count)
        buffer[:len(data)] = data
        self.at += len(data)
        return len(data)


def part(url, start, count):
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + count - 1}"})
    with urllib.request.urlopen(request, timeout=60) as r:
        return r.read()


def fetch(info, path):
    if os.path.exists(path):
        return
    data = part(URL, info.header_offset, info.compress_size + 1024)
    name, extra = struct.unpack("<HH", data[26:30])
    body = data[30 + name + extra:][:info.compress_size]
    video = zlib.decompress(body, -15) if info.compress_type == zipfile.ZIP_DEFLATED else body
    if len(video) != info.file_size or zlib.crc32(video) != info.CRC:
        raise OSError(f"{info.filename} did not arrive intact")
    with open(path + ".tmp", "wb") as f:
        f.write(video)
    os.replace(path + ".tmp", path)


def main(folder):
    rows = chosen_videos(folder)
    with zipfile.ZipFile(io.BufferedReader(RemoteFile(URL), 1 << 20)) as z:
        files = {os.path.basename(i.filename)[:-4]: i for i in z.infolist() if i.filename.endswith(".mp4")}
    out = os.path.join(folder, "videos")
    os.makedirs(out, exist_ok=True)
    print(f"{len(rows)} videos, {sum(files[r['name']].file_size for r in rows) / 1e9:.1f} GB", flush=True)
    failed = []

    def get(row):
        for attempt in range(4):
            try:
                return fetch(files[row["name"]], os.path.join(out, row["name"] + ".mp4"))
            except OSError as error:
                last = error
        failed.append((row["name"], repr(last)))
    with ThreadPoolExecutor(8) as pool:
        for n, _ in enumerate(pool.map(get, rows), 1):
            if n % 100 == 0:
                print(n, "done", flush=True)
    print("failed:", failed)


if __name__ == "__main__":
    main(sys.argv[1])
