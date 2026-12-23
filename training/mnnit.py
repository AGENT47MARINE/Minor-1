"""Hand-made notes on the MNNIT videos, needed for a fair test.

PEOPLE groups the videos by who appears, judged by eye from clothing. Outfits
that might be the same person share a group, so nobody is ever in both the
training and the test videos.
"""


def _ids(text):
    out = set()
    for part in text.split():
        first, _, last = part.partition("-")
        out.update(range(int(first), int(last or first) + 1))
    return out


# group: (Normal videos, Shoplifting videos)
PEOPLE = {
    "striped shirt": ("7-10 70-84", "1 16-20 23 25 79-87"),
    "white shirt": ("3-5 21 22 54-64", "10-13 60-70"),
    "purple shirts": ("2 6 17-20 24 44-53 65-69", "8 9 14 15 21 22 29 52-59 71-78"),
    "checked shirts": ("14 30-34 37 38", "3 32-36 39 40"),
    "navy shirts": ("23 35 36 43", "2 4 6 30 31 37 38 45-48"),
    "red shirt": ("15 41", "24 41-44"),
    "green shirt": ("16", "5 7 26-28 51"),
    "women, and one other room": ("89 90", "50 88-93"),
}
DUPLICATES = _ids("51 52 56")                          # exact copies of 50, 44, 55
NOBODY_SHOPPING = _ids("1 11-13 25-29 39 40 42 85-88")  # all in Normal
# A bag is visible in the two moments of each video that were checked by eye.
BAG = {
    "Normal": _ids("7 14 16 17 21 32-34 45 46 69-72"),
    "Shoplifting": _ids("4 6-12 14 16-18 22 26-29 31 34-38 43-48 51-57 60-64 71-76 79-86 90-93"),
}


# When each Shoplifting video shows the item going out of sight, in crop numbers (5 per
# second). Marked by eye from pictures 0.4 s apart, so each limit can be off by a second.
# Bag videos often hide several items: the span covers the first to the last.
_HIDING = """
1 27-51 | 2 20-32 | 3 26-38 44-50 | 4 10-20 30-34 | 5 18-26 46-54 | 6 10-20 | 7 10-54
8 22-28 40-46 | 9 26-36 | 10 2-51 | 11 3-52 | 12 4-36 | 13 17-41 | 14 4-54 | 15 14-38
16 13-50 | 17 18-36 | 18 23-35 52-57 | 19 27-45 | 20 22-44 | 21 26-48 | 22 42-54
23 0-13 21-50 | 24 38-46 | 25 27-50 | 26 10-50 | 27 24-48 | 28 8-22 36-50 | 29 4-56
30 24-32 | 31 14-44 | 32 26-36 | 33 14-28 42-50 | 34 18-24 35-38 | 35 10-42 | 36 18-42
37 4-34 | 38 16-24 | 39 14-40 | 40 22-34 | 41 6-16 | 42 26-46 | 43 30-50 | 44 12-54
45 10-54 | 46 8-28 | 47 2-24 | 48 4-24 | 50 10-22 | 51 10-24 38-52 | 52 16-46
53 22-28 48-54 | 54 14-46 | 55 0-8 42-52 | 56 2-16 40-46 | 57 20-28 48-56 | 58 36-49
59 28-49 | 60 2-46 | 61 30-51 | 62 2-52 | 63 2-36 | 64 4-36 | 65 28-44 | 66 12-28
67 19-36 | 68 26-46 | 69 28-36 42-52 | 70 42-54 | 71 18-44 | 72 0-46 | 73 38-46
74 32-52 | 75 2-42 | 76 12-50 | 77 30-50 | 78 20-42 | 79 0-10 14-53 | 80 36-56
81 18-52 | 82 4-53 | 83 0-34 | 84 0-9 30-42 | 85 22-34 52-56 | 86 16-32 54-57
87 11-34 45-55 | 88 16-32 | 89 28-44 | 90 24-44 | 91 20-36 | 92 14-42 | 93 22-46
"""


def hiding_times():
    """Return {video name: [(first crop, last crop), ...]} for the hiding videos."""
    out = {}
    for entry in _HIDING.replace("\n", " | ").split("|"):
        if entry.strip():
            number, *spans = entry.split()
            out[f"Shoplifting ({number})"] = [tuple(map(int, s.split("-"))) for s in spans]
    return out


def videos():
    """Return a list of (name, is_hiding, person group, bag visible)."""
    rows = []
    for group, pair in PEOPLE.items():
        for label, text in zip(("Normal", "Shoplifting"), pair):
            for i in sorted(_ids(text)):
                if label == "Normal" and i in DUPLICATES:
                    continue
                rows.append((f"{label} ({i})", label == "Shoplifting", group, i in BAG[label]))
    return rows
