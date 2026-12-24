# Glasses: architecture and interfaces

Status: decided 23 December 2026. Frame, both circuits and the software exist on the computer, nothing is built. This page is the contract between the frame, the two boards and the software. Change it here first, then in the parts. The research behind each choice is in [notes/](notes/).

## Goal

Glasses that look like a Wayfarer, record video at the press of a button and play music from a phone. Everything is on the head: no belt pack, no cable, no app, no account.

## Decisions

| Topic | Decision | Main reason |
| --- | --- | --- |
| Layout | Camera and its computer in the **right** arm. Bluetooth, battery and controller in the **left** arm. One speaker in each | Heat stays away from the battery. The camera cable never crosses a hinge |
| Camera computer | Rockchip **RV1103G1** (LCSC C5307358) on our own board, a close copy of the public Luckfox Pico Mini circuit | Records H.265 in hardware, public software kit, in stock. No ready-made board fits an arm |
| Camera | **GC2053** module "2053-50-V1", 1080p at 30 fps, 78° lens, head 10 × 10 × 8.5 mm | Smallest one with a driver, a tuning file and a full drawing |
| Music | **IDC777-1** Bluetooth module, analog out, plus a **TPA2012D2** stereo amplifier | Ready firmware, 5 mA while playing. An ESP32 needs about 100 mA |
| Controller | **ATtiny1626** in the left arm. It reads the buttons, talks to the music module and switches the camera's power | The camera computer has no useful sleep mode, so it is off between clips |
| Speakers | **PUI AS01808AO-SC18-WP-R**, 18 × 13 × 2.5 mm, open-ear | Fits, water resistant, stocked |
| Battery | One **Renata ICP621333PA-01** in the left arm, 240 mAh, 35 × 13 × 6.7 mm, protection built in. Charger with power path **BQ25185** (C19725033), 4.20 V, 120 mA, thermistor on the cell | Fits. Rated 240 mA continuous and 480 mA for short periods, another reason for short clips |
| Storage | System on SPI NAND flash. Videos on a microSD card inside the arm, one FAT32 partition | A bad card cannot stop the glasses |
| Getting videos off | USB-C in the right arm, also charges. The glasses appear as a plain drive | No app |
| Wi-Fi | None in version 1 | Heat and radio power next to the head |
| Frame | Own design. Fit samples from the home printer, final parts in dyed nylon. Real Wayfarer replacement lenses, size 50 | |
| Recording light | White light next to the camera. The camera gets no power unless current flows through the light | Software cannot switch it off |

## Limits to be honest about

- **Heat, not the battery, limits recording.** About 1.2 W in one arm warms the skin side to 43 °C after roughly 9 minutes without a heat spreader. So: copper spreader on the outer wall, air gap on the skin side, clips of 10 minutes at most, and a temperature stop.
- Expected: 30 to 40 minutes of video per charge, or more than 4 hours of music. Calculated, not measured.
- Bass will be thin. Night video will be grainy. No stabilisation in version 1, but motion is logged so that a computer can stabilise clips later.
- Arms are 17.4 × 10.4 mm, thicker than a Ray-Ban Meta. Weight about 60 to 65 g.

## Arms

Distances *s* are in mm behind the front face, along the arm. Heights are measured down from the straight top line. Outside 17.4 high × 10.4 thick, inside 15 × 8, walls 1.2.

| s | Right arm | s | Left arm |
| --- | --- | --- | --- |
| 0 to 1 | Window, clear disc 10 × 1 on a ledge with an 8.6 opening | 5.2 to 31.2 | Music board, 26 × 14.4 × 0.8, lower front corner cut 5.8 long × 9.7 high. Bluetooth antenna at the front end |
| 1 to 12 | Camera, pocket 10.3 × 10.3 × 11. This end is 12.4 thick and 14.5 high, back to 10.4 from 45 | 31.6 to 67.2 | Battery pocket 35.6 × 15 × 8 |
| 16 to 66 | Camera board, 50 × 14.4 × 1.0. Chip side towards the outer wall | | |
| 68 to 95 | Speaker chamber, speaker centre at 83 | 68 to 95 | The same, mirrored |
| 95 to 105 | Taper to 9 high × 7 thick | 95 to 105 | The same |
| 106 | Bend, 40° down | 106 | The same |

- Hinge: the frame's visible corner is the front end of the arm. Vertical 2 mm steel pin inboard of it, at x = 61.5 from the middle. The seam between front and arm is the stop.
- Lids on the head side, s 17.5 to 100.2, held by a tongue and two M1.6 screws.
- The camera looks 3.5° down and 2.5° inwards.
- Openings in the right arm: record button on top at s = 28, USB-C underneath at s = 58, two microphone holes in the outer wall at s = 20 and s = 46, light beside the window.
- Openings in the left arm: three buttons on top at s = 11.2, 18.2 and 25.2 (quieter, play, louder), a small status light on the inside.
- Each speaker chamber: slot 14 × 1.5 in the lower inner edge, slot 16 × 2.2 in the top, sealed between front and back.

## Harness through the front

A flat flexible strip, at most 3.0 mm wide between the arms, lies in a groove on the back of the front, follows the brow, and bends round the hinge pins. Until it exists, six fine-strand wires use the same groove. Both boards have a 10-contact, 0.5 mm connector and solder pads.

