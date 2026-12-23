# Walk-bans

Camera and audio glasses with the computer in a belt pack. The head unit holds a camera, two bone-conduction transducers and two microphones. A 1.5 m cable runs to the belt pack, which holds a Raspberry Pi Zero 2 W and a power bank.

This repository holds the electronics. The first board is the **pack board**, which sits on the Pi and replaces the loose modules used on the bench.

## Status

| Step | State |
| --- | --- |
| Brief, topology, parts | Drafted. The [brief](research/pack-board/brief.md#decisions-still-open) lists five open decisions |
| Schematic | Drawn. The netlist matches [spec.py](designs/pack-board/spec.py) and the electrical rule check is clean. [PDF](designs/pack-board/production/pack-board-rev-a-schematic.pdf), [page images](designs/pack-board/evidence/schematic/) |
| PCB | Routed and labelled. EasyEDA's design rule check passes with no errors, and the exported copper matches the schematic. Pictures: [top](designs/pack-board/evidence/pcb/board-top.png), [bottom](designs/pack-board/evidence/pcb/board-bottom.png), [copper layers](designs/pack-board/evidence/pcb/layers.png), [part numbers](designs/pack-board/evidence/pcb/parts.png) |
| Design checks | [221 rows](research/pack-board/checks.md). 56 are open and need a person or JLCPCB: the [picture guide](designs/pack-board/eye-check.md) shows what to look at |
| Production files | [Ready to upload](designs/pack-board/production/), after the steps listed there |
| Pi setup | [Overlay and mixer settings](software/pack-board/README.md) for sound, current monitor, button and switches. Checked against the netlist, never run |
| Case | [Drawing with heights and openings](designs/pack-board/case/README.md). No case is designed yet |
| Tested on hardware | No. The [bring-up notes](designs/pack-board/bring-up.md) say how to start |
| Ordered | No |

## Where things are

| Path | What |
| --- | --- |
| [research/pack-board/](research/pack-board/) | [Brief](research/pack-board/brief.md), [topology](research/pack-board/topology.md), [parts](research/pack-board/parts.md), [design checks](research/pack-board/checks.md) |
| [designs/pack-board/spec.py](designs/pack-board/spec.py) | Every part, pin and net. The schematic is drawn from this file and checked against it |
| [designs/pack-board/schematic.py](designs/pack-board/schematic.py) | Where each part and wire goes on the schematic |
| [designs/pack-board/layout.py](designs/pack-board/layout.py) | Where each part goes on the board, the routes drawn by hand, and the placement checks |
| [designs/pack-board/routes.json](designs/pack-board/routes.json) | The finished copper. [check_copper.py](designs/pack-board/check_copper.py) checks it without EasyEDA |
| [designs/pack-board/easyeda/board.py](designs/pack-board/easyeda/board.py) | Draws the board in EasyEDA, checks it, exports the factory files and a 3D model, and brings changes made by hand back into routes.json |
| [designs/pack-board/calc.py](designs/pack-board/calc.py) | Electrical calculations: currents, voltages, heat, filters. [Results](designs/pack-board/evidence/calc.txt) |
| [designs/pack-board/impedance.py](designs/pack-board/impedance.py) | Impedance of the USB and Ethernet pairs. [Results](designs/pack-board/evidence/impedance.txt) |
| [designs/pack-board/check_gerbers.py](designs/pack-board/check_gerbers.py) | Rebuilds the nets from the factory files and compares them with the schematic |
| [designs/pack-board/review_layout.py](designs/pack-board/review_layout.py) | Measures planes, vias, spacing, decoupling and voltage drop on the factory files. [Results](designs/pack-board/evidence/layout-review.txt) |
| [designs/pack-board/eye-check.md](designs/pack-board/eye-check.md) | What a person still has to look at, with close-ups. [eye_pictures.py](designs/pack-board/eye_pictures.py) draws them |
| [designs/pack-board/bring-up.md](designs/pack-board/bring-up.md) | First power-up and tests, step by step |
| [designs/pack-board/case/](designs/pack-board/case/) | Heights, openings and screw holes for a case, a paper template to try with the Pi, and a DXF. [case.py](designs/pack-board/case.py) draws them |
| [designs/pack-board/production/](designs/pack-board/production/) | Gerbers, parts list, part positions and order settings. [assembly.py](designs/pack-board/assembly.py) makes the two parts files |
| [software/pack-board/](software/pack-board/) | Device tree overlay for the Pi, mixer settings, and a check against the netlist |
| [designs/pack-board/evidence/](designs/pack-board/evidence/) | Check results, page images and board pictures |
| [New Project_2026-12-22_18-10-27/](New%20Project_2026-12-22_18-10-27/) | The EasyEDA Pro project. Open the `.eprj3` file |

Close the project in EasyEDA before switching Git branches. EasyEDA keeps the folder in sync with the open project, so files that change underneath it can be overwritten.
