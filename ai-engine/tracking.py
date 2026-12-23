"""Person detection (YOLOv8) and tracking (BoT-SORT)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PERSON_CLASS = 0  # COCO class 0
MIN_SHOWN = 0.30  # weaker matches help the tracker but are not reported


class PersonTracker:
    """Finds people in each frame and gives every person a stable ID.

    Use one instance per camera: the tracker remembers earlier frames, so
    sharing one between cameras would mix up their IDs.
    """

    def __init__(self, model_path=None, device=None, imgsz=640):
        from ultralytics import YOLO

        self.model = YOLO(model_path or os.path.join(HERE, "yolov8n.pt"), task="detect")
        self.device = device
        self.imgsz = imgsz
        self.config = os.path.join(HERE, "botsort.yaml")

    def track(self, frame):
        """Return {track_id: [x1, y1, x2, y2, confidence]} in pixels of `frame`.

        Only people matched in this frame are returned, so a person who has
        left the picture never leaves a box behind.
        """
        result = self.model.track(
            frame, persist=True, verbose=False, conf=0.1, classes=[PERSON_CLASS],
            tracker=self.config, device=self.device, imgsz=self.imgsz,
        )[0]
        boxes = result.boxes
        if boxes is None or boxes.id is None:
            return {}
        return {
            int(track_id): [*map(float, xyxy), float(conf)]
            for track_id, xyxy, conf in zip(
                boxes.id.tolist(), boxes.xyxy.tolist(), boxes.conf.tolist())
            if conf >= MIN_SHOWN
        }
