# Review 1: Foundation

**Project:** detecting theft behaviour in supermarket video
**This review:** follow each person, and tell **normal shopping** from **hiding an item**

## 1. Problem and goal

Shops have many cameras but too few people to watch them. Hiding an item takes only about four seconds [1] and looks a lot like normal shopping. We want to find these moments and show the clip to staff. The system flags behaviour for a person to check; it does not decide that someone is a thief.

The four-review plan is in [PROJECT_PLAN.md](PROJECT_PLAN.md).

## 2. Related work

Results are as each paper reports them. They use different data and measures, so they cannot be ranked against each other or against ours.

| # | Paper | Method | Data | Reported result |
|---|---|---|---|---|
| 1 | Ricci et al., 2026 | Video model V-JEPA2 with a trained scorer, compared with body pose | 707 videos, 3 sources, including MNNIT | On MNNIT: AUC 0.85 for video, 0.51 for pose |
| 2 | Yao et al., 2026 (RetailS) | Body pose, updated regularly | Real shop, 6 cameras, plus staged theft | AUC 88 on staged theft, 61 on real theft (out of 100) |
| 3 | Rashvand et al., 2025 (PoseLift) | Body-pose anomaly detection | Real shop, 43 theft videos | Best AUC 67 |
| 4 | Rashvand et al., 2025 (Shopformer) | Transformer on body pose | PoseLift | AUC 69 |
| 5 | Ansari and Singh, 2021 | Inception V3 + LSTM, appearance and motion | Own lab videos | Accuracy up to 91% |
| 6 | Ansari and Singh, 2022 (ESAR) | Two-stream CNN + LSTM | Own lab videos | Accuracy up to 90% |
| 7 | Muneer et al., 2023 | Inception V3 + BiLSTM | 900 clips, own dataset | Accuracy 81% |
| 8 | Kirichenko et al., 2022 | CNN + GRU | UCF-Crime | Accuracy 93% |
| 9 | Martínez-Mascorro et al., 2020 | 3D CNN on behaviour before the theft | UCF-Crime | Average accuracy 75% |
| 10 | Benschop et al., 2025 | Vision-language models without training | UCF-Crime, RWF-2000 | Judged not yet reliable enough for complex surveillance |

**What we take from this**

- Staged data gives much better scores than real theft (2).
- Full video beat body pose on the dataset we use (1). We will test this ourselves in Review 2.
- We found no paper here about eating products in the shop.

Papers 5 to 8 were read as abstracts only. Read them in full before citing details.

## 3. System design

```mermaid
graph LR;
    A[Shop video] --> B["YOLOv8n<br/>find people"];
    B --> C["BoT-SORT<br/>follow each person"];
    C --> D["Cut-outs of the person<br/>5 per second"];
    D --> E["YOLOv8n backbone<br/>describe each cut-out"];
    E --> F["GRU, trained by us<br/>reads 3.2 seconds"];
    F --> G["Dashboard alert<br/>with a clip"];
    F -.-> H["Eating and throwing<br/>Review 3"];
    H -.-> I["Full theft sequence<br/>Review 4"];
```

Solid lines work now. YOLOv8n and BoT-SORT are existing tools. The action model (GRU) is the part we trained.

An alert needs about 4 seconds of video of a person. People who are far away or cut off at the side of the picture are not judged, because the training videos contain none.

## 4. Dataset

