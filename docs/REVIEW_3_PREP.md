# Review 3: how to present it

## The day before

- [ ] Plug the laptop in and close other programs that use the GPU, such as Ollama.
- [ ] Run `demo.bat` and play options 1, 7, 8 and 9. Each clip takes about 20 seconds to start.
- [ ] Open `results/review3/reading_looks_like_eating.jpg` in case the demo fails.
- [ ] Read sections 4 and 5 of the [report](REVIEW_3.md). Most questions will come from there.
- [ ] Do not share the home videos or screenshots of them. The Charades licence does not allow it.

## What to say

1. **Last time:** hiding, 84% right on new people.
2. **New:** eating and throwing, learned from 1,500 home videos and tested on 35 new people.
3. **Throwing:** 60% found, and only 3% of normal shopping videos wrongly flagged. It raises an alert.
4. **Eating:** 67% found, but 41% of normal shopping videos wrongly flagged. It is shown as experimental and raises no alert.
5. **Why:** shoppers hold products near their face to read them, which looks like eating.
6. **What we learned:** the training videos must look like the place where the system is used.
7. **Next:** our own shop-style recordings, then the full sequence.

## Demo order

Start `demo.bat`, wait about 15 seconds, then open http://localhost:8080/dashboard/threat-monitor.

| Option | Shows | Say |
|---|---|---|
| 1 | Hiding in a bag, found | "Hiding still works as in Review 2." |
| 7 | Throwing, found | "A new action. The model never saw this person." |
| 8 | Eating, shown but no alert | "It recognises eating, but we mark it experimental." |
| 9 | Shopper reading a product, shown as eating | "This mistake is why eating raises no alert." |

In option 7 a **hiding alert also appears** a few seconds later. That is a false alarm: hiding alerts misfire in home videos. Say so before someone asks.

Say that these clips were chosen as clear examples. Close the two minimised windows when you finish.

## Questions you may get

**Why is 60% enough for an alert?**
It misses many throws, but it rarely disturbs staff: 2 false alarms in 71 normal shopping videos. In the full live program it found fewer, 4 of 11, because it skips people who are far away or cut off.

**Why not just make the eating alarm stricter?**
To get down to 10% false alarms while shopping, it would find only 45% of eating.

**Why use home videos?**
We found no public videos of people eating in a shop. Charades is large and marks the time of each action.

**Did you train the video model?**
No. Meta trained V-JEPA 2. We trained one small layer per action.

**How do you know it works on new people?**
The 35 test people are not in the training videos. We also tested on a second dataset, HMDB51: 0.89 for eating, where 0.5 is guessing and 1.0 is perfect.

**What did you try that failed?**
A close-up of the upper body. The gain was within chance, so we left it out.

**What would fix eating?**
Shop-style recordings of people eating, and of people reading products.

**Does it accuse people?**
No. It shows staff a clip, and a person decides.
