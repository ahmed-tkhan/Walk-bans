# R08 Frame

**Decision: buy real lenses, print fit samples at home, then order front, temples and lids in black-dyed MJF nylon (PA12) from JLC3DP. Printed hinge with a 2 mm steel pin. The corner idea works: use it.**

Not a donor frame: its thin temples and hinges do not match a 10.4 mm thick temple, and the wires would need grooves cut into finished acetate. Not resin: brittle, and uncured resin is a skin allergen (memory).

Files in `docs/frame/`: `lens-outline.json` (lens, plus reference outer edge), `frame-spec.png` (sketch, not a drawing to scale from).

## What the original measures
Size 50: lens 50 x 41 mm, diagonal 54.8, bridge 22, temple 150, hinge value 133 ([Ray-Ban India](https://india.ray-ban.com/0rb2140-green-902.html)).
I measured the turntable photos on that page (camera fit, about +-1 mm, +-2 deg): front 142 mm wide, about 5 mm thick, front curve R 213 mm, each lens turned about 10 deg, front leaning about 21 deg against the temple, temple 10.8 mm high in front and 13.6 at the belly, bend about 107 mm behind the face, 40 deg down.
The traced lens, scaled to 50 x 41, gives a 54.6 mm diagonal against the listed 54.8.
The [camera version](https://india.ray-ban.com/ray-ban-meta-wayfarer-0rw4012536011m.html) measures 144 mm wide in its photos, with a 6 mm camera ring 66 mm from the middle.

## The corner idea: yes
Hinge inboard, temple end forms the visible corner. I turned the shapes through 0 to 90 deg in steps of 1 deg (plan view, front taken as flat):

- No collision; smallest gap 0.15 mm, the drawn seam.
- The camera looks past nothing, so no tunnel and no picture edge from the frame.
- Opening closes the seam, and the seam is the stop: 0.13 mm there equals 1 deg of aim. Print tolerance of +-0.3 mm is therefore about +-2 deg; file or shim once.
- Price: a visible vertical seam 3 mm outside each lens, 149 mm total width, and a camera window that faces sideways, unprotected, when folded.

## Specification (mm)
x = from the middle outwards, y = up from lens centre along the leaning front, distances "behind" are from the front face.

| Item | Value |
|---|---|
| Lens centres / bridge | x = +-36 / 22 |
| Front | x = 0 to 64 each side, 5.0 thick, bent around a vertical cylinder R 350 (lens turn about 6 deg) |
| Forward lean | 15 deg against the temple (less than the original, kinder to cheeks and camera) |
| Rim / brow / bridge bar | 4.5 wide / 5.5 high above lens / 7.5 high, underside at y = +9.5 |
| Outer edge | follow the reference list, cut at x = 64 |
| Temple front end | x = 64.15 to 74.55; y = +8 to +22.5, continuing the brow line; face cut 15 deg, flush with the front |
| Camera axis | x = 69.4, y = +16.5; parallel to the head's centre line, 2 deg inwards |
| Window | 8 dia x 1 clear disc, flush, fixed to the temple; pocket behind it up to 8.0 wide |
| Recording light | 2 dia, y = +10.5, walled off from the window |
| Left corner | same shape with a dummy ring |

**Hinge.** Vertical axis parallel to the leaning front, at x = 61.5, 2.65 behind the front's rear face. Eyes 4.8 dia. Stack from top: temple 2.3, gap 0.2, front 2.5, **wire window 4.5**, front 2.5, gap 0.2, temple 2.3 = 14.5. Pin: stainless dowel 2.0 x 14 (memory: ISO 2338). Print holes 1.7; drill temple eyes 2.0 (tight), front eyes 2.1 (free); seal the ends with glue. No spring hinge: it would move the camera.

**Temple.** Height 14.5 at the face, 17.4 from 20 behind to 80 behind, 10.4 thick, wall 1.2, inside 15 x 8. Taper to 9 x 6 at 100. Bend at 105, 40 deg down, R 20, tip 42 long. Flare 3.5 deg outwards, giving about 140 between the temples at the ear. Tip: 2 mm bendable wire core in a soft TPU sleeve, so it can be fitted by hand. Lid on the head side, 1.2 thick, from 18 to 90 behind, front hook plus three M1.6 x 5 screws.

**Lens and groove.** Replacement lenses for this model, size 50: [US$34.99 a pair, 85 % tint, 100 % UV, free shipping](https://www.thesunglassfix.com/ray-ban-rb2140-original-wayfarer-replacement-sunglass-lenses-50mm-wide-lenses). V groove 0.9 deep, 2.2 wide, bottom = outline + 0.1. Snap in from the front; clear silicone if loose. Let the groove follow a sphere, radius as a parameter (88 to 130). Scan the delivered lens and replace the outline before ordering nylon.

**Five wires.** Bose runs one flex past the pin with slack loops ([patent](https://patents.google.com/patent/US10353221)); a [Ray-Ban Stories teardown](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/) shows flex between two hinge eyes. Do the same:

- Put a 4 mm sleeve on the pin in the window; the wires wrap round its outer side, 90 deg open, 180 deg folded.
- Leave 3.5 mm slack in a free pocket 14 x 4 behind the hinge.
- Carry on in a rear channel in the brow, 3.0 x 1.6, closed with a glued strip.
- Best conductor: one single-layer flex strip, 0.07 thick, 4 wide, five 0.5 traces, about 0.36 ohm per line temple to temple. JLCPCB asks for at least [10 to 15 x thickness](https://jlcpcb.com/capabilities/flex-pcb-capabilities) for repeated bending; 2 mm is 28 x.
- My fatigue estimate (formula from memory): flex 15,000 folds, wire with 0.025 mm strands 6,700, ordinary 0.05 mm strands only 900.

**Material.** [JLC3DP PA12](https://jlc3dp.com/help/article/PA12-HP-Nylon): 48 MPa, 175 C heat deflection, +-0.3 mm, 72 h build; [dyeing offered](https://jlc3dp.com/capabilities/3d-printing-service/multi-jet-fusion), walls over 1.0 mm. HP's PA12 passed [skin irritation and sensitisation tests](https://mdmf.hkust.edu.hk/files/HP%20MJF%20-%20PA12%20-%20Biocompatibility%20Certificate.pdf) with fresh powder, undyed parts not specified. The result is matte black, not polished.
Home samples: PETG or ASA, 0.2 nozzle; temples lying on their outer side, front face down on supports. No carbon-fibre filament on skin (memory).

**Fit.** Printed nose pads at most 3.5 behind the rear face, or folded temples hit them, plus stick-on silicone. Comfort peaks near [0.34 N per side](https://ira.lib.polyu.edu.hk/bitstream/10397/108253/1/Zhang_Comprehensive_Study_Temple.pdf) for normal glasses; aim for 0.5 to 0.8 N here (judgement). Estimated weight without electronics: 34 g.

## Risks
1. Wire fatigue at the hinge: fold a sample 1,000 times first.
2. Seam steps: sand both parts together, assembled.
3. A camera module wider than 8.0 needs an 11.1 thick front end (150.5 total).

## Not verified
- Lens curve and edge thickness; whether lenses snap into nylon cold.
- Nylon price: only "from $1" is published. My guess is US$20 to 40 plus shipping.
- Bought hinges: no dimensioned drawing found; eBay pages were blocked.
- No openly licensed CAD fits: [one](https://www.myminifactory.com/fr/object/wayfarer-glasses-4524) is non-commercial and lists only an STL, [another](https://github.com/f1yn/project-helios) expects round lenses.
- Head widths, home filament data, hinge strength: not researched or tested.
