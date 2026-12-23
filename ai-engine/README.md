# AI engine

| File | Job |
|---|---|
| `main.py` | Command line and main loop |
| `pipeline.py` | One step: frames in, annotated picture and measurements out |
| `tracking.py`, `botsort.yaml` | YOLOv8n detection and BoT-SORT tracking |
| `identity_manager.py` | Keeps a person's number after a short gap, using clothing colour |
| `zone_mapping.py`, `auto_calibrator.py` | Zones, time in zone, and drawing zones by mouse |
| `action_model.py`, `action_model.pt` | Hiding model: V-JEPA 2 (used unchanged) plus the small layer we trained |
| `get_video_model.py` | Downloads V-JEPA 2 (1.5 GB) once |
| `theft_detection.py` | Rule-based behaviour score |
| `fire_detection.py` | Rule-based fire and smoke cues |
| `multi_camera.py` | Cameras, video files and the tiled picture |
| `evidence.py`, `backend_client.py` | Incident clips and sending results to the backend |

