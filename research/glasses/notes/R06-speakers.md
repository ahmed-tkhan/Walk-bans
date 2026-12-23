# R06 – Speakers, amplifier and acoustic chamber (23 Dec 2026)

## Decision
- **Speaker:** PUI Audio **AS01808AO-SC18-WP-R**, one per temple. 18 x 13 x 2.5 mm, 8 Ω, 1 W (1.2 W max), f0 420 Hz, 96 ±3 dB at 1 W/10 cm, IP68 face, 1.8 g ([data sheet](https://api.puiaudio.com/filename/AS01808AO-SC18-WP-R.pdf)). Buy 4–6.
- **Second source:** Same Sky **CMS-181345-038L100** (wire leads), same 18 x 13 footprint, 4.5 mm thick, 8 Ω, **0.3 W (0.5 max)**, f0 590 Hz, 88 dB at 1.55 V/10 cm ([data sheet](https://www.sameskydevices.com/product/resource/cms-181345-038x.pdf)). Same pocket. It needs a lower volume cap. Avoid the "-X8" variants (950 Hz, [findchips](https://www.findchips.com/search/CMS-181345)).
- **Amplifier:** 2 x **MAX98357A** (I2S in), TQFN C910544 (15,891 in stock, US$1.24) or WLP C2682619 (6,409, US$0.59) (parts.py). If the Bluetooth chip only has analog output: 2 x NS4150B C189961 (232,037, US$0.15).
- **Acoustics:** side-firing dipole. Front slot in the temple's lower inner edge just ahead of the ear, rear slot in the top edge, driver flat against the temple side.
- **Air conduction, not bone.**

**Be honest with the owner:** bass will be thin and there is little below about 400 Hz. Clean music tops out around 80–85 dB at the ear; a 90 dB music average is not realistic.

## Air against bone
Dayton BCE-1, the obvious buyable bone exciter: 21.8 x 13.5 mm, 4 Ω, 1 W, claimed 300–19,000 Hz ([data sheet](https://www.daytonaudio.com/images/resources/240-614--dayton-audio-bce-1-bone-conducting-exciter-spec.pdf)), CA$16.91 ([Parts Express](https://www.parts-express.com/Dayton-Audio-BCE-1-22-x-14mm-Bone-Conducting-Exciter-240-614)). Search results put it about 7.9 mm thick with a 0.49 oz magnet (not opened/confirmed), which would fill the temple. Bone conduction also needs steady pressure on the skin, which a Wayfarer temple does not give (memory). Bose, a vendor, also says air conduction is clearly better for music and bass ([Bose](https://www.bose.com/stories/air-conduction-vs-bone-conduction), seen as a search summary).

## How commercial glasses do it
- Meta patent: side-firing **dipole** speaker in the temple, front and rear chambers, ports perpendicular to cone motion, mesh, optional small "control leak" between chambers to tame 3–6 kHz ([US11743648](https://patents.google.com/patent/US11743648)).
- Bose patent: dipole loudspeaker in the frame with two openings, front radiation from one and rear from the other ([US10951976](https://patents.google.com/patent/US10951976B2/en)).
- Amazon Echo Frames: custom driver and redesigned open-ear architecture ([Amazon](https://www.aboutamazon.com/news/devices/introducing-next-generation-echo-frames-carrera-smart-glasses-with-alexa)).
- I found **no** published driver dimensions for Ray-Ban Meta, Bose or Huawei, and no AliExpress "smart glasses speaker" with a trustworthy data sheet.

## Drivers compared
CAD, qty 1, from Octopart on 23 Dec (`octopart.com/search?q=<part>`). Sensitivity is at 10 cm.

| Part | Size mm | g | Ω | W rated/max | f0 Hz | dB (drive) | CAD, stock | Verdict |
|---|---|---|---|---|---|---|---|---|
| **PUI AS01808AO-SC18-WP-R** | 18x13x2.5 (2.8 working) | 1.8 | 8 | 1/1.2 | 420 | 96 (1 W) | 6.77, Mouser 9,998 | **Primary** |
| PUI [AS01808AO-3-R](https://api.puiaudio.com/filename/AS01808AO-3-R.pdf) | 18x13x2.5 | 2 | 8 | 1/1.2 | 420 | 94 (1 W) | 6.97, Mouser 249 | Solder-pad fallback, no IP rating listed |
| PUI AS01808AO-WP-R | 18x13x2.5 | – | 8 | 1/1.2 | 420 | 94 | 2.04, Arrow 350 | Cheap; data sheet did not load |
| **Same Sky CMS-181345-038** | 18x13x4.5 | 2.9–3.5 | 8 | 0.3/0.5 | 590 | 88 (1.55 V) | S: 4.45, Mouser 589; L100: no 1-off stock seen | **Second source** |
| Same Sky [CMS-320928-14](https://www.sameskydevices.com/product/resource/cms-320928-14x.pdf) | 32x9x2.8 | 2.5–3.6 | 4 | 1/1.5 | 550 | 90 (2 V) | SP: 3.88, Mouser 598 | Good, but 3 dB less per volt and twice the current |
| Same Sky [CES-281043-17](https://www.sameskydevices.com/product/resource/ces-281043-17x.pdf) | 28.1x10.5x4.3 | ~2 | 7 | 1/1.5 | 1250 | 93 (2.85 V) | 3.92, Mouser 700 | Sealed box: no rear port, no bass |
| Same Sky [CMS-20143-158](https://www.sameskydevices.com/product/resource/cms-20143-158x.pdf) | 20x14x3.7 | – | 8 | 2/2.2 | 880 (boxed) | 102 (4 V) | SP: 6.19, Mouser 318 | Weak bass, 14 mm tight |
| Same Sky [CMS-20103-078SP](https://www.sameskydevices.com/product/resource/cms-20103-078sp.pdf) | 20x10x3 | 1.7 | 8 | 0.7 | 440 | 87 (0.7 W) | 8.19, Mouser 1,567 | Much quieter |
| Knowles [2403 260 00165](https://www.lcsc.com/datasheet/C19535641.pdf) | 16x9x3 | – | – | 0.7/1 | – | 75 dB/W/m | LCSC 0 | No |

PUI response read off its graph (1 W, 10 cm, 1 cc back): 200 Hz 66, 300 Hz 74, 500 Hz 84, 700 Hz 92, 1 kHz 97, 2–5 kHz 92–94, 10 kHz 97 dB.

## Level and power
Assumptions: slot 25 mm from the ear canal (r1), rear slot 42 mm (r2), 1 kHz.
- Data sheet: 96 dB at 1 W, 100 mm, on a baffle.
- Distance: +20·log(100/25) = +12.0 dB
- A temple is no baffle: −6 dB
- Rear source partly cancels at the ear: 20·log|1 − (r1/r2)·e^(−jk·17 mm)| = −6.6 dB
- Result 95.4; less about 2 dB for slot and mesh: **about 93 dB SPL per W per side at the ear (±5 dB, an estimate, not measured)**.

Power P = 10^((L − 93)/10) W. Battery draw = 2 x (8.9 mW idle + P/0.85), idle being 2.4 mA at 3.7 V ([MAX98357A](https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf)); 85 % efficiency is my assumption.

| Average level | Speaker power per side | **Both amps from 3.7 V** | 4 h |
|---|---|---|---|
| 75 dB (comfortable) | 16 mW | **55 mW, 15 mA** | 60 mAh |
| 80 dB | 50 mW | **135 mW, 37 mA** | 150 mAh |
| 90 dB (tone only) | 0.5 W | **1.2 W, 320 mA** | not for music |

**Power budget: use 20 mA typical and 40 mA loud for both amps**, excluding Bluetooth. Music needs about 12 dB of peak headroom; the amp gives 0.77 W (1 % THD) or 0.93 W (10 %) into 8 Ω at 3.7 V, so about 80 dB average is the clean limit at this sensitivity.

**Leakage (simple dipole model, port spacing ~19 mm):** far-field reduction against a single source is about 16 dB at 500 Hz, 10 dB at 1 kHz, 4 dB at 2 kHz, none above 3 kHz. Since the ear also loses ~6 dB, the net gain is large only below ~1.5 kHz. At 75 dB for the wearer, expect roughly 40–50 dB at 1 m: audible to a neighbour in a quiet room.

## Amplifier and wiring
MAX98357A ([data sheet](https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf)): 2.5–5.5 V, 2.4 mA quiescent at 3.7 V, no MCLK, accepts 44.1/48 kHz, filterless (the data sheet shows EMI with 12 in of unfiltered cable).
- Both chips share BCLK, LRCLK, DIN. SD_MODE picks left or right (pull-up values: Tables 5–6 of the data sheet, they depend on the I/O voltage). Pull low to shut down. Do not stop LRCLK while BCLK runs.
- **GAIN_SLOT to VDD = 6 dB**, to stay under the speaker's 1 W (my memory of the output-level formula: check). With the CMS-181345, also cap digital volume about 5 dB lower.
- 10 µF + 0.1 µF at each amp, plus shared bulk; allow 0.45 A peaks each.
- Twisted pair, ≤30 cm. Put footprints for a ferrite bead + 220 pF on each output, fitted with 0 Ω at first.
- **Firmware:** second-order high-pass at 300 Hz (required; PUI's power test high-passes at 850 Hz, so be careful), gentle boost 450–800 Hz, limiter. Without DSP, music will sound thin and may buzz.

## Chamber for the mechanical designer (mm)
Drawing: `swarm/docs/speakers/speaker-chamber.svg` and `.png`. x = along temple (0 = speaker centre, + toward ear tip), y = lateral (0 = inner face of head-side wall, + outward), z = up (0 = inner floor).

- **Section:** inner 8.0 (y) x 15.0 (z), walls 1.2, **outer 10.4 x 17.4**.
- **Speaker:** diaphragm facing the head. Pocket 18.3 (x) x 13.3 (z); body at y 1.8–4.3, z 1.8–14.8.
- **Gasket:** closed-cell foam frame 0.5 thick, outer 18 x 13, window 15.8 x 10.8, on a printed ledge at y 1.5, squeezed to 0.3. Ribs or foam on the back hold the speaker in.
- **Front cavity:** y 0–1.5, x ±7.9, from z 0 to 14.8; closed all round except the front slot.
- **Baffle/shelf:** solid 1.0 walls round the pocket (below it, z 0–1.8, y 1.5–4.3) so front and rear never meet.
- **Front slot:** 14 (x) x 1.5 (y) through the floor, centred at x 0, plus a 45° chamfer into the inner wall so it faces down and toward the ear (open area ≥ 20 mm²).
- **Rear cavity:** y 4.3–8.0, x −19 to +12, z 0–15, **at least 1.5 cc**, walled off from battery and boards.
- **Rear slot:** 16 (x) x 2.2 (y) in the roof, x −16 to 0, y 5.0–7.2. An outward-facing chamfer stops water pooling.
- **Second source:** body y 1.8–6.3, rear gap 1.7; check the lead exit and remove the 0.5 mm back tape.
- **Position:** x = 0 about **10 mm ahead of where the temple first rests on the ear**, roughly 90 mm behind the hinge (memory; fit on the wearer). Print test stubs at −8, 0, +8 mm and choose by ear.
- **Mesh:** adhesive acoustic polyester (or fine dust mesh, ~100–150 µm openings) over both slots from inside, on a 0.4 ledge. Open cloth, not a waterproof membrane, which would cost level. No tiny drilled grille holes.
- **Printing:** PETG or ASA, 100 % infill round the chamber, 0.2 nozzle for the gasket ledge. FDM leaks at seams: brush the inside with thin UV resin, glue the lid seam, seal wire holes. An air leak between front and rear loses bass first.
- **Wiring the SC18 springs:** solder 32 AWG near the fixed end of each contact, under 2 s; or use the 3-R version with pads.
- Implied front-cavity resonance ~9 kHz or higher, rear ~4–6 kHz (Helmholtz estimates).
- Wire both speakers in phase. Keep microphones well away from both slots.

## Risks, and what would change my mind
1. **Loudness and bass are estimates.** First print one temple stub, drive it from a phone through an amp breakout, and compare by ear and with a phone SPL app. If too thin or quiet, try the 32x9 (longer pocket, 4 Ω) before changing anything else.
2. **Single-source footprint risk is low** (two makers at 18 x 13), but the second source is 3–5 dB less capable in power.
3. Spring-contact soldering can melt the frame; buy spares.
4. Leakage above 2 kHz is inherent. If it annoys, cut treble in firmware.
5. If the temple cannot be 17.4 high: nothing smaller than 15.6 outer works with this driver (inner height 13.2 would need the front slot moved into the inner wall).

## Not verified
Current Mouser/DigiKey prices directly (Octopart aggregation only; Canadian shipping and lead time not checked, a few days from memory); ear geometry; ear-level SPL and leakage; PUI's THD and Thiele-Small data; AS01808AO-WP-R data sheet.

Saved data sheets: `swarm/docs/speakers/`.
