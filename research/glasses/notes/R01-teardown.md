# R01 teardown: size, weight and layout of real camera/audio glasses, and our envelope

## Recommendation
Build a slightly oversized Wayfarer: **temples 16.0 mm high x 9.0 mm thick outside** from hinge to 85 mm, tapering to 10 x 6 at the ear bend. **Right arm: main board, capture button, speaker, charge contacts. Left arm: battery, speaker. Camera in the right front endpiece, white LED in the left one** (mirrors Ray-Ban Meta). One 180-220 mAh pouch cell. Expect **65 g**; 75 g is safe, 60 g is a stretch. The hard part is not volume, it is getting the camera signals through the right hinge.

Tags: **[O]** page opened; **[S]** search-result summary only (not opened, treat as softer); **[M]** I measured it from a photo; **(memory)**; **(est)** my estimate.

## Real products

| Product | Weight | Battery | Camera / recording | Source |
|---|---|---|---|---|
| Ray-Ban Meta Gen 1 (2023) | 48-49 g | 160 mAh steel can | 12 MP, 1080p, 3 min max per clip; "up to 4 h" | [O](https://www.androidcentral.com/wearables/ray-ban-meta-gen-2), [O](https://engineering.fb.com/2026/06/23/production-engineering/how-meta-built-ultra-narrow-batteries-for-ai-glasses-meta-tech-podcast), [S](https://www.ray-ban.com/usa/v/how-long-can-ray-ban-meta-glasses-record) |
| Ray-Ban Meta Gen 2 (2025) | 52 g (other listing 49 g [S](https://www.target.com/p/-/A-94901811)) | 210 mAh; up to 8 h, 5 h audio | 3K30, clips up to 3 min | [O](https://www.androidcentral.com/wearables/ray-ban-meta-gen-2), [O](https://about.fb.com/news/2025/09/ray-ban-meta-gen-2-better-battery-life-video-capture/), Meta eng. link above |
| Ray-Ban Stories (2021), same family | - | 175 mAh typ. (0.67 Wh), LiPo pouch | 2 x 5 MP | [O](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/) photos |
| Oakley Meta HSTN | - | 852-856 mWh pouch in metal shell | 12 MP | [O](https://www.ifixit.com/News/112649/oakley-x-meta-hstn-smartglasses-teardown-cool-shades-tough-fix) |
| Meta Ray-Ban Display | - | 960 mWh / 248 mAh can | - | [O](https://www.ifixit.com/News/113543) |
| Xiaomi AI glasses | ~40 g [S](https://www.notebookcheck.net/Xiaomi-AI-Glasses-debut-as-alternatives-to-Ray-Ban-Meta-AI-Glasses-but-with-much-better-battery-life.1045149.0.html) | 263 mAh | 2K30, **45 min continuous**, 7 h music | [O](https://www.roadtovr.com/xiaomi-ai-glasses-meta-smart-glasses-features/) |
| Mentra Live | 43 g; 162x148x47 mm | 260 mAh | ~1 h video, 5 h+ music | [S](https://thegadgetflow.com/product/mentra-live-ai-glasses/specs/) |
| Xiaomi Mijia audio glasses | 40 g; front 144.9, temple 155, lens 53x39.8 | 10 h music | none | [O](https://www.mi.com/global/product/xiaomi-smart-audio-glasses/specs/) |
| Amazon Echo Frames 3 | 37.6 g | 6 h audio | none | [S](https://www.gearbrain.com/devices/179FA2377E4F11EE8C4DE0624A4EA963.html) |
| Bose Frames Alto | 45 g | 3.5 h music | none | [S](https://vrarwiki.com/wiki/Bose_Frames) |
| Brilliant Frame / Halo | 39 g / ~40 g | - | camera + display | [S](https://es.digitaltrends.com/vestibles/frame-lentes-inteligentes-pesan-solo-39-gramos/) |
| Cheap 1080p camera glasses | 35-43 g claimed | 250-290 mAh | claims 12 min to 1.5 h | [S](https://www.walmart.com/ip/19835969465), unreliable |
| Classic Wayfarer RB2140 | ~44-45 g | - | 50-22-150, lens height 41 | [S](https://www.visiofactory.com/en/sunglasses/all-sunglasses/ray-ban-wayfarer-rb2140-682731-50-22-transparent-light-brown.html) |

Ray-Ban Meta Wayfarer standard: temple 150, hinge-to-hinge 130.7 mm [S](https://www.bestbuy.com/site/questions/ray-ban-meta-wayfarer-gen-1-glasses-with-meta-ai-audio-photo-video-compatibility-clear-to-green-transitions-lenses-matte-black/6596885/question/8911962d-c106-3f0e-86c1-8de21c4219ae). **No source publishes temple height or thickness** for any of these; I found none for front thickness either.

## Measurements from photos [M]
Scale: the Murata Type 1LV radio on the Stories board is 10.0 x 7.2 mm ([Murata part, S](https://www.murata.com/products/connectivitymodule/wi-fi-bluetooth/overview/lineup/type1lv)); both sides of the photo agree at 22.6 px/mm (Stern photo 15). Accuracy about +/-10 %.

- Stories battery: cell **44 x 11 mm**, pack with protection board **51-55 mm**. Thickness not visible; 0.67 Wh suggests 3-4 mm (est).
- Stories main board: about **48 x 13 mm**, irregular, parts both sides, shield cans.
- Stories speaker: round, about **13 mm** diaphragm, ~15 mm with housing. Camera lens barrel block about 7 x 7 mm.
- Stories temple (photo 01, scaled by its battery, oblique view): about **12-13 mm high at the hinge, 16-18 mm further back** (+/-20 %).
- Gen 2-era Meta glasses, front view on a shop stand ([Commons](https://commons.wikimedia.org/wiki/File:Meta_Glasses_-_2.jpg), scale assumed 145 mm front): arm **~12-13 mm** high, camera window ring **~5 mm** diameter, endpiece ~11 mm high at the camera. The model is not certain.

## How they are arranged
- **Camera:** front endpiece, forward; indicator LED in the opposite endpiece ([Tom's](https://www.tomshardware.com/peripherals/wearable-tech/ray-ban-meta-glasses-review) [O]: camera top left of the frame as viewed from the front, i.e. wearer's right).
- **Arms:** one arm carries the processor board, the other the battery, a speaker in each (Oakley iFixit [O]). Stories: the battery came out of the left-speaker arm (Stern photo 01).
- **Controls:** capture button on top of the right arm near the hinge, swipe pad on the right arm for volume, power slider inside near the hinge; **two pogo pads at the nose bridge** charge from the case (Tom's [O]; slider position [S](https://www.ray-ban.com/asean/c/frequently-asked-questions-ray-ban-meta-smart-glasses)).
- **Hinge:** thin flex PCBs through the hinge; tearing them is the usual teardown damage ([Stern](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/), [iFixit](https://www.ifixit.com/News/112649/oakley-x-meta-hstn-smartglasses-teardown-cool-shades-tough-fix), both [O]). Patents route an FPC through an open hinge and frame, e.g. [Bose US10353221](https://patents.google.com/patent/US10353221) [O], [Amazon US10761346](https://patents.justia.com/patent/10761346) [S] (FPC kept at constant length so it does not crease).
- **Speakers:** in each arm just ahead of the ear, slot on the arm's edge toward the ear canal. iFixit's Display arm photo shows long meshed slots behind the battery [M]. Exact distances not published.
- **Antenna:** Stories board has a coax test/antenna connector next to the radio module [M]; antenna position in Meta products not verified.
- **Heat:** shield cans and the arm shell only; no vents seen. Meta limits clips to 3 min; Xiaomi caps continuous video at 45 min. I found no measured overheating cut-off.

## Envelope for our glasses (mm, height x thickness)
Walls 1.2 mm all round (inner = outer - 2.4). Station 0 = hinge axis, measured along the temple. Both arms have the same outside.

| Station | Outside | Inside | Contents, right arm | Contents, left arm |
|---|---|---|---|---|
| Hinge (0-12) | 16 x 10 | hinge block; flex channel 8 x 1.5 | hinge, flex exit | hinge, wire exit |
| 25 | 16 x 9 | 13.6 x 6.6 | button, board | battery |
| 50 | 16 x 9 | 13.6 x 6.6 | board (SoC, storage) | battery |
| 75 | 15 x 9 | 12.6 x 6.6 | charge contacts / speaker front | battery end, speaker front |
| Ear bend (~100) | 10 x 6 | 7.6 x 3.6 | wire/antenna only | wire only |

Speaker pocket: 78-95 mm, inside 12.6 x 6.6 x 17, so keep the full 15 x 9 section to 95 and taper 95-105. Board outline: **max 12.8 wide x 62 long** (stations 14-76), 0.8 mm thick, tallest part 2.4 mm on one side and 1.0 on the other (total 4.2 + 0.4 clearance + cover: fits 6.6). Battery: **max 12 wide x 4.5 thick x 55 long including protection board**, plus 0.5 mm swelling gap. Speaker: max 12 x 16 x 3.5, with a sealed rear volume and the port on the lower/inner edge, centre ~85 mm from hinge (est; adjust on a test print).

Overall: front **145 wide x 50 high**, lenses 50 x 41, bridge 22, temple **150** (bend starting ~100, est). Front rim 6 deep; right endpiece **14 w x 14 h x 10 d** for the camera (window 5 dia); left endpiece mirrors it for the LED.

**Charging/offload:** 4-pin magnetic pogo connector (5 V, D+, D-, GND) on the underside of the right arm around station 65-75, so one cable both charges and copies videos. Meta's nose-bridge contacts need a case and more wires through the hinge; do not copy that. A USB-C socket (about 9 x 3.2 mm plus walls) fits but lets sweat in and is stressed by the cable.

**Weight estimate (est):** front print 14, lenses 8, two arm shells 18, battery 5, board 5, camera+flex 2, speakers 4, hinges/screws 4, wire/glue/contacts 4 = **64 g**.

## Targets
| Target | Verdict |
|---|---|
| 20 x 12 temples | Easy upper bound; do not use it. 16 x 9 holds everything and already looks chunkier than a Wayfarer. |
| As slim as Ray-Ban Meta | Unrealistic: they use custom steel-can cells, 7-10 mm wide, and glued shells. Expect 1-3 mm more in height. |
| 60 g | Stretch. Needs nylon/thin walls and a smaller cell. Say 60-70 g; 75 g is the real limit. |
| 30 min video | Realistic if draw is <=1.2 W: needs ~0.75 Wh (200 mAh at 3.85 V) with margin (est). Xiaomi gets 45 min from 263 mAh. |
| 4 h music | Realistic with 200 mAh if the video SoC is fully off and a low-power Bluetooth chip plays (<=150 mW) (est). |
| Water resistance | Do not promise any. Printed shells leak; commercial IPX4 relies on glue. |
| Walls | 1.2 mm is fine for the arm if the shell is a screwed two-part clamshell with ribs; 1.6 mm costs 0.8 mm in both directions, take it only around the hinge screws. |

## Risks
1. **Camera flex through the right hinge** (about 16-24 conductors, fast MIPI pairs, folding). Mitigation: a custom JLC flex with a service loop in a hollow hinge, and bring-up with a flat cable before fitting the hinge. If it cannot be made reliable, fix the right temple rigid on unit 1.
2. **Power across the front:** battery left, board right means battery current crosses two hinges and the bridge (4+ wires, in a groove behind the brow). Alternative (all in one arm) is heavier on one ear and too long.
3. **Heat** in a sealed plastic arm at ~1 W: print in PETG or PA rather than PLA, put a thin copper strip from SoC to the outer face, and have firmware stop on temperature.
4. Speaker loudness from a small driver in a printed cavity; make the speaker pocket a swappable insert.

Would change my mind: a main board that cannot fit 12.8 x 62 (then 18 mm high arms), or a camera module with a flex too short or stiff for the endpiece.

## Not verified
- Temple height/thickness of Meta or RB2140: no published figure; my envelope comes from the parts, not from copying them. Buying calipers to a real Wayfarer would settle it.
- FCC internal photos: fccid.io, fcc.report and device.report refused automated access; I stopped there. The 2AYOA-4012 files are reported held until 2027 [S](https://fccid.io/2AYOA-4012).
- No Gen 1/Gen 2 internal teardown with dimensions found; layout is inferred from Stories and Oakley.
- Snap Spectacles numbers not found. Antenna placement, speaker-to-ear distance, clip thermal limits not found.
- Ray-Ban Meta battery side (which arm) not confirmed.

Photos used: `work/R01-teardown/img/` (contact sheets `contact.png`, `contact2.png`, `contact3.png`).
