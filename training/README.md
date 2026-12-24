# Training the action models

Run these from the project folder. Keep the data outside it, for example in `C:\Users\<you>\watchr-data`.

## Hiding (Review 2)

1. Download the [MNNIT dataset](https://data.mendeley.com/datasets/r3yjf35hzr/1) with "Download All" and unzip it, including the zip inside.
2. Download the video model (1.5 GB): `.venv\Scripts\python ai-engine\get_video_model.py`
3. Cut out the shoppers and their body points: `.venv\Scripts\python training\prepare_clips.py <Dataset folder> <clips folder> yolov8m-pose.pt`
4. Turn the clips into numbers, about 40 minutes: `.venv\Scripts\python training\train_review2.py <clips folder> <video model folder> features`
5. Test on unseen people, with the same command ending in `video`, `pose`, `yolo` or `random`.
6. Save the model the engine uses, with the same command ending in `save`.
7. Check the full engine: `.venv\Scripts\python training\check_live.py <Dataset folder> <output folder>` (add `0/1 live` to play at normal speed)

## Eating and throwing (Review 3)

1. Download the [Charades annotations](https://prior.allenai.org/projects/charades) and unzip them into `<charades folder>\labels`. Read the licence first: academic, non-commercial, and the videos may not be passed on.
2. Download the 1,860 videos we use (3.2 GB): `.venv\Scripts\python training\charades.py <charades folder>`
3. Turn them into numbers, about 2.5 hours: `.venv\Scripts\python training\train_review3.py <charades folder> features`
4. Test on unseen people, with the same command ending in `test`.
5. Save the two layers the engine uses, with the same command ending in `save`. Hiding is kept.
6. See which alerts each kind of video raises, with the same command ending in `table <Review 2 clips folder>`.
7. Test on [HMDB51](https://serre.lab.brown.edu/hmdb51.html): `.venv\Scripts\python training\test_hmdb51.py <HMDB51 clips folder> <charades folder>`
8. Check the full engine: `.venv\Scripts\python training\check_live.py <charades folder> <output folder>`

## Files

| File | Job |
|---|---|
| `charades.py` | Which Charades videos we use, and their download |
| `compare_views.py` | Tests whether a close-up of the upper body helps. It did not |
| `mnnit.py` | Hand-made notes on the videos: who appears, where a bag is visible, and when hiding happens |
| `baselines.py` | The Review 1 model parts, kept to compare against |
| `poselift.py`, `test_real_shop.py` | Test the body-pose model on [PoseLift](https://github.com/TeCSAR-UNCC/PoseLift), from a real shop |
| `find_shared_footage.py` | Finds footage that the dataset labels both Normal and Shoplifting |
| `make_demo_gif.py` | Makes the GIF in the main README |

The Review 1 training code is in git commit `f2e70f4`.
