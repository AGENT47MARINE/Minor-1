"""One step of the engine: frames in, annotated picture and measurements out."""
import cv2

from action_model import EXPERIMENTAL, ActionRecogniser, load_recogniser
from fire_detection import FireDetector
from identity_manager import IdentityManager
from multi_camera import compose, to_mosaic
from theft_detection import SuspicionScorer
from tracking import PersonTracker
from zone_mapping import ZoneMapper

GREEN, RED, AMBER, WHITE = (120, 220, 60), (60, 60, 235), (0, 170, 255), (255, 255, 255)
ZONE_COLOUR = (230, 160, 60)
LABELS = {"hiding": "HIDING ITEM", "throwing": "THROWING"}


class Pipeline:
    FIRE_HOLD_SECONDS = 1.5  # must persist this long before it counts
    FIRE_EVERY = 5           # check every 5th frame; fire does not need every one

    def __init__(self, num_cams, zones=None, model=None, device=None, detect_fire=True,
                 detect_actions=True, live=False):
        self.trackers = [PersonTracker(model, device) for _ in range(num_cams)]
        self.identities = IdentityManager()
        self.zones = ZoneMapper(zones)
        self.scorer = SuspicionScorer()
        self.fire = [FireDetector() for _ in range(num_cams)] if detect_fire else []
        # live: judge actions in the background, so the picture never waits for them
        self.actions = load_recogniser(device, background=live) if detect_actions else None
        self.previous = [None] * num_cams
        self.fire_since = {"fire": None, "smoke": None}
        self.fire_active = {"fire": False, "smoke": False}
        self.fire_score = 0.0
        self.step = 0

    def process(self, frames, now):
        """frames: one image (or None) per camera. now: time in seconds."""
        mosaic, transforms = compose(frames)

        # 1. Detect and track on the original image, then map boxes onto the display.
        objects = {}
        for i, frame in enumerate(frames):
            if frame is None:
                continue
            for tid, box in self.trackers[i].track(frame).items():
                objects[f"c{i}_{tid}"] = to_mosaic(box, transforms[i]) + [(frame, box)]
        objects = self.identities.assign(mosaic, objects, now)
        originals = {k: b[5] for k, b in objects.items()}  # (camera picture, box in it)
        objects = {k: b[:5] for k, b in objects.items()}

        # 2. Zones and behaviour score.
        zones, _ = self.zones.update(objects, now)
        scores, flagged = self.scorer.update(objects, zones, self.zones, now)
        incidents = [{"type": "SUSPICIOUS_BEHAVIOUR", **f} for f in flagged]

        # 3. What each person is doing, from the trained action model.
        chances = {}
        if self.actions:
            chances, seen = self.actions.update(originals, now)
            incidents += [{"type": f"POSSIBLE_{action.upper()}", "person": k, "score": chances[k][action]}
                          for k, action in seen]

        # 4. Fire and smoke cues.
        if self.fire:
            self._check_fire(frames, now, incidents)
        self.step += 1

        people = [{
            "id": oid, "box": box[:4], "confidence": box[4], "zone": zones.get(oid),
            "dwell": round(self.zones.dwell_in(oid, zones.get(oid)), 1),
            "score": scores.get(oid, 0.0), "flagged": self.scorer.is_flagged(oid),
            "actions": chances.get(oid),
        } for oid, box in objects.items()]
        return {
            "people": people,
            "people_count": len(people),
            "fire": self.fire_active["fire"],
            "smoke": self.fire_active["smoke"],
            "fire_score": round(self.fire_score, 3),
            "incidents": incidents,
            "frame": self._draw(mosaic, people),
        }

    def _check_fire(self, frames, now, incidents):
        phase = self.step % self.FIRE_EVERY
        if phase == self.FIRE_EVERY - 2:  # flicker needs the frame just before the check
            self.previous = [None if f is None else self._shrink(f) for f in frames]
        if phase != self.FIRE_EVERY - 1:
            return
        seen, score = {"fire": False, "smoke": False}, 0.0
        for frame, previous, detector in zip(frames, self.previous, self.fire):
            if frame is None:
                continue
            result = detector.detect_fire(self._shrink(frame), previous)
            score = max(score, result["confidence"])
            for kind in seen:
                seen[kind] |= result[kind]
        self.fire_score = max(0.0, min(score, 1.0))
        for kind, visible in seen.items():
            if not visible:
                self.fire_since[kind], self.fire_active[kind] = None, False
                continue
            if self.fire_since[kind] is None:
                self.fire_since[kind] = now
            if now - self.fire_since[kind] >= self.FIRE_HOLD_SECONDS and not self.fire_active[kind]:
                self.fire_active[kind] = True
                incidents.append({"type": kind.upper(), "score": round(score, 2)})

    @staticmethod
    def _shrink(frame):
        return cv2.resize(frame, (640, 480))  # the fire thresholds are tuned for this size

    def _draw(self, image, people):
        for name, ((x1, y1), (x2, y2)) in self.zones.zones.items():
            cv2.rectangle(image, (x1, y1), (x2, y2), ZONE_COLOUR, 1, cv2.LINE_AA)
            cv2.putText(image, name.replace("_", " "), (x1 + 6, y1 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, ZONE_COLOUR, 1, cv2.LINE_AA)
        for p in people:
            x1, y1, x2, y2 = p["box"]
            doing = {a: c for a, c in (p["actions"] or {}).items() if c >= ActionRecogniser.THRESHOLD}
            alerts = {a: c for a, c in doing.items() if a not in EXPERIMENTAL}
            colour = RED if p["flagged"] or "hiding" in alerts else AMBER if alerts else GREEN
            cv2.rectangle(image, (x1, y1), (x2, y2), colour, 2, cv2.LINE_AA)
            label = f"#{p['id']}  {p['confidence']:.0%}"
            if p["zone"]:
                label += f"  {p['zone'].replace('_', ' ')} {p['dwell']:.0f}s"
            for action, chance in alerts.items():
                label += f"  {LABELS[action]}? {chance:.0%}"
            for action in doing.keys() - alerts.keys():
                label += f"  {action}? (experimental)"
            if p["actions"] is not None and not doing:
                label += "  normal"
            if p["flagged"]:
                label += "  REVIEW"
            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            top = max(y1 - h - 8, 0)
            left = max(min(x1, image.shape[1] - w - 8), 0)
            cv2.rectangle(image, (left, top), (left + w + 8, top + h + 8), colour, -1)
            cv2.putText(image, label, (left + 4, top + h + 3),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (15, 15, 15), 1, cv2.LINE_AA)
        for kind, colour in (("fire", RED), ("smoke", AMBER)):
            if self.fire_active[kind]:
                cv2.rectangle(image, (0, 0), (image.shape[1], 34), colour, -1)
                cv2.putText(image, f"POSSIBLE {kind.upper()} - CHECK CAMERA", (12, 24),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2, cv2.LINE_AA)
                break
        return image
