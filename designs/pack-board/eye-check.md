# Eye checks: pack board, revision A

Everything that a program or a datasheet could settle is settled in the [design checks](../../research/pack-board/checks.md). What is left needs a person to look. Each table below asks one question per line. If the answer is yes, write `pass` in that row of the design checks. If not, write `fail` and what you saw.

The pictures are drawn from the factory files. Pads are lighter than tracks, and black dots are holes. To see more, open the board in EasyEDA and click a track to light up its whole net.

## 1. Camera supply

U2 switches 5 V on, U3 boosts it to 12 V. Current jumps between two paths about a million times a second, so the red copper and the loop through D2 and C9 matter most.

![Close-up of the switch and boost converter, with the switching node in red](evidence/eye/1-boost.png)

| Look for | Checks |
| --- | --- |
| U3, D2 and C9 sit close together, and nothing else is inside their loop | PWR-13 |
| The red copper is no bigger than L1, D2 and U3 need | PWR-14 |
| The feedback line (pink) stays on the side away from L1 and the red copper | PWR-15 |
| R8 is right beside U2 | PWR-16 |
| Nothing sensitive is next to L1 | PWR-19 |
| U2, U3 and D2 have wide copper to carry heat off, other than the red part | THM-06 |

## 2. Current shunt

All the current goes down through R3. The two sense lines must pick up the voltage right at its inner ends.

![Close-up of the shunt R3 and the current monitor U1](evidence/eye/2-shunt.png)

| Look for | Checks |
| --- | --- |
| Both sense lines leave R3's pads beside their inner ends, where no supply current passes through them | PWR-17, ANA-09 |

## 3. Power input and USB

![Close-ups of the USB-C input and of the USB connector to the Pi](evidence/eye/3-power-in.png)

| Look for | Checks |
| --- | --- |
| D1 and D5 sit where the line passes their pad before it goes on, and their ground pads have ground holes beside them | PRO-11 |
| D5 is right behind J6 | PLC-05 |

## 4. Cables to the head

![Close-ups of the camera connector and the audio connector with their clamps](evidence/eye/4-head-cables.png)

| Look for | Checks |
| --- | --- |
| Each line reaches its clamp, D3 or D8 to D11, before it goes on into the board | PRO-11 |

## 5. Ground and 5 V planes

The black rectangle at the bottom is the window over the Pi's antenna. It is meant to be there.

![The two inner layers, ground on the left and 5 V on the right](evidence/eye/5-planes.png)

| Look for | Checks |
| --- | --- |
| Copper runs between the pins of the header, and no row of holes cuts either plane into strips | GND-04 |
| Between the camera supply at the front left and the codec at the back right, the ground is open and whole | PWR-18, ANA-01 |

## 6. Codec

![Close-up of the codec, its supplies, its clock and the microphone inputs](evidence/eye/6-codec.png)

| Look for | Checks |
| --- | --- |
| All of U6's ground pins join the pad under the chip | ANA-04 |
| At each supply pin of U6 the small 0402 capacitor is the closest one | PWR-11 |
| The blue clock and data lines stay between the codec, X1 and the header, away from the pink microphone lines | ANA-15 |
| The clock from X1 through R23 is short and direct | HS-11 |
| No clock or data line has a side branch | HS-13 |

## 7. Ethernet chip and crystal

![Close-up of the Ethernet chip U9, its crystal and the USB clamp](evidence/eye/7-ethernet.png)

| Look for | Checks |
| --- | --- |
| Only the two crystal lines and ground are near Y1 | ANA-12 |
| The USB pair runs straight through D5, with no side branch | HS-09 |

## 8. Ethernet pairs

![The two Ethernet pairs from the chip through the clamps and the transformer to the camera connector](evidence/eye/8-pairs.png)

| Look for | Checks |
| --- | --- |
| T1 is right behind J4 | PLC-05 |
| Each pair runs straight through D6 or D7 | HS-09 |
| The two lines of a pair stay side by side, and the length differences are too small to see | HS-07 |

## 9. Amplifiers

![Close-up of the two amplifiers with their input resistors and output filters](evidence/eye/9-amplifiers.png)

