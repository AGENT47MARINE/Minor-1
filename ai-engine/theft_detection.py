"""Rule-based score for behaviour that staff may want to review.

This is a set of hand-written rules, not a trained model, and its accuracy has
not been measured. A flag means "please check the clip", never "this is a thief".
"""
from collections import deque


class SuspicionScorer:
    WEIGHTS = {
        "shelf_visit": 0.15,       # stood at a shelf
        "skipped_billing": 0.35,   # shelf -> exit without stopping at billing
        "confidence_drop": 0.20,   # YOLO confidence fell at the shelf (bending, turning away)
        "crouched": 0.15,          # box became much shorter at the shelf
        "rushed_exit": 0.15,       # moved much faster after the shelf
    }
    THRESHOLD = 0.50
    SHELF_SECONDS = 1.0
    BILLING_SECONDS = 5.0
    FORGET_SECONDS = 120

    def __init__(self):
        self.people = {}

    @staticmethod
    def _new(now):
        return {"seen": now, "signals": set(), "confs": deque(maxlen=10),
                "best_conf": None, "heights": deque(maxlen=10), "full_height": None,
                "low_since": None, "centre": None, "shelf_speeds": deque(maxlen=60),
                "speeds": deque(maxlen=8), "flagged": False, "score": 0.0}

    def update(self, objects, zones, zone_mapper, now):
        """Returns (scores {id: 0..1}, newly flagged [{id, score, signals}])."""
        scores, flagged = {}, []
        for oid, (x1, y1, x2, y2, conf) in objects.items():
            p = self.people.setdefault(oid, self._new(now))
            zone = zones.get(oid) or ""
            height = max(y2 - y1, 1)
            dt = now - p["seen"]

            # Speed in body-heights per second, so distance from the camera matters less.
            centre = ((x1 + x2) / 2, (y1 + y2) / 2)
            if p["centre"] and 0 < dt < 1:
                dx, dy = centre[0] - p["centre"][0], centre[1] - p["centre"][1]
                p["speeds"].append((dx * dx + dy * dy) ** 0.5 / height / dt)
            p["centre"], p["seen"] = centre, now

            p["confs"].append(conf)
            p["heights"].append(height)
            smooth_conf = sorted(p["confs"])[len(p["confs"]) // 2]
            smooth_height = sorted(p["heights"])[len(p["heights"]) // 2]
            signals = p["signals"]

            shelf_time = sum(t for z, t in zone_mapper.dwell.get(oid, {}).items()
                             if z.startswith("shelf"))
            if zone.startswith("shelf"):
                if shelf_time >= self.SHELF_SECONDS:
                    signals.add("shelf_visit")
                if len(p["confs"]) == p["confs"].maxlen:
                    p["best_conf"] = max(p["best_conf"] or 0, smooth_conf)
                    p["full_height"] = max(p["full_height"] or 0, smooth_height)
                    if p["best_conf"] - smooth_conf > 0.25:
                        signals.add("confidence_drop")
                    if smooth_height < 0.7 * p["full_height"]:
                        signals.add("crouched")
                p["shelf_speeds"].extend(list(p["speeds"])[-1:])
            elif "shelf_visit" in signals and len(p["speeds"]) == p["speeds"].maxlen:
                usual = sum(p["shelf_speeds"]) / max(len(p["shelf_speeds"]), 1)
                if sum(p["speeds"]) / len(p["speeds"]) > max(2 * usual, 1.5):
                    signals.add("rushed_exit")

            paid = zone_mapper.dwell_in(oid, "billing") >= self.BILLING_SECONDS
            if paid:
                signals.discard("skipped_billing")
            elif zone == "exit" and "shelf_visit" in signals:
                signals.add("skipped_billing")

            p["score"] = scores[oid] = round(sum(self.WEIGHTS[s] for s in signals), 2)
            # Bending at a shelf is ordinary shopping: only flag someone who also left unpaid.
            if (not p["flagged"] and p["score"] >= self.THRESHOLD
                    and "skipped_billing" in signals):
                p["flagged"] = True
                flagged.append({"id": oid, "score": p["score"], "signals": sorted(signals)})

        for oid in [o for o, p in self.people.items() if now - p["seen"] > self.FORGET_SECONDS]:
            del self.people[oid]
        return scores, flagged

    def is_flagged(self, oid):
        return oid in self.people and self.people[oid]["flagged"]
