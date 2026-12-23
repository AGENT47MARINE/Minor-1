# Watchr AI

Watchr AI finds and follows people in shop camera video. It measures how long they spend in each zone and flags situations for staff to check. It runs on one computer, and video stays on that computer.

![Real YOLOv8 output on a sample photo](results/sample_1.jpg)

*Real engine output, made with `python create_assets.py`.*

> **Review 1:** a first model that tells normal shopping from hiding an item is **67% accurate on people it has never seen**. See the [Review 1 report](docs/REVIEW_1.md) and the [project plan](docs/PROJECT_PLAN.md).

## How it works

```mermaid
graph LR;
    A["Webcam, IP camera or video"] --> B["YOLOv8n<br/>finds people"];
    B --> C["BoT-SORT<br/>gives each a stable ID"];
    C --> D["Zones<br/>shelf, billing, exit"];
    D --> E["Behaviour rules"];
    C --> I["Action model<br/>normal or hiding"];
    I --> G;
    A --> F["Fire and smoke rules"];
    E --> G["Flask backend"];
    F --> G;
    G --> H["React dashboard"];
```

1. **YOLOv8n** looks at each frame and returns a box and a confidence for every person. It is pretrained on the COCO dataset; we have not fine-tuned it.
2. **BoT-SORT** links the boxes between frames, so each person keeps one number.
3. **Zones** are rectangles you draw. The person's feet decide which zone they are in.
4. **Behaviour rules** add up simple signals. Someone is flagged only if they visit a shelf and then reach the exit without stopping at billing.
5. **The action model** watches each person for a few seconds and scores whether they are hiding an item. We trained this part.
6. **Fire and smoke rules** look for flame colours, flicker and moving haze.

## Run it

You need Windows, [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org). An NVIDIA GPU helps but is optional.

1. Run `setup.bat` once.
2. Run `start_watchr.bat`, then open http://localhost:8080.

| Command | What it does |
|---|---|
| `start_watchr.bat` | Uses the webcam |
| `demo_review1.bat` | Review 1 demo menu (needs the MNNIT videos, see `training/README.md`) |
| `start_watchr.bat --calibrate` | Lets you draw zones first |
| `start_watchr.bat --source shop.mp4 --loop` | Uses a video file |
| `start_watchr.bat --source 0 rtsp://...` | Uses several cameras (up to 4) |

Until you draw zones, the zone rules are off. Tracking and the action model still work.

## Speed

Run `python benchmark.py` to measure it on your computer. The time covers the whole pipeline, not just YOLO.

Measured before the action model was added, on our laptop with a sample photo and up to 3 people:

| Device | Average | 95th percentile |
|---|---|---|
| NVIDIA RTX 5050 Laptop GPU | 49 ms (about 20 frames per second) | 69 ms |
| CPU only | 177 ms (about 6 frames per second) | 205 ms |

## Tests

```
.venv\Scripts\python -m pytest tests
```

The tests run real YOLO on real photos and check that boxes match the people, IDs stay the same, and no boxes remain after people leave. They also cover zones, behaviour rules and the backend.

## Limits

- **The action model is an early version.** It misses about a third of hiding and wrongly flags about a third of normal videos. It has only seen staged videos from one lab.
- **Behaviour flags are hand-written rules.** They mean "check the clip", not "this person stole something".
- **Fire and smoke cues are also rules.** Large moving grey or orange areas can trigger them. They do not replace a smoke alarm.
- **IDs can switch** when people block each other or dress alike, so visitor totals are approximate.
- Tell people they are being recorded, and follow local privacy law.

## Credits

[MNNIT Shoplifting Dataset (2022)](https://doi.org/10.17632/r3yjf35hzr.1), CC BY 4.0, for the training videos and the pictures in `results/review1`.

[Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) (AGPL-3.0) for the model, tracker and sample photos.
