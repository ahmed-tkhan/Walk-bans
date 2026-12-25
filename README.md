# Walk-bans

Glasses that look like a Wayfarer, record video at the press of a button and play music from a phone. Everything is on the head: no belt pack, no cable, no app, no account.

![The frame, drawn by computer](designs/glasses-frame/pictures/1-look.png)

## New direction, 24 December 2026

The aim is now about 4 hours of video of errands and cleaning, with a wire to a belt pack and no sound. See the [new plan](research/errand-camera/plan.md). The text below describes the earlier self-contained version.

## Status

Designed on a computer. Nothing has been built, ordered or worn yet.

| Part | State |
| --- | --- |
| [Plan](research/glasses/architecture.md) | Decided. It lists every choice, its reason and what is still open |
| [Frame](designs/glasses-frame/README.md) | **Ready to print as a fit sample** at home, under 6 hours |
| [Music board](designs/glasses-music-board/README.md), left arm | Circuit finished and checked against data sheets. Not drawn yet |
| [Camera board](designs/glasses-camera-board/README.md), right arm | Circuit finished and checked against data sheets. Not drawn yet |
| [Button and music software](software/glasses-controller/README.md) | Written and tested on a PC with a pretend camera and music module |
| [Recording software](software/glasses-camera/README.md) | Written. Files survive cut power in PC tests. It has never seen a camera |
| [Shopping list](research/glasses/shopping.md) | Three steps, with prices. Nothing ordered |

Expected, calculated and not measured: 30 to 40 minutes of video per charge in clips of up to 10 minutes, or more than 4 hours of music. About 60 to 65 g.

## Next

1. Print the frame and wear it for 20 minutes.
2. Buy step 1 of the shopping list and measure how much power recording takes and how fast it starts. These two numbers decide whether the plan holds.
3. Draw both boards.

## Where things are

| Path | What |
| --- | --- |
| [research/glasses/](research/glasses/) | The plan, the shopping list and the [research notes](research/glasses/notes/README.md) behind each decision |
| [designs/glasses-frame/](designs/glasses-frame/) | Frame: print files, pictures, checks and the script that builds it |
| [designs/glasses-music-board/](designs/glasses-music-board/), [designs/glasses-camera-board/](designs/glasses-camera-board/) | Every part, pin and connection in `spec.py`, plus a review |
| [software/](software/) | Software for the camera, the buttons and music, and the old pack board |
| [designs/pack-board/](designs/pack-board/README.md) | The earlier version with a computer on the belt, finished on paper, kept as a fallback |
| [New Project_2026-12-22_18-10-27/](New%20Project_2026-12-22_18-10-27/) | The EasyEDA Pro project of the pack board. Close it in EasyEDA before switching Git branches |
