"""Draw shelf, billing and exit zones on the camera picture with the mouse."""
import json

import cv2

WINDOW = "Watchr AI - draw zones"
KEYS = {ord("1"): "shelf_1", ord("2"): "shelf_2", ord("3"): "shelf_3",
        ord("b"): "billing", ord("e"): "exit"}
HELP = "1/2/3 shelf  B billing  E exit, then drag.  C clear  S save  Esc cancel"


def calibrate(get_frame, path):
    """get_frame() returns the current picture. Saves zones to `path` on S."""
    zones, state = {}, {"name": "shelf_1", "start": None, "end": None}

    def on_mouse(event, x, y, *_):
        if event == cv2.EVENT_LBUTTONDOWN:
            state["start"] = state["end"] = (x, y)
        elif event == cv2.EVENT_MOUSEMOVE and state["start"]:
            state["end"] = (x, y)
        elif event == cv2.EVENT_LBUTTONUP and state["start"]:
            (ax, ay), (bx, by) = state["start"], (x, y)
            if abs(ax - bx) > 10 and abs(ay - by) > 10:
                zones[state["name"]] = [(min(ax, bx), min(ay, by)), (max(ax, bx), max(ay, by))]
            state["start"] = None

    cv2.namedWindow(WINDOW)
    cv2.setMouseCallback(WINDOW, on_mouse)
    picture = get_frame()
    try:
        while True:
            if not state["start"]:
                picture = get_frame()
            view = picture.copy()
            for name, (a, b) in zones.items():
                cv2.rectangle(view, a, b, (230, 160, 60), 2)
                cv2.putText(view, name, (a[0] + 6, a[1] + 22), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (230, 160, 60), 2, cv2.LINE_AA)
            if state["start"]:
                cv2.rectangle(view, state["start"], state["end"], (255, 255, 255), 1)
            cv2.rectangle(view, (0, 0), (view.shape[1], 52), (20, 20, 20), -1)
            cv2.putText(view, HELP, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (230, 230, 230), 1, cv2.LINE_AA)
            cv2.putText(view, f"Drawing: {state['name']}", (10, 43), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, (60, 220, 120), 1, cv2.LINE_AA)
            cv2.imshow(WINDOW, view)
            key = cv2.waitKey(30) & 0xFF
            if key in KEYS:
                state["name"] = KEYS[key]
            elif key == ord("c"):
                zones.clear()
            elif key == ord("s"):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(zones, f, indent=2)
                return
            elif key == 27:
                return
    finally:
        cv2.destroyWindow(WINDOW)
