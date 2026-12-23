"""Sends results to the Flask backend without slowing the video loop."""
import logging
import queue
import threading
import time

import cv2
import requests

logger = logging.getLogger(__name__)


class BackendClient:
    TELEMETRY_SECONDS = 0.25
    FRAME_SECONDS = 0.1

    def __init__(self, url):
        # On Windows "localhost" tries IPv6 first and adds about 2 s to every request.
        self.url = url.rstrip("/").replace("//localhost", "//127.0.0.1")
        self.incidents = queue.Queue()
        self.latest = {}
        self.sent = {"telemetry": 0.0, "frame": 0.0}
        self.lock = threading.Lock()
        self.online = None
        self.running = True
        self.http = requests.Session()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def telemetry(self, payload):
        with self.lock:
            self.latest["telemetry"] = payload

    def frame(self, image):
        with self.lock:
            self.latest["frame"] = image

    def incident(self, payload):
        self.incidents.put(payload)

    def _take(self, kind, interval):
        now = time.monotonic()
        with self.lock:
            if kind not in self.latest or now - self.sent[kind] < interval:
                return None
            self.sent[kind] = now
            return self.latest.pop(kind)

    def _post(self, path, **kwargs):
        try:
            self.http.post(f"{self.url}/api/{path}", timeout=2, **kwargs).raise_for_status()
            if self.online is not True:
                logger.info("Backend connected: %s", self.url)
            self.online = True
            return True
        except requests.RequestException as e:
            if self.online is not False:
                logger.warning("Backend not reachable, detection continues without it: %s", e)
            self.online = False
            return False

    def _loop(self):
        while self.running or not self.incidents.empty():
            if not self.incidents.empty():
                item = self.incidents.get()
                if not self._post("incident", json=item) and self.running:
                    self.incidents.put(item)  # incidents are retried, never dropped
                    time.sleep(1)
            payload = self._take("telemetry", self.TELEMETRY_SECONDS)
            if payload is not None:
                self._post("detect", json=payload)
            image = self._take("frame", self.FRAME_SECONDS)
            if image is not None:
                jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes()
                self._post("frame", data=jpeg, headers={"Content-Type": "image/jpeg"})
            time.sleep(0.01)

    def close(self):
        self.running = False
        self.thread.join(timeout=5)