| Look for | Checks |
| --- | --- |
| The pink input lines are short, and the resistors sit close to the amplifiers | ANA-07 |
| Tracks leave the pads straight, from the end or the middle of a side | RTE-07 |
| No track passes between the two pads of a small part | RTE-08 |
| The red outputs do not run along the pink inputs for long | RTE-16 |
| Both ends of a small part have about the same amount of copper, or thin spokes on the bigger side | PLC-09 |

## 10. Placement

Heights above the board, at most: T1 6.2 mm, C3 5.8, BZ1 5.5, L1 4.5. The warmest parts are U7 and U8 at full power, then U2, U3 and U9.

![Outline of every part, coloured by block](evidence/eye/10-placement.png)

| Look for | Checks |
| --- | --- |
| The camera supply is far from the codec and the microphones | PLC-04 |
| The tall parts do not block an iron or hot air from the small ones | PLC-12 |
| C3, Y1 and X1 are not pressed against a hot part | PLC-13, THM-05 |
| Lights, button, console header and connectors can be seen and reached with the board on the Pi | PLC-15 |
| There is room for tracks between the blocks | PLC-17 |
| The three cables you will have plugged in leave from the back edge | EMC-04 |
| The camera supply and the clocks keep away from the antenna window | RF-10 |
| The longest fast track, the I2S bit clock, crosses the board once without detours. See layer 4 in the [copper layers](evidence/pcb/layers.png) | RF-15 |
| Nobody will hold the board by U7 or U8 while it plays loudly | THM-07 |

## 11. Solder paste

![Paste openings in grey over bare copper in orange](evidence/eye/11-paste.png)

| Look for | Checks |
| --- | --- |
| Every pad that gets a part is grey. Test pads, fiducials, screw holes and the pins of J2 and J3 are orange | FAB-09 |

## 12. Print

Also look at the [underside](evidence/pcb/board-bottom.png).

![The finished top side](evidence/pcb/board-top.png)

| Look for | Checks |
| --- | --- |
| Every part number is nearest to its own part | SLK-02 |
| Pin 1 dots, bars, and plus and minus signs will still show once the part is on | SLK-05 |
| Name, revision and date are there and right | SLK-06 |
| Each connector says what it is for, and pin 1 can be found | SLK-07 |
| The camera links, the button and the test pads are named. TP10, above J6, and TP16, below J1, had no room | SLK-08, TST-06 |
| Each screw hole has its ring | MEC-04 |
| Unused board area is covered with ground | EMC-07 |

## 13. Schematic

Open the [PDF](production/pack-board-rev-a-schematic.pdf).

| Look for | Checks |
| --- | --- |
| All text can be read, and none of it sits on a wire, a pin or other text | SCH-07 |
| You are happy with the capacitors drawn as one row per supply instead of beside each pin | SCH-09 |

## 14. In EasyEDA's 3D view

Open the PCB, then choose View, 3D Preview. To try the board against a real Pi, print page 2 of the [case drawing](case/pack-board-rev-a-case.pdf) at 100 % and lay the Pi on it.

| Look for | Checks |
| --- | --- |
| Every part has a body that looks right. Two are known to be wrong: J4 has none in EasyEDA's library, and J2 stands on the top instead of underneath | PRT-14 |
| It fits where it has to go. The [case page](case/README.md) lists every height and opening | MEC-10 |

## 15. At JLCPCB, before ordering

These need the files uploaded. Do not order yet: the [production notes](production/README.md) list what has to happen first.

| Look for | Checks |
| --- | --- |
| Their impedance calculator agrees with 90 Ω and 100 Ω for the two pairs in the production notes | HS-02 |
| Their report shows nothing that has to be fixed | FAB-03 |
| Outline, holes, slots, mask, paste, print and both inner layers look right in their viewer | FAB-04 |
| The report accepts the mask strips between J1's contacts, 0.098 mm wide | FAB-08 |
| The report accepts the 0.50 mm slots of J6 | MEC-07 |
| The report accepts J1 and J6 sticking out over the edge | MEC-14 |
| In the placement preview every chip, diode, LED and connector is turned the right way | FAB-12 |
