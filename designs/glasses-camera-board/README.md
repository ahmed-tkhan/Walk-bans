# Camera board (right arm, 50 x 14.4 x 1.0 mm)

`spec.py` holds every part, pin and net; `python spec.py` checks it. Nothing has been built or tested. Sheet references are to the public Luckfox Pico Mini schematic ("Mini p1").

## Block diagram

    harness J4 --VCAM--> EA3036C --> 3.3 / 0.9 / 1.8 V --> RV1103G1 <--> SPI NAND, microSD, motion sensor I2C
                   |--> LDO 1.8 V codec --> pin 23        ^  ^  ^--- USB-C (ESD array); VBUS also goes to the harness
                   |--> 330R --> white LED --> Q1 --> GND |  '------ 2 analog microphones
                   |        '--> TPS3700 window --CAM_EN--+--> LDOs 2.8 / 1.8 V (from VCAM), 1.2 V (from 1.8 V) --> camera
                   pin 3 "camera on" --10k--> CAM_EN, and gate of Q1
    LINK: harness <-- MOSFET + diode --> UART3 (pins 56, 57); record button LINK --330R--> GND

## Power

| Order | Rail | Source | Set by | Starts after VCAM (3.4 / 4.6 V) | Load (estimate) |
|---|---|---|---|---|---|
| 1 | 0.882 V | EA3036C ch2 | 47k/100k: 0.6 x (1 + 0.47) | about 0 (EN 10k) | 1.6 A short peaks on a Pico |
| 2 | 1.80 V | ch3 | 200k/100k | 5 / 4 ms (100k, 100 nF) | 0.4 A peak, plus 46 mA camera 1.2 V |
| 3 | 3.25 V | ch1 | 40.2k/9.1k | 11 / 7 ms (200k, 100 nF) | 100 mA with card |
| with 2 | 1.8 V codec | LP5907 | fixed | enabled by 1.8 V | under 20 mA (not found) |
| on request | 2.8 / 1.8 / 1.2 V camera | LP5907, LP5907, TLV75512 | fixed | CAM_EN | about 40 / 5 / 46 mA (R04, from a larger sensor) |

Delays use t = RC ln(V / (V - 1.4 V)), 1.4 V being the EA3036C enable-high figure. Each channel is rated 1 A continuous (6 W in total); the Mini uses it the same way with a 1.6 A peak note. 1.2 V comes from 1.8 V to lose 28 mW and not 120 mW. VCAM input current was not measured; about 0.35 A average at 1.2 W.

## Values and where they come from

- **Copied, Mini p1:** feedback dividers, 1.5 uH, 220 pF, enable networks, output capacitors; 24 MHz with 2 x 18 pF, 1M, 22R; 240R (pin 37), 6.04k (pin 72), 1R + 100 nF (pins 17, 88); 22R on flash, card and camera clocks; 10k on flash D2/D3; 100R on console and card detect; recovery 10k, 1 nF, 100R; decoupling counts (R02 table); CC 5.1k.
- **Crystal load:** 18 pF / 2 + about 3 pF stray = 12 pF, so a 12 pF crystal.
- **VCAM_SENSE:** 200k/100k, 4.6 V gives 1.53 V; full scale 1.8 V = 5.4 V.
- **USB_SENSE:** 200k/300k, 5.0 V gives 3.0 V, 5.5 V gives 3.3 V. With the board off, about 20 uA flows into pin 53.
- **Status LED:** (3.25 - about 2.0 V) / 1k = 1.3 mA.
- **LINK:** N-MOSFET with gate at 3.3 V, source on RX, drain on LINK; TX pulls the source low through a Schottky (open drain in effect). Board off: gate at 0 V and the body diode blocks, nothing leaks in. Low level about 0.3 V from either end. 4.7k on the board side keeps the source high while pin 57 still has its pull-down.
- **Microphones:** ZTS6216 data sheet p1 circuit: supply from MICBIAS, 100 nF, 2.2 uF in series. MICBIAS is 0.8 to 0.975 x 1.8 V and the microphone needs 1.5 V: **set the ALSA control "ADC MICBIAS Voltage" to VREFx0_975**. The sheet advises no class 2 ceramic near the microphone; X5R/X7R are used, listen for handling noise.
- **Camera CAM_EN:** 1.8 V x 100k/110k = 1.64 V (LP5907 needs 1.2 V, TLV755 1.0 V).

## Recording light

