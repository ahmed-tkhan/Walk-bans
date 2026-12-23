# R07 Power: cell, charger, rails, run time, heat (23 Dec 2026)

## Decision
**The layout is right, the battery pocket is too small.** Keep one cell left beside the Bluetooth board, camera and USB-C right, five lines. But 30 x 14 x 6.5 mm holds only about 120 mAh ([list](https://www.powerstream.com/li-pol.htm)): 20 minutes of video.

**Cell: Renata ICP621333PA-01**, 240 mAh, 0.89 Wh, at most 35 x 13 x 6.7 mm, 5.5 g, safety circuit built in ([sheet](https://asset.conrad.com/media10/add/160267/c1/-/en/000252027DS01/adatlap-252027-renata-litium-polimer-akku-37-v-240-mah-35-x-13-x-67-mm-icp621333pa.pdf)). CAD 21.42, 11 at Mouser ([Octopart](https://octopart.com/search?q=ICP621333&currency=CAD)); buy two. Second source, same pocket: PowerStream GM651235 with protection, 190 mAh (32 min), 36 x 12.5 x 6.7 mm, US$11.78 ([sheet](https://www.powerstream.com/lip/GMB651235.pdf)).

**Pocket: 38 x 13.4 x 7.4 mm**, 10 % swelling room; fits R08's 15 x 8 mm inside. Left arm, mm behind the front: cell 18-56, Bluetooth board 56-81, speaker 81-99. R08 must keep the full section to 99, not 80.

**Weak point:** recording draws about 280-330 mA. The cell allows 240 mA continuous, 480 mA "non-continuous". Acceptable only because heat limits clips to about 10 minutes.

**Rejected:** BETAFPV LAVA II, 280 mAh, 54 x 10 x 6 mm, CAD 29.99 for five at [Rotor Village](https://rotorvillage.ca/betafpv-lava-ii-1s-280mah-hv-95c-lihv-battery-bt2-0-5pc), Manitoba. With R05's module it runs past the temple bend, or stacked needs a 13.5 mm thick arm (limit 12). No data sheet or protection found.

| Job | Part | LCSC | Stock; USD |
|---|---|---|---|
| Charger, power path (left) | BQ25185DLHR: 4.20 V, 120 mA, thermistor on cell | C19725033 | 12,278; 1.68 |
| 0.9, 1.8, 3.3 V (right) | **EA3036CQBR**, three 1 A bucks | C570857 | 13,403; 0.28 |
| Fallback 0.9 V | TLV62569DBVR, 2 A | C141836 | 521,366; 0.08 |
| Fallback 1.8, 3.3 V | TLV62568DBVR, 1 A | C163219 | 15,973; 0.08 |
| Protection, bare cells only | DW01A + FS8205A | C351410, C908265 | 40,374, 46,476; 0.12 |
| USB-C (right) | TYPE-C-31-M-12 | C165948 | 190,110; 0.19 |

Luckfox powers its RV1103 board from the EA3036C; R02 agrees. R05's controller reads the cell voltage: close the file at 3.4 V, power off at 3.3 V.

```
RIGHT USB-C 5 V --line 1--> LEFT BQ25185 <-> 2 A fuse <-> cell
BQ25185 SYS --> Bluetooth, amplifier
BQ25185 SYS --> load switch --line 3--> RIGHT EA3036C
line 2 = ground; lines 4, 5 = right speaker
```
- Line 3 must come from this switch, never straight from the cell. The switch also turns the camera on, so a left-hand record button needs no sixth line.
- R08's flex (0.5 mm traces, 0.36 ohm each) loses 0.24 V while recording. Make ground and line 3 wider, 1.2 mm: 0.10 V.

## Power figures found
| What | Figure |
|---|---|
| **RV1103 recording** | **none found, by me or R02** |
| RV1103 idle; RV1106 board working (R02) | 0.42 W; about 1 W |
| RV1106 board, maximum (`docs/rv1103/Core1106_Power_Consumption_Reference_V1.0.xlsx`) | 2.4 W; 0.9 V rail 1.21 A |
| Similar chips, 1080p, makers' figures | [T31](https://datasheet.sic-components.com/T31-INDUS_PB.pdf) 0.40 W; [SG2002](https://stm32world.com/images/3/39/SG2002_Datasheet_V1.0_EN.pdf) 0.5 W |
| Ray-Ban Meta Gen 1, calculated from [160 mAh](https://engineering.fb.com/2026/06/23/production-engineering/how-meta-built-ultra-narrow-batteries-for-ai-glasses-meta-tech-podcast) and [run times](https://www.androidcentral.com/gaming/virtual-reality/oakley-meta-hstn-smart-glasses-battery-life-review) | 1.2 W video, 0.18 W music |
| Bluetooth playing | R05's module 5 mA; [BM83](https://www.farnell.com/datasheets/3622828.pdf) 12 mA; [ESP32](https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/br-edr.html) 103-193 mA |

## Budget (`work/R07-power/budget.py`)
Watts at the cell, 90 % usable; high case in brackets.

| Mode | Low / typical / high W | 0.89 Wh (chosen) | 1.5 | 2.0 | 2.5 |
|---|---|---|---|---|---|
| Standby | 0.002 / 0.004 / 0.008 | 8 days (4) | 14 | 19 | 23 |
| Music 75 dB | 0.04 / 0.08 / 0.12 | 9.6 h (6.8) | 16 | 22 | 27 |
| Music 80 dB | 0.12 / 0.16 / 0.24 | 4.9 h (3.4) | 8.3 | 11 | 14 |
| Record 1080p30 | 0.66 / 1.18 / 1.77 | **41 min (27)** | 69 | 92 | 115 |
| Record + music | 0.70 / 1.26 / 1.89 | 38 min (25) | 64 | 86 | 107 |

Typical meets both targets; high misses video, and music only when loud.

## Heat
1.18 W warms a 100 x 16 x 9 mm temple about 24 K.

| Skin side passes 43 °C after | 25 °C room | 30 °C | 35 °C |
|---|---|---|---|
| Plain shell | 9 min | 5 | 2 |
| Metal spreader outside, 1 mm air gap at skin | never (41 °C) | 16 | 7 |

The outer face then reaches about 56 °C, above R14's 48 °C; staying below needs about 0.9 W. Use spreader, gap, 10-minute clips and thermistor cut-off.

## What would change my mind
Test first: a Luckfox Pico Mini recording through a USB meter. Up to 0.86 W the cell stays within its continuous rating. Above 1.5 W, take the LAVA cell and a thicker arm.

## Not verified
- IEC 62133-2 and UN 38.3 papers (R14 rule 1); Renata's sheet names none.
- BQ25185 and EA3036C sheets not opened: settings from memory. On USB, BQ25185's output must stay below the Bluetooth module's 4.6 V.
- Fuse, load switch, thermistor not picked; left board not laid out, 25 mm is tight.
- Shipping to Canada (PowerStream, Mouser); Mouser refused my page reader.
- Assumed: storage, LED, standby, converter and heat-transfer figures.
