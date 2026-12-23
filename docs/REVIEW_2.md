# Review 2: Detecting hidden items

**Project:** detecting theft behaviour in supermarket video
**This review:** a stronger model for hiding an item, and a comparison of full video with body pose

## 1. Result

| Target from Review 1 | Before | Now | Met? |
|---|---|---|---|
| Beat the simple rule "bag visible = hiding" on unseen people | 67% (rule: 71%) | **84%** | Yes |
| Find more items hidden in clothes | 42% | **79%** (26 of 33) | Yes |

The weak point is false alarms: 19 of 71 normal videos are still flagged. At least 7 of those 19 come from wrong labels in the dataset (section 6).

## 2. What changed since Review 1

| | Review 1 | Review 2 |
|---|---|---|
| Describes the video | YOLOv8n, one picture at a time | V-JEPA 2, 3.2 seconds of video at once |
| Trained by us | GRU | One small layer on top of V-JEPA 2 |
| Training labels | Whole video: normal or hiding | When hiding starts and ends in each video |
| Live video | Model runs between frames | Model runs in the background, so the picture does not wait |

**V-JEPA 2** [1] is a video model from Meta. The version we use was already trained on Something-Something v2, a dataset of hand actions such as "putting something into something". We use it unchanged and train only the last layer, because 163 videos are too few to train a large model.

```mermaid
graph LR;
    A[Shop video] --> B["YOLOv8n + BoT-SORT<br/>find and follow people"];
    B --> C["Cut-outs of the person<br/>5 per second"];
    C --> D["V-JEPA 2<br/>reads 3.2 seconds"];
    D --> E["Our trained layer<br/>chance of hiding"];
    E --> F["Dashboard alert<br/>with a clip"];
```

## 3. Data

- **MNNIT Shoplifting Dataset** [2]: the same 163 videos as Review 1 (71 normal, 92 hiding).
- **New: hiding times.** The dataset does not say when hiding happens. We marked the start and end in all 92 hiding videos by eye. Each time can be off by about a second.
- **PoseLift** [3]: body points from a real shop. The original video is not public, so only the body-pose model can be tested on it.

## 4. How we tested

As in Review 1: 8 groups of people, train on 7, test on the eighth, repeat for every group. **The scores for unseen people come from people the model never trained on.** Each model's settings were picked using the training groups only.

All three models used the same videos, hiding times and groups.

## 5. Results

| Model, unseen people | Accuracy | Hiding found | Found in clothes | Normal videos wrongly flagged | AUC |
|---|---|---|---|---|---|
| **Full video, V-JEPA 2 (chosen)** | **84%** | **85 of 92 (92%)** | **79%** | **19 of 71 (27%)** | **0.90** |
| Body pose, 17 points | 57% | 66 of 92 (72%) | 61% | 44 of 71 (62%) | 0.72 |
| Review 1 features, retrained with hiding times | 60% | 54 of 92 (59%) | 24% | 27 of 71 (38%) | 0.71 |
| Review 1 model | 67% | 63 of 92 (68%) | 42% | 25 of 71 (35%) | 0.74 |
| Rule: bag visible | 71% | 59 of 92 (64%) | 0% | 14 of 71 (20%) | 0.72 |

AUC is 1.0 for a perfect model and 0.5 for guessing.

**What this means**

1. **The video model made the difference.** Hiding times alone did not help the old features.
2. **It no longer depends only on bags.** On the 90 videos with no bag visible, AUC rose from 0.58 to 0.85.
3. **Bags still affect it.** It flagged 7 of the 14 normal videos with a bag.
4. **It generalises to new people better.** Mixing the same people into training and testing gives 86%, close to the 84% for new people. In Review 1 the gap was 88% to 67%.
5. **Full video beat body pose.** Body points do not show the item or the bag. Paper [4] found the same on this dataset.

**Body pose in a real shop.** We trained the pose model on MNNIT and tested it on 47 PoseLift videos. AUC was **0.54**, with a likely range of 0.42 to 0.64, so it is no better than guessing. Lab training did not carry over to a real shop for pose. The video model may also get worse in a real shop, and we have not been able to test that.

**Full system.** We ran the complete program on the 22 videos of people kept out of the saved model.

| | Review 1 | Review 2 |
|---|---|---|
| Videos judged correctly | 13 of 22 | **19 of 22** |
| Hiding found | 10 of 16 | **15 of 16** |
| Normal wrongly flagged | 3 of 6 | 2 of 6 |

All 15 correct alerts came during the marked hiding or within 4 seconds after it. We ran it twice, once waiting for every answer and once at normal playing speed, with the same 22 results.

**Speed.** About 57 ms per frame (17 frames per second) on our RTX 5050 laptop. The hiding model needs an NVIDIA GPU; without one the rest of the system still runs.

## 6. Error analysis

We looked at the 26 wrong videos.

**Wrong labels in the dataset.** Some mistakes showed a person clearly hiding an item in a video labelled Normal. We compared all videos of the same people and found that **14 Normal videos contain the same footage as a Shoplifting video**. In 7 of them the shared part includes at least a second of hiding. The model flagged all 7.

![The same footage under two labels](../results/review2/shared_footage.jpg)

*The same moment, labelled Normal in one file and Shoplifting in another. Video: MNNIT dataset, CC BY 4.0, with our captions added.*

Without those 7 videos, the same predictions give **88%** accuracy and 12 of 64 false alarms. We report **84%** as our main result, because we found the label problem after seeing the scores. The check itself compares only the pictures, not the model's answers.

**Other mistakes**

- **Missed (7):** all were items hidden in clothes, mostly small items slipped away with little movement. Four of the seven show the same man.
- **False alarms (12):** six show a person with a bag. Most of the others show a person handling items close to the body.
- **Live system:** one person walked out of view while hiding the item, so there was not enough video to judge.

## 7. Demo

Run `demo.bat` and pick a clip. Option 2 is a video that Review 1 missed and Review 2 finds. The [preparation notes](REVIEW_2_PREP.md) say what to show and say.

The clips were picked as clear examples. Quote 84%, not the demo.

## 8. Limits

- One lab room, about ten people and staged actions. Real shops will be harder: one paper [5] reports 88 on staged theft and 61 on real theft.
- 27% of normal videos wrongly flagged is too many for a busy shop.
- Person groups, bag labels and hiding times were judged by eye, by one marker.
- 163 videos is small, and some share footage, so scores could shift by several points.
- A person must be close, not cut off at the side, and in view for about 4 seconds.

## 9. Next: Review 3

- Add eating and throwing, using HMDB51 (and NTU RGB+D 120 if access is granted).
- Check whether V-JEPA 2 can be reused for them with new small layers.

## References

1. Assran et al. *V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning.* 2025. https://arxiv.org/abs/2506.09985. Model: `facebook/vjepa2-vitl-fpc16-256-ssv2`
2. MNNIT Shoplifting Dataset (2022), CV Laboratory, MNNIT Allahabad, CC BY 4.0. https://doi.org/10.17632/r3yjf35hzr.1
3. Rashvand et al. *Exploring Pose-Based Anomaly Detection for Retail Security.* WACV Workshops, 2025. https://arxiv.org/abs/2501.06591
4. Ricci, Biondi, Del Bimbo. *Video Representation and Temporal Modeling for Shoplifting Detection in Retail Environments.* 2026. https://arxiv.org/abs/2612.05594
5. Yao et al. *From Offline to Periodic Adaptation for Pose-Based Shoplifting Detection in Real-world Retail Security.* 2026. https://arxiv.org/abs/2603.04723

All scores are in `results/review2/`.
