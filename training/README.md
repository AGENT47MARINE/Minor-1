# Training the hiding model

Run these from the project folder. Keep the data outside it, for example in `C:\Users\<you>\watchr-data`.

1. Download the [MNNIT dataset](https://data.mendeley.com/datasets/r3yjf35hzr/1) with "Download All" and unzip it, including the zip inside.
2. Download the video model (1.5 GB): `.venv\Scripts\python ai-engine\get_video_model.py`
3. Cut out the shoppers and their body points: `.venv\Scripts\python training\prepare_clips.py <Dataset folder> <clips folder> yolov8m-pose.pt`
4. Turn the clips into numbers, about 40 minutes: `.venv\Scripts\python training\train_review2.py <clips folder> <video model folder> features`
5. Test on unseen people, with the same command ending in `video`, `pose`, `yolo` or `random`.
6. Save the model the engine uses, with the same command ending in `save`.
7. Check the full engine: `.venv\Scripts\python training\check_live.py <Dataset folder> <output folder>` (add `0/1 live` to play at normal speed)

| File | Job |
|---|---|
| `mnnit.py` | Hand-made notes on the videos: who appears, where a bag is visible, and when hiding happens |
| `baselines.py` | The Review 1 model parts, kept to compare against |
| `poselift.py`, `test_real_shop.py` | Test the body-pose model on [PoseLift](https://github.com/TeCSAR-UNCC/PoseLift), from a real shop |
| `find_shared_footage.py` | Finds footage that the dataset labels both Normal and Shoplifting |
| `make_demo_gif.py` | Makes the GIF in the main README |

The Review 1 training code is in git commit `88c5d5a`.
