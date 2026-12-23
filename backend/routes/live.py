import os
import threading

from flask import Blueprint, Response, jsonify, request, send_from_directory

from services.alert_service import notify
from services.state import state

live_bp = Blueprint("live", __name__)
EVIDENCE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "ai-engine", "evidence"))


class LatestFrame:
    def __init__(self):
        self.ready = threading.Condition()
        self.jpeg, self.number = None, 0

    def put(self, jpeg):
        with self.ready:
            self.jpeg, self.number = jpeg, self.number + 1
            self.ready.notify_all()

    def stream(self):
        shown, started = 0, False
        while True:
            with self.ready:
                self.ready.wait_for(lambda: self.number != shown, timeout=10)
                if self.jpeg is None:
                    return
                jpeg, shown = self.jpeg, self.number
            # The boundary goes after each picture so browsers show it at once.
            yield (b"" if started else b"--frame\r\n") + (
                b"Content-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode()
                + b"\r\n\r\n" + jpeg + b"\r\n--frame\r\n")
            started = True


latest_frame = LatestFrame()


# ── From the AI engine ──────────────────────────────────────────────
@live_bp.post("/detect")
def detect():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400
    state.add_telemetry(data)
    return jsonify(ok=True)


@live_bp.post("/incident")
def incident():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data.get("type"):
        return jsonify(error="Expected a JSON object with a type"), 400
    notify(state.add_incident(data))
    return jsonify(ok=True)


@live_bp.post("/frame")
def frame():
    latest_frame.put(request.get_data())
    return jsonify(ok=True)


# ── For the dashboard ───────────────────────────────────────────────
@live_bp.get("/summary")
def summary():
    return jsonify(state.summary())


@live_bp.get("/video")
def video():
    if latest_frame.jpeg is None:
        return jsonify(error="No video yet"), 503
    return Response(latest_frame.stream(), headers={"Cache-Control": "no-store"},
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@live_bp.get("/evidence/<path:filename>")
def evidence(filename):
    return send_from_directory(EVIDENCE_DIR, filename)
