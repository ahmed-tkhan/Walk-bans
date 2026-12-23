# Pack board, revision A: production files

**Not ordered, and not tested on hardware.** Exported from the EasyEDA project in this repository on 23 December 2026, after its design rule check passed with no errors.

| File | Use |
| --- | --- |
| [pack-board-rev-a-gerber.zip](pack-board-rev-a-gerber.zip) | Gerbers and drill files. Upload this first |
| [jlcpcb-bom.csv](jlcpcb-bom.csv) | Parts list for JLCPCB assembly |
| [jlcpcb-cpl.csv](jlcpcb-cpl.csv) | Part positions for JLCPCB assembly |
| [pack-board-rev-a.356a](pack-board-rev-a.356a) | Netlist for a bare-board tester. JLCPCB does not ask for it |
| [pack-board-rev-a-schematic.pdf](pack-board-rev-a-schematic.pdf) | Schematic, seven pages, for reading and printing |

The four factory files were compared with [spec.py](../spec.py): the nets rebuilt from the Gerber copper, the parts, the positions and the tester netlist all match.

## Before ordering

1. Finish the Phase 0 bench tests. They can still change the camera, the audio path or the cable.
2. Go through the open rows of the [design checks](../../../research/pack-board/checks.md). The [picture guide](../eye-check.md) shows what to look at.
3. Upload the Gerber zip and read JLCPCB's own manufacturing report. Expect a remark about the USB-C connector: the strips of solder mask between its pads are 0.10 mm wide, JLCPCB's published minimum for green.
4. Enter both pairs from the table below in [JLCPCB's impedance calculator](https://jlcpcb.com/pcb-impedance-calculator). The computed figures there come from [impedance.py](../impedance.py).
5. Check every part's rotation in the placement preview, above all U1 to U9, T1, X1, Y1, C3, D1 to D11, the LEDs, BZ1 and the connectors. Pin 1 and polarity marks are on the board.
6. Check stock again. On 22 December 2026 TPA6203A1DGNR was the scarcest part, with 2,380 left. Each board needs two. The design checks list a few [alternates](../../../research/pack-board/checks.md#alternates).

## Order settings

| Setting | Choice | Why |
| --- | --- | --- |
| Size, layers, thickness | 65 × 56.5 mm, 4 layers, 1.6 mm | |
| Impedance control | Yes, stackup JLC04161H-3313 | The trace widths were chosen for it |
| Copper | 1 oz outer, 0.5 oz inner | Voltage drops were calculated with this |
| Solder mask | Green, vias tented | Black and white need 0.13 mm between pads |
| Surface finish | ENIG | Flat pads under the two QFN chips |
| Smallest hole | 0.3 mm | Every via is 0.3 mm |
| Mark on the board | Order number, specified position | The underside has the `JLCJLCJLCJLC` marker |
| Assembly | Economic, top side | All machine-placed parts are on top. Standard assembly needs boards of at least 70 × 70 mm, so this one would need a panel |

If Economic assembly refuses that stackup, take the default JLC04161H-7628. Nothing on the board has to change.

Put this in the assembly remark:

> Please window the paste on the heat pads of U7, U8 and U9 to about 65 %. The Gerber paste layer has them fully open.

Impedance to confirm, on layer 1 above the ground on layer 2:

| Pair | Trace | Gap | Target | Computed |
| --- | --- | --- | --- | --- |
| USB | 0.15 mm | 0.18 mm | 90 Ω | 91 Ω |
| Ethernet | 0.13 mm | 0.20 mm | 100 Ω | 98 Ω |

## Fit by hand

| Part | How |
| --- | --- |
| J2, 2 × 20 socket | Body under the board, solder on top. It plugs onto the Pi. The maker allows 220 °C for 10 s at most, so solder each pin quickly |
| J3, 3-pin header | On top. Only needed for the serial console |
| R11 **or** R12, 0 Ω 0805 | R11 sends 12 V to the camera, R12 sends 5 V. Never fit both. Measure what the camera needs first: the wrong one destroys it |

R47 stays empty.

## Making the files again

Open the project in the EasyEDA desktop program, then run this from the repository root:

```text
python designs/pack-board/easyeda/board.py export FOLDER
python designs/pack-board/check_gerbers.py FOLDER
python designs/pack-board/review_layout.py FOLDER
python designs/pack-board/check_netlist.py FOLDER/netlist.356a
python designs/pack-board/assembly.py FOLDER/bom.csv FOLDER/positions.csv designs/pack-board/production
```

[board.py](../easyeda/board.py) saves the project, opens the board again, compares it with the design and runs the rule check. It writes nothing if one of those fails. Afterwards copy `gerber.zip` and `netlist.356a` over the two files here. The scripts need Python with shapely, numpy, scipy and Pillow.

After changing tracks in EasyEDA, run `board.py pull` first. It brings them into [routes.json](../routes.json), which every other script reads.

Exporting by hand works too, but save, close the PCB tab and open it again before the tester netlist. Straight after a large edit, EasyEDA writes it without the names of most via nets.

The schematic PDF is always exported by hand, with the theme `Black on White` and the line width `Follow the Zoom Change`. The default gives lines too thin to print.
