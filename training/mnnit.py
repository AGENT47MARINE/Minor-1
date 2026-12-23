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
