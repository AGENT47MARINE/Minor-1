# Review 1: how to present it

> These notes are for the Review 1 version, git commit `88c5d5a`. `demo.bat` now runs the Review 2 model.

## The day before

- [ ] Run `demo_review1.bat` on the laptop you will use, and play options 1 to 4.
- [ ] If you want to show the webcam, try option 5. It has not been tested, and the action model has only seen side-on, nearly full-body views.
- [ ] Keep `results/review1/examples.jpg` open in case the demo fails.
- [ ] Read papers 5 to 8 in the [report](REVIEW_1.md). Only their summaries have been read so far.
- [ ] Ask your guide about access to NTU RGB+D 120 for Review 3.

## What to say

1. **Problem.** Staff cannot watch every camera, and hiding an item takes seconds.
2. **Goal.** Flag possible theft behaviour and show staff the clip. A person decides.
3. **Plan.** Review 1 foundation, Review 2 better hiding detection, Review 3 eating and throwing, Review 4 the full sequence.
4. **System.** YOLOv8n finds people, BoT-SORT follows them, and our trained model reads 3.2 seconds of movement.
5. **Data.** 163 videos from MNNIT, after removing copies and videos where nobody shops.
6. **Result.** 67% on people the model has never seen.
7. **Next.** Beat the 71% bag rule in Review 2.

## Demo order

Start `demo_review1.bat`, wait about 15 seconds, then open http://localhost:8080/dashboard/threat-monitor.

| Option | Shows | Say |
|---|---|---|
| 1 | Hiding found, with a saved clip | "The model never saw this person in training." |
| 2 | Normal shopping, no alert | "It does not flag everyone." |
| 3 | False alarm | "It wrongly flags about a third of normal videos." |
| 4 | Hiding missed | "It is weak when items go into clothes." |

Say that these clips were chosen as clear examples. Close the two minimised windows when you finish.

## Questions you may get

**Did you just use YOLO?**
YOLO and the tracker are existing tools. We trained the model that decides between normal and hiding.

**Why only 67%?**
We test on people the model has never seen. With the same people in training and testing it shows 88%, but that would not hold up on new people.

**A simple bag rule gets 71%. Why use your model?**
On accuracy, the rule is better today. It cannot find items hidden in clothes unless a bag is also visible, and it does not say when hiding happens. Beating it is the target for Review 2.

**Will it work in a real shop?**
Not tested. The data was staged in a lab. A 2026 paper saw its score fall from 88 on staged theft to 61 on real theft.

**What about privacy?**
It does not use face recognition. Clips stay on this computer unless outside alerts are set up. Staff make the decision.

**Why not body pose?**
One paper found full video much better than pose on this dataset. We will test both in Review 2.
