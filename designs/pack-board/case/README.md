# Room for the pack board in a case

What a case has to leave room for, for revision A. There is no case design yet.

![The board from above, from the front, from the right and from behind, with positions in millimetres](drawing.png)

| File | What |
| --- | --- |
| [pack-board-rev-a-case.pdf](pack-board-rev-a-case.pdf) | Page 1 is the drawing above. Page 2 is a full-size paper template: print it at 100 % and lay the Pi on it before ordering the board |
| [pack-board-rev-a-case.dxf](pack-board-rev-a-case.dxf) | The view from above for a CAD program, in millimetres. Layers: `BOARD`, `HOLES`, `CONNECTORS`, `PLUGS`, `TALL_PARTS`, `LIGHTS_BUTTON`, `NO_METAL`, `PI`, `PI_PINS`, `TEXT` |
| 3D model | Not stored here, it is 50 MB. Open the project in EasyEDA and run `python designs/pack-board/easyeda/board.py model FILE.step` |

Two things in the 3D model are not real. J2 stands on the top there, but belongs on the underside. J4 is missing, because EasyEDA's library has no body for it. It is 13.25 × 4.05 mm and 4.35 mm high.

Everywhere on this page x runs from the left edge and y from the front edge, seen from above, and z starts at the top face of the pack board. All figures are millimetres.

## Heights

| z | What |
| --- | --- |
| 9.0 | J3, the console header, if it is fitted |
| 6.2 | T1, the tallest of the other parts |
| 0 | Top of the pack board |
| -1.6 | Its underside |
| -12.6 | Top of the Pi: 8.5 for J2's body and 2.5 for the plastic of the Pi's own pin header |
| -16.6 | Allowance for the Pi's board and the pin tips below it. Measure the real one |

That is 22.8 mm from top to bottom, or 25.6 mm with J3, before any clearance.

## Openings

| Side | What | Where | Remark |
| --- | --- | --- | --- |
| Back | J1, USB-C, power in | x 12.5, z 1.7 | Shell 8.9 × 3.3 mm, sticks out 0.5 mm. The opening has to take the plastic housing of the plug, or the plug does not go all the way in |
| Back | J4, camera cable | x 28.0, z 2.3 | Plug 11.25 × 4.15 mm. The connector ends 0.75 mm inside the board, the plug 2.4 mm outside it |
| Back | J5, audio cable | x 46.7, z 2.3 | Plug 13.75 × 4.15 mm, otherwise the same |
| Front | J6 and the Pi's USB port | x 41.4, z 1.2 and -11.4 | A short jumper joins the two. No opening, but room in front |
| Front | The Pi's PWR port | x 54.0 | Keep it covered. The pack board feeds the Pi, and a second supply must not be plugged in |
| Left | The Pi's microSD card | y 10.9 to 22.9 | Only if the card should come out without opening the case |
| Top | SW1, button | x 53.0, y 3.4 | 2 mm round and only 1.5 mm high. It needs a pin or a flexible tongue in the lid |
| Top | LED3 and LED4, beacon | x 60.5 and 62.6, y 9.0 | Clear window |
| Top | BZ1, sounder | x 56.5, y 17.3 | The sound comes out of the middle of its top face, 5.5 mm above the board |
| Top | LED1, LED2, LED5: 5 V, camera supply, status | x 9.0, 13.4 and 47.6, y 1.7 | Optional |

## What to watch

- **Screws.** Six M2.5 screws, with heads up to 5 mm wide. The front four go through 11 mm spacers into the Pi. The Pi does not reach the back two, so they need posts from the floor of the case.
- **Jumper.** Buy the Micro-USB jumper first and measure how far its plugs stand out in front of the boards. Angled plugs save room.
- **Cable pull.** The plugs of J4 and J5 only click in. Clamp both head cables to the case, so that a tug does not reach them.
- **Antenna.** The Pi's antenna is under x 20 to 36, y 0 to 8. Keep metal, foil and the power bank away from there, above, below and in front.
- **Heat.** A closed plastic box of 70 × 62 × 25 mm gets about 22 °C warmer inside in normal use, and up to 58 °C with loud sound for a long time. For the second case it needs vents.

## Where the figures come from

Positions are from [layout.py](../layout.py), sizes from the makers' drawings with their tolerances. [case.py](../case.py) draws the files. Connectors and tall parts were compared with EasyEDA's 3D model. Edges and heights agree within 0.1 mm, except where the drawing includes a tolerance and at T1, whose 3D body is 0.6 mm taller than its data sheet says.