330R from VCAM to the LED, then through the small MOSFET Q1 to ground. Q1 conducts only while pin 3 asks for the camera, so the light stays dark while the glasses charge or act as a drive. A TPS3700 (400 mV reference, 1 %) watches the LED's own voltage through 620k / 75k / 100k. Its two open-drain outputs hold CAM_EN low unless that voltage is inside the window. So software can only ask (pin 3); it cannot run the camera without the light or bypass the window.

| Fault | LED node | Camera |
|---|---|---|
| Normal | about 2.6 to 3.0 V | allowed |
| LED or its wire shorted, resistor open | 0 V (below 1.77 to 1.86 V) | off |
| LED or wire broken | VCAM, at least 3.4 V (above 3.10 to 3.26 V) | off |
| Resistor shorted | VCAM | off |
| Q1 open or not asked for | VCAM | off |
| Q1 shorted | as normal | on request, light always on |

The ranges are with 1 % parts and reference. Window current: at least (3.4 - 3.26)/330 = 0.4 mA flows whenever the camera is allowed.

| VCAM | 3.4 V | 3.7 V | 4.2 V | 4.6 V |
|---|---|---|---|---|
| Assumed LED voltage | 2.7 | 2.75 | 2.8 | 2.9 |
| Light current | 2.1 mA | 2.9 mA | 4.2 mA | 5.2 mA |

The LED (XL-1005UWC) is binned 2.6 to 3.3 V **at 20 mA**; at 2 to 5 mA it is lower (not measured, no curve checked). **A part above 3.05 V at 5 mA would block the camera** (fails safe): measure the fitted one. Not covered: a damaged LED that leaks current without light while staying inside the window, a failed TPS3700 or shorted LDO, someone covering the light.

## Differences from the Luckfox Mini

SPI NAND fitted (W25N01GVZEIG); Ethernet pins open; 0R links and the DDR ferrite replaced by direct copper; regulator input from VCAM with 3 x 10 uF 10 V; own codec regulator; 24-contact camera connector with its own supplies, I2C pull-ups to camera 1.8 V (no back-feed when off); other microSD socket (Molex 1040310811, 12 x 11.4 x 1.4 mm instead of the larger DM3CS); USB has ESD protection and does not power the board; motion sensor, microphones, LINK, light interlock added.

## Area and placement

Component areas with margins (no routing): side A 395 mm2, side B 399 mm2, each 55 % of 720 mm2. Tight; four layers or six will be needed. Side A (outer wall): SoC, regulator, flash, crystal, microphones (top port, board x about 4 and 30 mm), record switch on the top edge at x = 12. Side B (head side): microSD, camera and harness connectors, USB-C on the lower edge at x = 42, motion sensor. Tallest: USB-C 3.2 mm.

## First power-up

1. No power: resistance to ground on every test pad; LED wired; no card, no camera.
2. 3.6 V on VCAM, limit 100 mA: 0.88, 1.8, 3.25, codec 1.8 V, order on a scope. CAM_EN and camera rails 0 V.
3. Short the recovery pad, plug in USB, check that the loader sees the chip. Flash, watch the console.
4. Check the 24 MHz clock only by its effects (a probe loads it).
5. Drive pin 3 high: camera rails 2.8 / 1.8 / 1.2 V. Then short the LED, then open it: rails must drop. Repeat at 3.4 and 4.6 V.
6. Check the camera flex contact order and grounds with a meter, then plug the module in.

## Open questions

- Camera contacts: does the flex map 1:1 onto J2 or mirrored (R04)? Settle with the real module before layout. Its drawing is partly a template.
- PWDN: 10k to ground fitted, unfitted 0R to 1.8 V as the alternative. The kit's driver (`gc2053.c`) sets this pin low to run, so ground should be right. The supply sequence (all three start together) is unverified.
- Harness connector J4 (bottom contact) orientation against the flat strip; contacts rated 0.4 A, two carry VCAM.
- Record switch TS24CA: pads 1-2 taken as the contact and 3-4 as lugs from the footprint only; verify.
- microSD card switch taken to be library pads 11 and 12 (from the Molex land pattern); closed with a card in.
- Crystal load capability against the RV1103 (no hardware design guide found). Stock of RV1103G1 (337) and the crystal (719) is the lowest.
- microSD: the card sticks out about 4 mm when fully in (drawing), so it is changed with the lid open. Camera bus and USB impedance, heat spreader, microphone sealing: layout stage.
