"""Reads the PoseLift dataset (body pose only, from a real shop)."""
import glob
import importlib
import os
import pickle

import numpy as np


class _DataOnly(pickle.Unpickler):
    """Loads plain data and numpy arrays, and refuses anything that could run code."""

    def find_class(self, module, name):
        if module.split(".")[0] == "numpy" and name in ("_reconstruct", "ndarray", "dtype", "scalar"):
            return getattr(importlib.import_module(module), name)
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def load(folder, split):
    """Return {video: (frames, labels or None)}; frames[i] = {person: (box xywh, 17x3 points)}."""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder, "**", split, "*.pkl"), recursive=True)):
        name = os.path.splitext(os.path.basename(path))[0]
        with open(path, "rb") as f:
            raw = _DataOnly(f).load()
        truth = glob.glob(os.path.join(folder, "**", "GT", name + ".npy"), recursive=True)
        out[name] = (raw, np.load(truth[0], allow_pickle=False) if truth else None)
    return out
