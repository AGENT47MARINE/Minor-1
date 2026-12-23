"""Everything the dashboard shows, worked out from what the engine reports."""
import threading
import time
from collections import deque


class LiveState:
    OFFLINE_AFTER = 3  # seconds without telemetry

    def __init__(self, clock=time.time):
        self.clock = clock
        self.lock = threading.Lock()
        self.latest = None
        self.received_at = 0.0
        self.people = {}                    # (session, id) -> {first, dwell {zone: s}}
        self.history = deque(maxlen=300)    # one point per second
        self.incidents = deque(maxlen=200)  # newest first
        self.next_incident = 1

    def add_telemetry(self, data):
        now = self.clock()
        with self.lock:
            self.latest, self.received_at = data, now
            for p in data.get("people", []):
                person = self.people.setdefault(
                    (data.get("session"), p["id"]), {"first": now, "dwell": {}})
                if p.get("zone"):
                    person["dwell"][p["zone"]] = p.get("dwell", 0)
            if not self.history or now - self.history[-1]["t"] >= 1:
                self.history.append({
                    "t": now, "people": data.get("people_count", 0),
                    "fire_score": data.get("fire_score", 0)})

    def add_incident(self, data):
        with self.lock:
            incident = {**data, "id": self.next_incident, "time": self.clock()}
            self.next_incident += 1
            self.incidents.appendleft(incident)
            return incident

    def summary(self):
        now = self.clock()
        with self.lock:
            online = self.latest is not None and now - self.received_at < self.OFFLINE_AFTER
            live = self.latest if online else {}
            by_hour, dwell, visits = {}, {}, {}
            for person in self.people.values():
                hour = time.strftime("%H:00", time.localtime(person["first"]))
                by_hour[hour] = by_hour.get(hour, 0) + 1
                for zone, seconds in person["dwell"].items():
                    dwell.setdefault(zone, []).append(seconds)
            for p in live.get("people", []):
                if p.get("zone"):
                    visits[p["zone"]] = visits.get(p["zone"], 0) + 1
            return {
                "engine_online": online,
                "people": live.get("people", []),
                "people_count": live.get("people_count", 0),
                "fire": live.get("fire", False),
                "smoke": live.get("smoke", False),
                "fire_score": live.get("fire_score", 0),
                "process_ms": live.get("process_ms"),
                "cameras": live.get("cameras", []),
                "total_ids": len(self.people),
                "ids_by_hour": [{"hour": h, "count": c} for h, c in sorted(by_hour.items())],
                "zones": [{"zone": z, "now": visits.get(z, 0), "visitors": len(s),
                           "avg_seconds": round(sum(s) / len(s), 1)}
                          for z, s in sorted(dwell.items())],
                "history": list(self.history),
                "incidents": list(self.incidents),
            }


state = LiveState()
