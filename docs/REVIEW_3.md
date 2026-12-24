# Review 3: Eating and throwing

**Project:** detecting theft behaviour in supermarket video
**This review:** two more actions, eating and throwing, added to hiding

## 1. Result

| Target | Result | Met? |
|---|---|---|
| Recognise throwing | 60% found, 3% of normal shopping videos wrongly flagged. **Raises an alert** | Partly |
| Recognise eating | 67% found, but **41% of normal shopping videos wrongly flagged**. Shown as experimental, no alert | Not yet |
| Keep hiding as good as in Review 2 | Same 19 of 22 videos right in the full program | Yes |
| Tell normal, hiding, eating and throwing apart | Works within one kind of video, not across shop and home videos (section 5) | Partly |

The main lesson: eating learned from home videos does not carry over to a shop. Shoppers often hold a product near their face to read it, and to the model that looks like eating.

![Normal shoppers reading products, wrongly shown as eating](../results/review3/reading_looks_like_eating.jpg)

*Normal shopping that the model takes for eating. Video: MNNIT dataset, CC BY 4.0, with our caption added.*

## 2. What we built

The video model from Review 2, V-JEPA 2 [1], is used again without changes. We trained one new small layer for each action. All three layers share the same video model, so the new actions add almost no time.

```mermaid
graph LR;
    A["Cut-outs of the person<br/>3.2 seconds"] --> B["V-JEPA 2<br/>unchanged"];
    B --> C["Hiding layer<br/>Review 2"];
    B --> D["Throwing layer<br/>new"];
    B --> E["Eating layer<br/>new"];
    C --> F["Alert with a clip"];
    D --> F;
    E --> G["Shown on screen only"];
```

## 3. Data

| Dataset | Used for | What it shows |
|---|---|---|
| **Charades** [2] | Training and main test | People at home, with the time of every action |
| **HMDB51** [3] | Second test, never trained on | Short clips from films and the web |
| **MNNIT** [4] | False alarms while shopping | The 163 videos from Review 2 |

From Charades we used 1,860 videos:

| | Eating | Throwing | Neither | People |
|---|---|---|---|---|
| Training | 500 | 500 | 500 | 135 |
| Test | 120 | 120 | 120 | 35 |

No person appears in both halves. Half of the "neither" videos show actions that look similar, such as drinking, holding food or opening a bag. Some videos contain both actions, so the test has 128 videos with eating and 131 with throwing.

We found no public videos of people eating in a shop.

## 4. Results on people the model never saw

| 360 home videos | Eating | Throwing |
|---|---|---|
| Found | **86 of 128 (67%)** | **78 of 131 (60%)** |
| Other videos wrongly flagged | 42 of 232 (18%) | 50 of 229 (22%) |
| Accuracy | 77% | 71% |
| AUC (likely range) | 0.75 (0.68 to 0.83) | 0.73 (0.68 to 0.81) |

AUC is 1.0 for a perfect model and 0.5 for guessing.

**How we tested.** Model settings were chosen on training people only. The alarm level needs whole videos, so we split the test people into 5 groups and judged each group with a level chosen on the other four. We measured the test people twice: once with about half of the training videos (55% and 60% found), and once with all of them. We had decided beforehand to report the second.

**Second dataset, HMDB51.** AUC is **0.89** for eating and 0.86 for throwing. Eating is hardest to separate from smoking and drinking (0.78 each). The throwing score says less, because the "throw" clips we looked at mostly show sport.

**Where it goes wrong**

- **Drinking looks like eating:** 18 of the 35 videos with drinking but no eating were flagged.
- **Person not in view:** in 51 of the 360 videos the person is not clearly visible for long enough. Eating or throwing in them counts as missed. Without them, 78% of eating and 70% of throwing is found.

## 5. Can it tell the actions apart?

Share of videos in which each action was detected:

| Kind of video | Hiding | Eating | Throwing |
|---|---|---|---|
| Shop: normal (71) | 27% | **41%** | 3% |
| Shop: hiding (92) | **92%** | 15% | 10% |
| Home: eating (128) | 63% | **67%** | 16% |
| Home: throwing (131) | 73% | 20% | **60%** |
| Home: neither (120) | 53% | 23% | 31% |

1. **Eating is not ready for a shop.** An alarm level strict enough for 10% false alarms while shopping would find only 45% of eating.
2. **Throwing works better in a shop** than at home: 2 false alarms in 71 normal videos.
3. **Hiding alerts only suit shop-like scenes.** At home, where people handle their own things, more than half of the videos raise one.

This is why eating never raises an alert in the live program.

## 6. Full program

We ran the complete program on videos of people the saved models never saw.

| | Result |
|---|---|
| Hiding, 22 shopping videos | 19 right, the same three mistakes as in Review 2 |
| Throwing, false alerts on those 22 videos | 4 (three of them during hiding videos) |
| Throwing, 30 home videos | Alert in 4 of the 11 with throwing, and in 1 of the other 19 |
| Eating shown on screen, same 30 videos | 3 of the 10 with eating, and 4 of the other 20 |

In three of those four videos the alert came at the marked throw. In the fourth it came at another moment.

**The full program finds less than the test in section 4.** It judges only people who are close to the camera and not cut off at the side, and 10 of the 30 home videos never meet that. Where both judged the same moments, their scores agree.

**Speed.** About 32 ms per frame on our RTX 5050 laptop, and 45 to 50 ms while also sending video to the dashboard. We also fixed a fault from Review 2: the picture used to stop for about half a second each time the action model ran. The longest wait is now about 0.14 seconds, and the model's answers are unchanged.

## 7. What we tried that did not help

**A close-up of the upper body.** We thought the hands were too small in the picture. We compared it on 400 training videos, with the rule for accepting it fixed in advance:

| View | Average AUC |
|---|---|
| Whole person (kept) | 0.762 |
| Upper body only | 0.741 |
| Both together | 0.766 |

The gain is within chance, so we kept the simpler model.

**A larger trained layer** did worse in a quick trial on training people (AUC 0.74 against 0.77 for eating).

## 8. Limits

- Eating and throwing were learned at home. They have not been tested on people eating or throwing things in a shop.
- "Throwing" covers any item, such as clothes, a bag or a book. We have no data for dropping a food packet.
- The full-program test is small: 22 shopping and 30 home videos.
- Charades is for academic, non-commercial use, and its videos may not be passed on. None are in this repository.

## 9. Next: Review 4

- **Record our own shop-style clips:** eating, dropping the packet, and reading a product. This is the most useful next step for eating.
- Join the steps: item picked up, then hidden or eaten, then no billing.
- Final test on videos not used before.

## References

1. Assran et al. *V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning.* 2025. https://arxiv.org/abs/2506.09985
2. Sigurdsson et al. *Hollywood in Homes: Crowdsourcing Data Collection for Activity Understanding.* ECCV 2016. https://arxiv.org/abs/1604.01753
3. Kuehne et al. *HMDB: A Large Video Database for Human Motion Recognition.* ICCV 2011. https://serre.lab.brown.edu/hmdb51.html
4. MNNIT Shoplifting Dataset (2022), CV Laboratory, MNNIT Allahabad, CC BY 4.0. https://doi.org/10.17632/r3yjf35hzr.1

The test scores are in `results/review3/`.
