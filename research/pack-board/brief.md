# Brief: pack-board

Status: design

## Function

The pack board sits on a Raspberry Pi Zero 2 W in the belt pack and replaces the loose modules used on the bench. It takes 5 V from a USB-C power bank, measures it, and powers the Pi. It switches and boosts the camera supply, carries the camera's Ethernet into the Pi over USB, drives two bone-conduction transducers, records two microphones, and runs a beacon (sounder and light) and a button. Two cables go to the glasses: one for the camera, one for audio.

## Constraints

| Item | Value | Source |
| --- | --- | --- |
| Input power | 5 V over USB-C from a power bank rated 5 V / 3 A | Default, please confirm |
| Rails | 5 V, 3.3 V (from the Pi), 3.3 V and 1.8 V for the codec, 12 V for the camera | [Topology](topology.md) |
| Current budget | About 1.2 A typical, 2.5 A peak, 3.3 A if every load peaks together | Worked out in [Topology](topology.md#power-tree) |
| Board size | 65 × 56.5 mm. Same width as the Pi, overhangs it on the header side | Default, please confirm |
| Layers | 4: parts and signals, ground, power, signals | Ethernet and USB pairs need a solid ground plane |
| Parts | All surface-mount parts on top. The Pi header is fitted by hand: its body goes under the board, facing the Pi, and its pins are soldered on top | Keeps assembly single-sided |
| Fabricator | JLCPCB | House default |
| Environment | Worn on the body, 0 to 40 °C, inside an enclosure | Assumed |

## Interfaces

| Connector | Goes to | Carries |
| --- | --- | --- |
| J1 USB-C | Power bank | 5 V only, no data |
| J2 2×20 female header | Raspberry Pi Zero 2 W | Power, I2C, I2S, GPIO, serial |
| J4 GH 8-pin | Camera in the head unit | Camera power, 100 Mb Ethernet |
| J5 GH 10-pin | Transducers and microphones in the head unit | Two speaker pairs, two microphone pairs |
| J6 Micro-USB | The Pi's USB data port, by a short jumper cable | USB 2.0 for the Ethernet chip |
| J3 1×3 header | Serial adapter for debugging | 3.3 V serial console |

Pi signals used:

| GPIO | Header pin | Use |
| --- | --- | --- |
| 2, 3 | 3, 5 | I2C: current monitor at 0x40, codec at 0x18 |
| 14, 15 | 8, 10 | Serial console |
| 16 | 36 | Amplifier enable |
| 17 | 11 | Beacon |
| 18, 19, 20, 21 | 12, 35, 38, 40 | I2S audio. The codec drives both clocks |
| 22 | 15 | Camera power enable |
| 24 | 18 | Status LED |
| 26 | 37 | Codec reset |
| 27 | 13 | Button |

## Check tags

multilayer, usb, ext-io, smps, high-current, analog, adc, hs-digital, crystal, enclosure, jlc-assembly

## Decisions still open

Each has a default for now, so that the design could move. None of them has been confirmed.

| Question | Default used | Why it matters |
| --- | --- | --- |
| Which exact camera board, and is it 12 V or 5 V? | Neither supply link is fitted. Solder R11 for 12 V or R12 for 5 V | The wrong voltage destroys the camera |
| Are two head cables acceptable? | Yes: 8 pins for the camera, 10 for audio. Different sizes, so they cannot be swapped | One connector would need 14 to 18 contacts |
| Is 65 × 56.5 mm fine for the belt pack? | Yes | Sets the enclosure. The [case page](../../designs/pack-board/case/README.md) has the heights and openings, and a paper template |
| Is a short Micro-USB jumper to the Pi acceptable? | Yes | The Pi's USB data lines are not on its header |
| Which power bank? | Any 5 V / 3 A USB-C bank with a short, thick cable | The Pi and the Ethernet chip both need about 4.75 V or more |

Do not order boards until the Phase 0 bench tests have passed. They can still change the camera, the audio path, and the cable.
