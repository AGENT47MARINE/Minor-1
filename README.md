# Watchr AI

Watchr AI watches shop camera video and points out moments where someone may be **hiding an item** in their clothes or bag. It saves a short clip and shows it on a dashboard, so staff can check. It runs on one computer, and video stays there unless you set up outside alerts.

<p align="center"><img src="results/demo.gif" width="480" alt="The system follows shoppers. Its box turns red when it thinks a person is hiding an item."></p>

*Real output on people the model never trained on. These clips were picked as clear examples. Video: [MNNIT dataset](https://doi.org/10.17632/r3yjf35hzr.1), CC BY 4.0, with our labels added.*

## Results so far

Tested on 163 staged videos, always on people the model had never seen:

| | Review 1 | Review 2 (now) |
|---|---|---|
| Accuracy | 67% | **84%** |
| Hiding videos found | 68% | **92%** |
| Items hidden in clothes found | 42% | **79%** |
| Normal videos wrongly flagged | 35% | 27% |

It has not been tested on real shop video. Read more in the [Review 2 report](docs/REVIEW_2.md), the [Review 1 report](docs/REVIEW_1.md) and the [project plan](docs/PROJECT_PLAN.md). Eating and throwing come next, in Review 3.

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
5. **The action model** watches each person for a few seconds and scores whether they are hiding an item. It uses V-JEPA 2, a video model from Meta, with a last layer trained by us.
6. **Fire and smoke rules** look for flame colours, flicker and moving haze.

## Run it

You need Windows, [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org). Hiding detection needs an NVIDIA GPU; the rest also runs without one.

1. Run `setup.bat` once. It downloads about 5 GB, including the 1.5 GB video model.
2. Run `start_watchr.bat`, then open http://localhost:8080.

| Command | What it does |
|---|---|
| `start_watchr.bat` | Uses the webcam |
| `demo.bat` | Review demo menu (needs the MNNIT videos, see `training/README.md`) |
| `start_watchr.bat --calibrate` | Lets you draw zones first |
| `start_watchr.bat --source shop.mp4 --loop` | Uses a video file |
| `start_watchr.bat --source 0 rtsp://...` | Uses several cameras (up to 4) |

Until you draw zones, the zone rules are off. Tracking and the action model still work.

## Speed

Run `python benchmark.py` to measure it on your computer. The time covers the whole pipeline, not just YOLO.

Measured on our laptop. The GPU row includes hiding detection, on a real video with up to 3 people. The CPU row is older and has no hiding detection.

| Device | Average | 95th percentile |
|---|---|---|
| NVIDIA RTX 5050 Laptop GPU | 57 ms (about 17 frames per second) | 83 ms |
| CPU only | 177 ms (about 6 frames per second) | 205 ms |

## Tests

```
.venv\Scripts\python -m pytest tests
```

The tests run real YOLO on real photos and check that boxes match the people, IDs stay the same, and no boxes remain after people leave. They also cover the action model's timing, saved clips, zones, behaviour rules and the backend.

## Limits

- **The action model still makes mistakes.** In our tests it missed 8% of hiding videos and wrongly flagged 27% of normal ones. It has only seen staged videos from one lab.
- **Behaviour flags are hand-written rules.** They mean "check the clip", not "this person stole something".
- **Fire and smoke cues are also rules.** Large moving grey or orange areas can trigger them. They do not replace a smoke alarm.
- **IDs can switch** when people block each other or dress alike, so visitor totals are approximate.
- Tell people they are being recorded, and follow local privacy law.

## Credits

[MNNIT Shoplifting Dataset (2022)](https://doi.org/10.17632/r3yjf35hzr.1), CC BY 4.0, for the training videos and the pictures in `results/`.

[V-JEPA 2](https://huggingface.co/facebook/vjepa2-vitl-fpc16-256-ssv2) by Meta (MIT) for the video model, and [PoseLift](https://github.com/TeCSAR-UNCC/PoseLift) for real-shop body-pose data.

[Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) (AGPL-3.0) for the model, tracker and sample photos.
