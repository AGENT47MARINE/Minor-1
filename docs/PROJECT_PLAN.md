# Project plan: theft-behaviour detection in supermarket video

**Goal:** given shop camera video, find moments where a person hides an item, or opens and eats it and throws the packet away, and show the clip to staff. The system flags behaviour for a person to check. It does not decide that someone is a thief.

| Review | What we build | What we show | Public dataset |
|---|---|---|---|
| **1. Foundation** | Person tracking and a simple first model: normal vs hiding | Tracking and action demo, first measured results | MNNIT Shoplifting Dataset (2022) |
| **2. Hiding items** | Stronger model; body pose compared with full video | Improvement over Review 1 and an error analysis | MNNIT; PoseLift (body-pose data from a real shop) |
| **3. Eating and throwing** | Two more actions | Normal, hiding, eating and throwing told apart | Charades (home videos with the time of each action); HMDB51 as a second test |
| **4. Final system** | Item picked, then hidden or eaten, packet thrown, no billing | Shop video in, alerts with clips out; final accuracy and false alarms | Kaggle "shoplifting dataset 2.0" as an unseen final test |

## Known gaps

- No public dataset found for opening or dumping a **wrapper**. "Throw" is the closest class.
- No public video found of the whole eating sequence. Steps are detected separately and joined with rules.
- Charades was filmed in homes and HMDB51 comes from films and web video, not shop cameras. Review 3 showed that this matters: reading a product is often mistaken for eating.
- No public video found of people eating in a shop. Our own recordings would fill this gap.
- The Kaggle dataset has no clear licence. Check with the guide before using it.
- NTU RGB+D 120 was not used. It must be requested through the college with a faculty supervisor.

## How the system works

```mermaid
graph LR;
    A[Shop video] --> B["YOLOv8n + BoT-SORT<br/>find and follow each person"];
    B --> C["Cut out a short clip<br/>around the person"];
    C --> D["Action model<br/>(trained by us)"];
    D --> E["Sequence rules<br/>zones and billing"];
    E --> F[Dashboard: clip for staff to check];
```
