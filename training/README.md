# Training the action model

1. Download the [MNNIT dataset](https://data.mendeley.com/datasets/r3yjf35hzr/1) with "Download All" and unzip it, including the zip inside. Keep it outside this project folder.
2. Cut out the shoppers: `.venv\Scripts\python training\prepare_clips.py <Dataset folder> <crops folder>`
3. Test and train: `.venv\Scripts\python training\train_actions.py <crops folder>`
4. Check the full engine: `.venv\Scripts\python training\check_live.py <Dataset folder> <output folder>`

`mnnit.py` holds the hand-made person groups that keep the test fair.
