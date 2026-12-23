"""Which zone is each person in, and for how long?"""
import json
import os

ZONES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "auto_zones.json")


def load_zones(path=ZONES_FILE):
    """Zones drawn with `python main.py --calibrate`. No file means no zones."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {name: [tuple(a), tuple(b)] for name, (a, b) in json.load(f).items()}


class ZoneMapper:
    def __init__(self, zones=None):
        self.zones = zones or {}
        self.current = {}  # id -> zone
        self.dwell = {}    # id -> {zone: seconds}
        self.last_seen = {}

    def _zone_at(self, x, y):
        for name, ((x1, y1), (x2, y2)) in self.zones.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return name
        return None

    def update(self, objects, now):
        """objects: {id: [x1, y1, x2, y2, conf]}. Returns ({id: zone}, [transitions])."""
        zones, transitions = {}, []
        for oid, (x1, y1, x2, y2, _) in objects.items():
            # Feet decide the zone: that is where the person stands on the floor.
            zone = self._zone_at((x1 + x2) / 2, y2 - 0.05 * (y2 - y1))
            previous = self.current.get(oid)
            seen = self.last_seen.get(oid)
            if zone and zone == previous and seen is not None and now - seen < 2:
                times = self.dwell.setdefault(oid, {})
                times[zone] = times.get(zone, 0.0) + (now - seen)
            if zone != previous:
                transitions.append({"id": oid, "from": previous, "to": zone})
            zones[oid] = self.current[oid] = zone
            self.last_seen[oid] = now
        for oid in [o for o, t in self.last_seen.items() if now - t > 300]:
            for table in (self.current, self.dwell, self.last_seen):
                table.pop(oid, None)
        return zones, transitions

    def dwell_in(self, oid, zone):
        return self.dwell.get(oid, {}).get(zone, 0.0)
