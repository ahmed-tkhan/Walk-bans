# R08: frame

**Decision: buy the lenses, print fit samples at home, then order front, temples and lids in black-dyed MJF nylon (PA12) from JLC3DP. Printed hinge, 2 mm steel pin. The corner idea works, so use it, but the camera chosen in R04 makes the corners 12.4 mm thick instead of 10.4.**

No donor frame: thin temples, unknown hinge sizes, and the wires would need grooves cut into finished acetate. No resin: brittle, and uncured resin is a skin allergen (memory).

In `docs/frame/`: `lens-outline.json` (lens and front outline as point lists), `frame-spec.png`.

## The original
Size 50: lens 50 x 41, diagonal 54.8, bridge 22, temple 150 ([Ray-Ban India](https://india.ray-ban.com/0rb2140-green-902.html)). Measured from its photos (±1 mm, ±2°): 142 wide, 5 thick, front radius 213, lean 21° against the temple, temple 10.8 to 13.6 high. The [camera version](https://india.ray-ban.com/ray-ban-meta-wayfarer-0rw4012536011m.html) measures 144 wide. My lens outline has a 54.6 diagonal.

## The corner idea: yes
Checked in plan view, 0 to 90° in 1° steps, with the curved front:

- No collision. Smallest gap 0.15, the seam itself.
- The front never enters the picture; no camera cable crosses the hinge.
- The seam is the stop: 0.13 mm there is 1° of aim, so ±0.3 print error is about ±2°. File or shim once.
- Price: a visible seam 3 mm outside each lens, 153 overall, and a window that faces sideways when folded. Use a hard case.

## Specification (mm)
x outwards from the middle; y up along the leaning front from lens centre; "behind" = along the temple from its top front corner.

| Item | Value |
|---|---|
| Lens centres; bridge | x = ±36; 22 |
| Front | x = 0 to 64 per side, 5.0 thick, bent to radius 350 (lens turns 6°) |
| Lean | 15° against the temple |
| Front outline | `front_half_outline`: 4.0 outside the lens, 5.6 along the brow, 3.0 at the seam |
| Bridge bar | y = +9.5 to +17 |
| Corner | x = 64.15 to 76.55, y = +8 to +22.5, flush with the front |
| Camera axis | x = 70.35, y = +15.1; straight ahead, 5° down |
| Window | 10 dia x 1, flush, on a ledge with 8.6 opening |
| Lens front | 2.4 behind the window's outer face |
| Pocket | 9.2 dia for the barrel, then 10.3 square for the base |
| Recording light | 1.5 dia, x = 74.75, y = +9.9, own hole, 6 deep at most |
| Left corner | same, dummy ring |

The pocket fits R04's head (10 x 10 base, 8.9 barrel, 8.5 long; step depths scaled from its drawing). Its 8.5 cable has 3.5 below the base to bend, but must be folded before the inside narrows to 8. A head up to 7.8 wide would bring back 10.4 corners and 149 overall.

**Hinge.** Axis parallel to the leaning front, x = 61.5, 2.65 behind the front's rear face. Eyes 4.8 dia. From the top: temple 2.3, gap 0.2, front 2.5, **wire window 4.5**, front 2.5, gap 0.2, temple 2.3. Stainless dowel 2.0 x 14 (ISO 2338, memory). Print holes 1.7; drill temple eyes 2.0 (tight), front eyes 2.1 (free); seal ends with glue. I found no optical hinge with a drawing; [FLOWLINK](https://www.mido.com/en/exhibitor-news/wobe-presenta-flowlink-la-cerniera-per-smart-glasses) passes cables but shows no price or shop.

**Temple.** 12.4 thick (10.3 inside) to 30 behind, 10.4 (8 inside) from 45. Height 14 at the front, 17.4 (15 inside) from 20 to 80, 9 x 6 at 100. Bend at 105, 40° down, radius 20, tip 42: bendable 2 mm wire in a TPU sleeve. Flare 3.5° outwards, about 140 apart at the ears. Lid on the head side, 15 to 90, front hook, three M1.6 screws. The camera enters there and slides forward.

**Five wires.** Use one single-layer flex, 0.07 thick, 3.0 wide, cut to shape. [Bose](https://patents.google.com/patent/US10353221) and [Ray-Ban Stories](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/) also run flex through the hinge.

- Channel in the brow's rear, 3.2 x 1.4, from 1.2 above the lens, closed with a 1.0 strip; then down beside the lens, under the upper front eye.
- Around a 4.0 sleeve on the pin, in through a notch in the lid's front edge, with 3.5 slack behind it.
- A 0.5 trace is about 0.36 ohm temple to temple: share width by current.
- Fold life, my estimate (formula from memory): flex 15,000, wire with 0.025 strands 6,700, with 0.05 strands 900. Radius 2 is 28 x thickness; [JLCPCB asks 10 to 15](https://jlcpcb.com/capabilities/flex-pcb-capabilities).

**Lenses.** [Size 50 replacements](https://www.thesunglassfix.com/ray-ban-rb2140-original-wayfarer-replacement-sunglass-lenses-50mm-wide-lenses), US$34.99 a pair, free shipping. V groove 0.9 deep, 2.2 wide, centred 2.2 behind the face, bottom at outline + 0.1, following a sphere of radius 88 to 130 (parameter). Snap in from the front. Scan the real lens before ordering nylon.

**Material.** [PA12](https://jlc3dp.com/help/article/PA12-HP-Nylon): 48 MPa, ±0.3 mm, walls from 1 mm, heat deflection 175 °C; [dyeing offered](https://jlc3dp.com/capabilities/3d-printing-service/multi-jet-fusion). HP's PA12 [passed skin tests](https://mdmf.hkust.edu.hk/files/HP%20MJF%20-%20PA12%20-%20Biocompatibility%20Certificate.pdf) with fresh powder; dye is not mentioned. Home samples: PETG, 0.2 nozzle, temples on their outer side, front face down on supports.

**Fit.** Nose pads up to 9 behind the front (folded temples pass at 11), plus silicone. Aim for 0.5 to 0.8 N per side (judgement; [0.34 felt best](https://ira.lib.polyu.edu.hk/bitstream/10397/108253/1/Zhang_Comprehensive_Study_Temple.pdf) on normal glasses). About 34 g without electronics.

## Risks
1. Flex breaking at the hinge: fold a sample 1,000 times first.
2. Seam steps: sand the parts assembled.
3. Thin rim (3.0) carrying the hinge.

## Not verified
- Anything physical or in 3D; hinge strength; the flex path.
- Lens curve and thickness; cold snap-in.
- Nylon price (my guess US$20 to 40 plus shipping); dyed nylon on skin.
- Head widths, home filaments, pin and screw supply.