| Contact | Net | Direction | Meaning |
| --- | --- | --- | --- |
| 1, 2 | VBUS | right to left | 5 V from USB-C to the charger |
| 3, 4, 5 | GND | | |
| 6, 7 | VCAM | left to right | 3.4 to 4.6 V for the camera board, switched by the controller, 0.6 A |
| 8 | SPK_R_P | left to right | Right speaker, both wires live, never ground one |
| 9 | SPK_R_N | left to right | |
| 10 | LINK | both | One-wire serial and record button, see below |

## LINK

- 3.3 V, open drain on both ends, 10 kΩ pull-up in the left arm. 9600 baud, 8N1, half duplex.
- The record button connects LINK to ground through 330 Ω. LINK low for more than 30 ms means the button is pressed. This works while the camera board is off, and wakes the controller.
- The camera board connects through a small MOSFET, so that LINK stays high and leaks nothing into the board while it has no power.
- Text lines ending in `\n`: two hexadecimal digits of checksum, a space, the message. The checksum is the sum of the message bytes, modulo 256.

| Message | From | Meaning |
| --- | --- | --- |
| `HELLO` | camera | Started, will record at once |
| `REC` | camera | First frame is on the card. The controller plays the start tone |
| `STAT s m t` | camera | Every 5 s: seconds recorded, minutes free on the card, temperature in °C |
| `SAVED` | camera | Clip is closed |
| `SAFE` | camera | Card unmounted, power may go |
| `USB` | camera | Started with USB plugged in: drive mode, camera stays off |
| `ERR n` | camera | 1 no card, 2 card full, 3 camera fault, 4 too hot, 5 write error |
| `STOP` | controller | Close the clip. The camera stays ready for 20 s |
| `START` | controller | Record again while still ready |
| `OFF` | controller | Close everything and answer `SAFE` |

Timing:

- `STOP`, `OFF` and `START` are repeated every second until they are answered. The camera must take repeats without harm.
- After power-on `REC` is due within 6 s. If it does not come, the controller switches the camera off and on once, then gives up with an error tone.
- `SAVED` is due 8 s after `STOP`, `SAFE` 5 s after `OFF`. After that the power goes off anyway.
- No `STAT` for 16 s means the camera hangs, and the power goes off. A `STAT` of 80 °C or more ends the clip.

## Pins

Controller ATtiny1626:

| Pin | Use | Pin | Use |
| --- | --- | --- | --- |
| PA0 | Programming (UPDI) | PB0 | VCAM switch on, high = on |
| PA1 | LINK, USART1 one-wire | PB1 | Amplifier on, high = on |
| PA2, PA3 | Charger STAT1, STAT2, open drain | PB2, PB3 | USART0 to and from the music module, 9600 baud |
| PA4 | VBUS present, divided by 2 | PB4 | Music module SYS_CTRL |
| PA5 | Battery voltage, divided by 2 | PB5 | Music module RST#, open drain |
| PA6 | Hall sensor, arm folded = low | PC0, PC1, PC2 | Buttons quieter, play, louder, low = pressed |
| PA7 | Status light, high = on | PC3 | High while music plays (module pin 4) |

Camera computer RV1103G1, pin numbers of the package:

| Pins | Use | Pins | Use |
| --- | --- | --- | --- |
| 86/87, 84/85, 82/83 | Camera data 0, clock, data 1 (N/P) | 18, 19 | USB D−, D+ |
| 1, 2, 3 | Camera clock, reset, supply on (passes the recording light) | 24, 26, 25 | Microphone 0, microphone 1, bias |
| 4, 5 | Camera I2C4 clock, data | 28 to 33 | SPI NAND flash |
| 8 to 14 | microSD card | 54, 55, 52 | Motion sensor I2C3 clock, data, interrupt |
| 15 | VCAM voltage, divided to 1.8 V at most | 57, 56 | UART3 to and from LINK |
| 16 | Recovery: low at power-on = load over USB | 53 | USB power present |
| 48 | Status light | 49, 50 | Console, test pads |

## What the owner does

| Action | Result |
| --- | --- |
| Press the right button | Camera computer starts. Tone when recording really runs, within about 3 s |
| Press it again | Clip is saved. Falling tone. Power goes off 20 s later |
| Hold play for 2 s | On or off. Holding for 6 s starts pairing |
| Play once, twice, three times | Play or pause, next, previous |
| Plug in USB-C | Charges, and appears as a drive |

## Still open

| Question | How it gets settled |
| --- | --- |
| Real power of the RV1103 while recording, and time from power-on to the first saved frame | Bench test on a Luckfox Pico Plus before our board is ordered. Above 1.5 W the battery is too small, above 5 s the camera computer is wrong |
| Does the GC2053 run on the RV1103? | Same bench |
| Do iPhones import from the drive? | Same bench, with the owner's phone |
| Is it loud enough? | Print one speaker chamber and listen |
| The Bluetooth module is 22.2 long, but only about 20 are left behind the cut corner of the music board | Move battery and speaker back by about 2.5 in `frame.py`, before the board is drawn |
| No place yet for the magnet of the folding sensor | Find one in the front, or leave the sensor out |

## Steps

1. Print the frame as a fit sample and wear it.
2. Bench test with bought boards: record, survive power cuts, play music.
3. Order the two boards, the harness and the nylon parts.
4. Assemble the first pair.