**MNNIT Shoplifting Dataset (2022)**, CV Laboratory, MNNIT Allahabad, CC BY 4.0, [doi:10.17632/r3yjf35hzr.1](https://doi.org/10.17632/r3yjf35hzr.1).

| | Normal | Hiding | Total |
|---|---|---|---|
| Downloaded | 90 | 92 | 182 |
| Exact copies removed | 3 | 0 | 3 |
| Nobody shopping, removed | 16 | 0 | 16 |
| **Used** | **71** | **92** | **163** |

Problems we found by looking at the videos:

- It was filmed at a table in a lab, not in a shop.
- The same few people appear in both classes.
- A bag is visible in 59 of 92 hiding videos but only 14 of 71 normal ones, so a model could learn "bag" instead of "hiding".
- The labels say whether a video contains hiding, but not when.

## 5. How we tested

We sorted the videos into 8 groups by who appears, judged by eye from clothing. We trained on 7 groups and tested on the eighth, then repeated this for every group. **Every score below comes from people the model had never seen.** Settings were chosen before testing and not adjusted afterwards.

One error was corrected during the work. Some cut-outs showed a person sitting in the background instead of the shopper. We fixed this and repeated all training and testing. The accuracy went from 68% to 67%; the 67% is the valid figure.

## 6. Results

| Test | Accuracy | Hiding found | Normal videos wrongly flagged | AUC |
|---|---|---|---|---|
| **Our model, unseen people** | **67%** | **63 of 92 (68%)** | **25 of 71 (35%)** | **0.74** |
| Simple rule: "bag visible = hiding" | 71% | 59 of 92 (64%) | 14 of 71 (20%) | 0.72 |
| Always say "hiding" | 56% | 92 of 92 | 71 of 71 | 0.50 |
| Our model, same people in training and testing | 88% | 81 of 92 (88%) | 9 of 71 (13%) | 0.93 |

AUC is 1.0 for a perfect model and 0.5 for guessing.

**What this means**

1. **The model learned something, but not enough.** It beats guessing. It does not beat the simple bag rule on accuracy.
2. **It relies on bags.** It found 83% of hiding with a bag visible, but only 42% of hiding in clothes.
3. **Testing on the same people is misleading.** It would have let us claim 88%. The true figure for new people is 67%.

![Two correct results and two mistakes](../results/review1/examples.jpg)

*Results from the full system on people it never trained on. Video: MNNIT dataset, CC BY 4.0, with our labels added.*

**Full system check.** We ran the complete program on the 22 videos kept out of the saved model. It was right on 13: it found 10 of 16 hiding videos and wrongly flagged 3 of 6 normal ones. It took about 32 ms per video frame on an RTX 5050 laptop, with two copies running at once and fire detection off.

All scores are in `results/review1/`.

## 7. Demo

Run `demo_review1.bat` from commit `88c5d5a` and pick a clip: hiding found, normal shopping, a false alarm, or hiding missed. The [preparation notes](REVIEW_1_PREP.md) say what to show and say.

These demo videos were picked as clear examples. Say so, and quote 67%, not the demo.

## 8. Limits

- One room, about ten people and staged actions. It will probably do worse in a real shop.
- Person groups and "bag visible" were judged by eye.
- 163 videos is small, so the scores could shift by several points with other data.

## 9. Next: Review 2

- Replace the YOLO features with a model pretrained on human actions.
- Compare it with body pose.
- Mark when hiding starts and ends in each video.
- **Targets:** beat the 71% bag rule on unseen people, and find more than 42% of hiding in clothes.

## References

1. Ricci, Biondi, Del Bimbo. *Video Representation and Temporal Modeling for Shoplifting Detection in Retail Environments.* 2026. https://arxiv.org/abs/2612.05594
2. Yao et al. *From Offline to Periodic Adaptation for Pose-Based Shoplifting Detection in Real-world Retail Security.* IEEE Internet of Things Journal, 2026. https://arxiv.org/abs/2603.04723
3. Rashvand et al. *Exploring Pose-Based Anomaly Detection for Retail Security.* WACV Workshops, 2025. https://arxiv.org/abs/2501.06591
4. Rashvand et al. *Shopformer.* CVPR Workshops, 2025. https://arxiv.org/abs/2504.19970
5. Ansari, Singh. *An expert video surveillance system to identify and mitigate shoplifting in megastores.* Multimedia Tools and Applications, 2021. https://doi.org/10.1007/s11042-021-11438-2
6. Ansari, Singh. *ESAR, An Expert Shoplifting Activity Recognition System.* Cybernetics and Information Technologies 22(1), 2022.
7. Muneer et al. *Shoplifting Detection Using Hybrid Neural Network CNN-BiLSTM and Development of Benchmark Dataset.* Applied Sciences 13(14), 2023. https://doi.org/10.3390/app13148341
8. Kirichenko et al. *Detection of Shoplifting on Video Using a Hybrid Network.* Computation 10(11), 2022. https://doi.org/10.3390/computation10110199
9. Martínez-Mascorro et al. *Suspicious Behavior Detection on Shoplifting Cases for Crime Prevention by Using 3D Convolutional Neural Networks.* 2020. https://arxiv.org/abs/2005.02142
10. Benschop et al. *Evaluation of Vision-LLMs in Surveillance Video.* 2025. https://arxiv.org/abs/2510.23190
