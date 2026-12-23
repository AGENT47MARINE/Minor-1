# Review 2: how to present it

## The day before

- [ ] Plug the laptop in, run `demo.bat` and play options 1 to 5. Each clip takes about 20 seconds to start.
- [ ] Open `results/review2/shared_footage.jpg` in case the demo fails.
- [ ] Watch a few hiding videos and compare them with `hiding_times()` in `training/mnnit.py` (numbers are fifths of a second). You should be able to explain and defend these times.
- [ ] Read paper [4] in the [report](REVIEW_2.md). It is the closest work to ours.
- [ ] Try the webcam (option 6) only if you want to show it. It has not been tested.

## What to say

1. **Last time:** 67% on new people, worse than a simple bag rule (71%).
2. **What we changed:** a video model that already knows hand actions, and labels for when hiding happens.
3. **Result:** 84% on new people. Items hidden in clothes: 79% found, up from 42%.
4. **Comparison:** full video beat body pose, 84% to 57%.
5. **Dataset problem:** 14 Normal videos share footage with Shoplifting videos, and 7 of them show hiding.
6. **Still weak:** 27% of normal videos are flagged, and it is not tested on real shop video.
7. **Next:** eating and throwing.

## Demo order

Start `demo.bat`, wait about 15 seconds, then open http://localhost:8080/dashboard/threat-monitor.

| Option | Shows | Say |
|---|---|---|
| 1 | Hiding in a bag, found | "The model never saw this person in training." |
| 2 | Hiding in clothes, found | "Review 1 missed this same video." |
| 3 | Normal shopping, no alert | "It does not flag everyone." |
| 4 | False alarm | "About a quarter of normal videos are still flagged." |
| 5 | Hiding missed | "He walks out of view, so there is not enough video to judge." |

Say that these clips were chosen as clear examples. Close the two minimised windows when you finish.

## Questions you may get

**Did you train V-JEPA 2?**
No. Meta trained it. We use it unchanged and trained the last layer on 163 videos, with our own hiding times.

**Then what is your own work?**
The hiding times, the test on unseen people, the comparison with body pose, finding the label errors, and the live system.

**Why 84% and not 88%?**
88% leaves out 7 wrongly labelled videos. We found them after seeing the scores, so 84% is the fair main number.

**Why did body pose do badly?**
Body points do not show the item or the bag. A paper on the same dataset found the same.

**Will it work in a real shop?**
Not known. The pose model scored no better than guessing on real shop data. The video model could not be tested because that shop's video is not public.

**Can it run live?**
Yes, at about 17 frames per second on this laptop. It needs an NVIDIA GPU.

**Does it accuse people?**
No. It shows staff a clip, and a person decides.
