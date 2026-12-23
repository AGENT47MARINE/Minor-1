"""Watchr AI engine.

    python main.py                          webcam
    python main.py --source shop.mp4        video file
    python main.py --source 0 rtsp://...    several cameras (up to 4)
    python main.py --calibrate              draw shelf / billing / exit zones first
"""
import argparse
import logging
import os
import time
import uuid
from collections import deque

import cv2

from backend_client import BackendClient
from evidence import EvidenceRecorder
from multi_camera import compose, open_source
from pipeline import Pipeline
from zone_mapping import ZONES_FILE, load_zones

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("watchr")
WINDOW = "Watchr AI  (Esc to quit)"


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Watchr AI engine")
    p.add_argument("--source", nargs="+", default=["0"], metavar="SRC",
                   help="webcam number, video file or stream URL; up to 4")
    p.add_argument("--calibrate", action="store_true", help="draw zones before starting")
    p.add_argument("--zones", default=ZONES_FILE, help="zones JSON file")
    p.add_argument("--model", help="YOLO weights; default yolov8n.pt")
    p.add_argument("--device", help="cpu, or GPU number such as 0; default automatic")
    p.add_argument("--no-fire", action="store_true", help="turn off the fire and smoke cues")
    p.add_argument("--no-actions", action="store_true", help="turn off the trained action model")
    p.add_argument("--no-window", action="store_true", help="run without a desktop window")
    p.add_argument("--loop", action="store_true", help="repeat video files")
    p.add_argument("--fast", action="store_true", help="process video files at full speed")
    p.add_argument("--save", metavar="FILE", help="save the annotated video (.mp4)")
    p.add_argument("--backend", default=os.environ.get("BACKEND_URL", "http://127.0.0.1:5050"),
                   help="backend address, or 'none'")
    args = p.parse_args(argv)
    if len(args.source) > 4:
        p.error("at most 4 sources are supported")
    return args


def run(args):
    cams = [open_source(s, args.loop) for s in args.source]
    client = writer = None
    recorder = EvidenceRecorder()
    try:
        if args.calibrate:
            from auto_calibrator import calibrate
            calibrate(lambda: compose([c.read() for c in cams])[0], args.zones)
        zones = load_zones(args.zones)
        if not zones:
            logger.info("No zones set: counting and tracking only. Use --calibrate to add zones.")
        pipeline = Pipeline(len(cams), zones, args.model, args.device, not args.no_fire,
                            not args.no_actions, live=not args.fast)
        if args.backend.lower() != "none":
            client = BackendClient(args.backend)

        session = uuid.uuid4().hex[:8]  # IDs restart at 1 on every run
        files = [c for c in cams if c.is_file]
        fps_in = min((c.fps for c in files), default=30.0)
        times = deque(maxlen=30)
        started, step, last_seqs, last_log = time.time(), 0, None, 0.0
        logger.info("Running. Press Esc in the window, or Ctrl+C here, to stop.")

        while True:
            loop_start = time.perf_counter()
            frames = [c.read() for c in cams]
            if files and all(c.is_file for c in cams) and all(f is None for f in frames):
                logger.info("End of video.")
                break
            seqs = [c.seq for c in cams]
            if all(f is None for f in frames) or seqs == last_seqs:
                if not args.no_window and cv2.waitKey(5) & 0xFF == 27:
                    break
                time.sleep(0.005)  # no new picture yet
                continue
            last_seqs = seqs

            # Files use video time, so results do not depend on computer speed.
            now = started + step / fps_in if files else time.time()
            step += 1
            result = pipeline.process(frames, now)
            image = result.pop("frame")
            times.append(time.perf_counter() - loop_start)
            process_ms = 1000 * sum(times) / len(times)

            recorder.add(image, now)
            for incident in result.pop("incidents"):
                incident["clip"] = recorder.start(incident["type"].lower(), image, now)
                logger.warning("INCIDENT %s", incident)
                if client:
                    client.incident(incident)
            if client:
                client.telemetry({
                    **result, "session": session, "process_ms": round(process_ms, 1),
                    "cameras": [{"id": i + 1, "status": c.status} for i, c in enumerate(cams)]})
                client.frame(image)
            if args.save:
                if writer is None:
                    h, w = image.shape[:2]
                    writer = cv2.VideoWriter(args.save, cv2.VideoWriter_fourcc(*"mp4v"),
                                             fps_in, (w, h))
                writer.write(image)
            if time.time() - last_log > 5:
                last_log = time.time()
                logger.info("people: %d | %.0f ms per frame", result["people_count"], process_ms)
            if not args.no_window:
                cv2.imshow(WINDOW, image)
                if cv2.waitKey(1) & 0xFF == 27:
                    break
            if files and not args.fast:
                time.sleep(max(0.0, 1 / fps_in - (time.perf_counter() - loop_start)))
    except KeyboardInterrupt:
        logger.info("Stopped.")
    finally:
        recorder.close()
        if writer is not None:
            writer.release()
        if client is not None:
            client.close()
        for c in cams:
            c.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        run(parse_args())
    except ValueError as e:
        raise SystemExit(f"Error: {e}")
