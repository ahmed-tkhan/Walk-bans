# R11 - Fast path: what can be bought today

Prices: USD converted at 1.4347 CAD (Bank of Canada, 22 Dec 2026, https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?recent=1). HST 13% and shipping not included unless said. "(search)" = seen only in a search summary, page not opened. "(est.)" = my estimate.

## Recommendation

**Do not build a wearable stepping stone. Go straight to the custom board.** Buy two cheap things first, about CAD 150 all in (est.):

1. **One HeyCyan-app camera glasses** (about CAD 100, US$69.99 deal, https://www.cultofmac.com/deals/smart-camera-sunglasses). It is the benchmark to beat and a layout lesson. Wear it, then open it.
2. **One Luckfox Pico Mini B + SC3336 camera** (US$9.99-15.99 + US$8.99, https://www.waveshare.com/luckfox-pico-min.htm, https://www.waveshare.com/product/luckfox/cameras/sc3336-3mp-camera-b.htm). A software bench for the RV1103 while boards are made. Not a wearable. Only useful if the custom board uses RV1103.

Why no stepping stone:
- A home-built one (Build A below) costs CAD 430-490 with tax, which is the whole CAD 400 budget, and teaches little: its camera is a closed box.
- No module found fits a normal temple. No donor was found with spare room.
- If a wearable is wanted *now*, buy it. That is not a project milestone.

## The benchmark: what we are up against

| Product | Price CAD | Video | Weight | Run time | Catch |
|---|---|---|---|---|---|
| Ray-Ban Meta Gen 3 Wayfarer | 599 | 3K | not found | up to 9 h mixed use | Meta app and account (memory) |
| Ray-Ban Meta Gen 2 Wayfarer | 519 (586 with HST) | 3K, "up to 60 fps" at launch | about 52 g (search) | up to 8 h mixed use | same; short clips, about 3 min by default (memory) |
| HeyCyan class (V821-based) | about 100 | 1080p | about 41 g | 40-60 min video (search) | mediocre picture, weak music |

Sources: https://iphoneincanada.ca/2026/09/24/meta-ray-ban-smart-glasses-2026 , https://www.iphoneincanada.ca/2025/09/17/ray-ban-meta-gen-2-glasses-debut-pricing-from-519-in-canada/ , https://www.tomsguide.com/computing/smart-glasses/ray-ban-meta-gen-2-review (search).

Gen 2 fits under the CAD 700 cap. If the owner only wants the result, buying it beats anything we can build.

## Cheap complete camera glasses: be blunt

- Tested review of a HeyCyan rebrand (VolkanoX): 1080p "strictly average", daylight lacks detail, night unusable, music loses detail, recording LED defeated by tape, proprietary charger. https://stuff.co.za/2026/11/10/volkanox-hey-cyan-ai-glasses-review-metas-budget-cousin/
- 3-minute clip segments, about 4 h music, 5 GHz Wi-Fi transfer to the app: https://www.cultofmac.com/deals/smart-camera-sunglasses . Clips can be set to 12 min; maker advises 3: https://heycyan.net/docs/user-manual/basic-settings
- One M02 manual: 290 mAh, 7-9 h music, **40-60 min video** (search; https://manuals.plus/asin/B0FXQFXHMP refused the fetch).
- Listings say two chips: Jieli JL7018F (Bluetooth audio) + Allwinner V821 (camera, Wi-Fi), sensor IMX219 or GC05A2 (search, unverified, e.g. https://miot-store.com/products/m02-8mp-camera-ai-smart-glasses-with-photochromic-lensesred). **This split matters for us:** a cheap audio chip stays on; the camera chip powers up only to record.
- "4K", "8K", "32MP" listings are marketing. Do not buy on spec sheets.
- Meets the targets for weight, music and recording. Misses on picture quality and on a tamper-proof white light. Check the LED colour before buying. Not verified: that this exact listing ships to Canada (Best Buy Canada lists many clones).
- Mentra Live (43 g, 1080p, 260 mAh, open OS) is US-shipping only: https://mentraglass.com/live

## Audio donor glasses

| Donor | Price | Music | Openable temple / room | Sound |
|---|---|---|---|---|
| Lucyd Lyte (Wayfarer style exists) | CAD 209-259 at New Look (currency not labelled) | 6.5-8 h | no teardown found; arms already thick, charge port on each arm | thin, little bass |
| Bose Frames Alto (used) | not checked | - | yes: glued cover, heat and pry; holds battery (replacement 110 mAh), board and speaker | - |
| Soundcore Frames | US$149-199 at launch (search) | 5.5 h (search) | fronts snap off; reported discontinued (search) | - |
| JLab JBuds Frames (clip-ons) | US$49 (search) | 8 h (search) | clip to temples under 4 mm | poor review (search) |

Sources: https://www.newlook.ca/pages/smart-glasses , https://the-gadgeteer.com/2023/04/16/lucyd-lyte-smart-eyewear-review-glasses-with-built-in-audio-features/ , https://the-gadgeteer.com/2021/04/25/lucyd-lyte-wayfarer-bluetooth-glasses-review/ , https://www.ifixit.com/Guide/Bose+Frames+Alto+Battery+Replacement/202556

**Do not cut a donor open to fit a camera.** The temples are full. Bolt the camera to the outside.

## Self-contained cameras and boards

| Unit | Size mm / g | Power | Sound | Start | Video | Price | Verdict |
|---|---|---|---|---|---|---|---|
| Hawkeye Thumb 4K | 49x22x13.5 / 15.5 | 5-23 V, 300 mA max at 5 V (another seller: 500) | yes, harsh | button, beeps | 4K30, 2.5K, 1080p; 170 deg; gyro data only | US$69.99 (search) = CAD 100 | **best fit** |
| RunCam Thumb Pro W | 54x25.5x21 / 16 (search) | 5 V external | - | - | 4K | - | thicker |
| RunCam Thumb 2 | 55x27.5x26 / 27 | 5 V, 0.5-0.65 A measured | poor | powers up; 3-pin UART | 4K/2.7K/1080p, EIS | CAD 147.99, out of stock | too big |
| Insta360 GO 3S | 39 g | own 310 mAh, about 38 min (search) | yes | button | good, stabilised | CAD 349.99 | clip-on, not glasses |
| Luckfox Pico Mini B | 28.14x21 board | USB 5 V | **no mic pins on the pinout** | GPIO | RV1103, we write it | about CAD 30 | bench only, no Wi-Fi |
| Luckfox Pico Zero | Pi-Zero-like, about 65x30 (est. from photo) | USB-C | mic on board | button | RV1106G3, Wi-Fi 6 | US$42.99 | too big |

Sources: https://oscarliang.com/hawkeye-thumb-4k-camera/ , https://www.hobbyrc.co.uk/hawkeye-4k-thumb-fpv-camera , https://oscarliang.com/runcam-thumb-2 , https://rotorvillage.ca/runcam-thumb-2-4k-camera , https://store.insta360.com/ca/product/go-3s , https://www.insta360.com/specs/go3s (search), https://www.waveshare.com/luckfox-pico-zero.htm , Mini B size and pinout: https://www.waveshare.com/img/devkit/Luckfox-Pico-Mini/Luckfox-Pico-Mini-details-size.jpg and .../Luckfox-Pico-Mini-details-inter.jpg

## Build A - "ready within a week of parts arriving" (if a home-built one is insisted on)

Uncut audio sunglasses + camera pod on the right temple. No software.

| Item | CAD |
|---|---|
| Lucyd Lyte Wayfarer | 209-259 |
| Hawkeye Thumb 4K (Banggood; Canada shipping not verified) | 100 |
| 1S protected LiPo, about 800 mAh (est.) | 15 |
| USB-C charger + 5 V boost, at least 1 A (est.) | 25 |
| Slide switch, white LED, resistor, wire, 64 GB microSD (est.) | 30 |
| **Total / with HST** | **379-429 / 430-485 + shipping** |

Steps:
1. Bench: power the camera from the boost board; record; measure current; pull power mid-clip and see whether the file survives.
2. Print in PETG: camera cradle at the hinge, battery and boost box behind the ear, both on the **right** temple so no wire crosses a hinge. Strap or snap on; glue nothing to the donor.
3. Solder: battery - charger/boost - switch - camera 5 V and ground. White LED with resistor on the switched 5 V, so it is lit whenever the camera has power.
4. Use: switch on, press the camera button, listen for the beep; press again **before** switching off. Music pairs to the Lucyd as usual.
5. Files: pull the microSD or use USB-C.

Result:
- Weight about 80-90 g (est.), lopsided. Misses the 75 g target.
- Temple about 26 x 17 mm over the camera (est.). Misses 20 x 12.
- Video 2.5K or 1080p, sharp enough in daylight, weak dynamic range, fisheye, no in-camera stabilisation.
- Recording about 60-100 min (from 800 mAh and 300-500 mA). Music 6.5-8 h.
- Learn: balance, lens aim (tilt), where a button should be, wind noise. Nothing about the chip, firmware or board.

## Build B - "good enough to wear in public"

**No DIY build from today's modules qualifies.** The smallest good camera box makes a temple twice as thick as the target; the Linux boards lack a microphone or are too long. So Build B is a purchase:

| | B1 HeyCyan class | B2 Ray-Ban Meta Gen 2 |
|---|---|---|
| Shopping list | glasses (about 100) | glasses 519 |
| With HST | about 115 + shipping | 586 |
| Weight | about 41 g | about 52 g |
| Video / time | 1080p average, 40-60 min | 3K good; time per charge of continuous video not found |
| Solder / program | nothing | nothing |

Steps: order; install the app; test a 3-minute clip indoors and outdoors; check A2DP music and buttons; check that transfer works without an account or cloud; keep the files. For B1, then heat and open the temples and record: battery size per side, board outlines, flex through the hinge, antenna position, speaker box volume, microphone ports.

Learn for our board: real volume budget, two-chip power architecture, clip segmentation, what picture quality cheap silicon gives, and the bar we must clear (more than "average" 1080p, 30 min, a white light that cannot be skipped).

## Numbers for the rest of the team

- Benchmark: 41-52 g; 290 mAh gives 40-60 min video (search); 3 min segments.
- Power-budget sanity: an FPV 4K camera draws 1.5-2.5 W.
- Bose Alto replacement cell 110 mAh per side.
- Mini B board 28.14 x 21 mm: a 21 mm board is already too tall for a 20 mm temple with walls. Custom board must be about 14-16 mm wide (est.).

## Risks and what would change my mind

- Risk of skipping: nothing wearable for weeks, and a first custom board may fail. Mitigation: the Luckfox bench proves camera, encoder and power-loss-safe files before the board arrives (audio needs separate proof: the Mini has no mic pins).
- I would build A if the owner wants a self-made working pair within two weeks and accepts spending most of the budget on a throwaway.
- I would switch to a Luckfox-style module path if a small RV1103/V851 module with mic and Wi-Fi under about 18 mm wide turns up.
- If the team picks V851s, buy a V851 bench board instead of the Luckfox.

## Could not verify

- Any teardown with measured free space in any donor; Lucyd internals, weight and Wayfarer SKU price.
- Canada shipping for the Hawkeye and the cheap glasses; Amazon.ca listings (none surfaced); Best Buy Canada prices (403).
- Hawkeye file safety on power cut; auto-record setup needs a composite-video monitor.
- Ray-Ban Meta clip limit and account rule; Gen 3 weight.
- HeyCyan chipset and battery figures (listings only).
