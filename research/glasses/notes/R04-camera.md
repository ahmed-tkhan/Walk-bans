# R04: camera module

## Decision
**Buy the GC2053 flex module marked "2053-50-V1": [AliExpress 1005004683525067](https://www.aliexpress.com/item/1005004683525067.html), C$14.89, 26 sold (search page, 23 Dec 2026).** Use it for prototype and final board. Of the sensors with both a kernel [driver](https://github.com/LuckfoxTECH/luckfox-pico/blob/main/sysdrv/source/kernel/drivers/media/i2c/gc2053.c) and a [tuning file](https://github.com/LuckfoxTECH/luckfox-pico/tree/main/media/isp/release_camera_engine_rkaiq_rv1106_arm-rockchip830-linux-uclibcgnueabihf/isp_iqfiles) in the RV1103 SDK, it is the smallest with a full drawing and a usable cable.

Order the 78° lens (the one drawn). Add one 100° piece if offered: better view, same electronics, unknown depth.

Also buy one Luckfox SC3336 3MP Camera (B), [US$8.99](https://www.waveshare.com/sc3336-3mp-camera-b.htm), for the bench only. It plugs into a Pico Mini B and is the camera [Luckfox lists for the RV1103](https://wiki.luckfox.com/Cameras), so prove the software with it first.

**The head does not fit a 15 x 8 mm temple end.** It is 10 x 10 mm across.

## Chosen module
| Item | Value |
|---|---|
| Sensor | GC2053, 1/2.9", 1920x1080 at 30 fps, 2 lanes, RAW10 (driver) |
| Head | 10 x 10 mm, 8.5 mm high (all ±0.1) |
| Cable | 50 mm overall including head, so about 34 mm of free strip, 8.5 mm wide; tail 6 mm long, about 12.5 mm wide (scaled), 0.3 mm thick |
| Contacts | 24, 0.5 mm pitch, on the rear (steel plate) side |
| Lens | 78° (taken as diagonal), F2.0, distortion <1 %, infrared cut; threaded, manual focus (photo) |
| Rails | AVDD 2.8 V, DOVDD 1.8 V, DVDD 1.2 V |

**Pins**, read at full size from `docs/camera/GC2053_2053-50-V1_drawing.jpg` (listing picture 6):

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AF-VCC | NC | PWDN | RST | SDA | SCL | GND | GND | D0N | D0P | D1N | D1P |

| 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D2N | D2P | D3N | D3P | GND | CLKN | CLKP | GND | MCLK | DOVDD | DVDD | AVDD |

Leave 1, 2 and 13-16 open. The drawing is partly a template (it shows 1280x720, and its 2.2 mm focal length contradicts 78°), so check grounds and rails with a meter before applying power.

## For our board
- **Connector: LCSC C2919499** (HDGC 0.5K-HX-24PWB): 24 pins, 0.5 mm, 1 mm high, contacts on both sides, 3,201 in stock, US$0.28 (parts.py). Turning the flex over mirrors the pin order: settle it with the real part before layout. It is longer than R01's 12.8 mm board width, so put it along the long edge and fold the flex.
- Connector within about 35 mm of the head.
- Three regulators, 100 mA each. GC2053 currents not found; the larger [GC4653](https://www.chncamera.com/uploads/47368/files/GC4653-4MP-MIPI-Fixed-Focus-Camera-Module.pdf?rnd=739) draws 40 / 4.5 / 46 mA (2.8 / 1.8 / 1.2 V). I2C pull-ups to 1.8 V; 24 MHz clock.
- The Pico Mini connector supplies only 3.3 V, so the prototype needs a small adapter with these regulators.
- Software: enable the driver, write a device-tree node.
- **Use the RV1103, not the RV1103B:** the public RV1103B tuning sets I opened have no GC2053 (only SC200AI, SC4336P, SC450AI, SC850SL, PS5458).

## Fit
With 1.2 mm walls it needs about 13 x 13 mm outside and 12 mm depth. R01's front endpiece (14 x 14) works if made 12 mm deep instead of 10. Flex channel: 9.5 x 1.5 mm; the tail needs a 13 mm slot or an open shell.

## Cable length
The driver's link is 297 MHz, 594 Mb/s per lane; the [RV1103](https://www.lcsc.com/datasheet/C5307358.pdf) takes 1.5 Gb/s. A GC2053 module with 200 mm flex is sold, so 200 mm total is my limit. For our own extension: 150 mm total, 100 ohm pairs, ground between them, one joint (judgement).

## View and window
Landscape. Calculated from a 2.8 um pixel (memory) and diagonal angles: 78° gives 70 x 43°, 100° gives 92 x 61°; R15 wants 90-100° horizontal. Turned to portrait, 78° is only 43° wide.

Window (memory, judgement): 0.7 mm glass, anti-reflection coated both sides, 5.5 mm clear opening, at most 0.3 mm from the lens, black foam ring around the barrel. Never share it with the recording light. Fallback: 1 mm clear acrylic.

## Options
| Module | Size, mm | Tuning | Price | Verdict |
|---|---|---|---|---|
| GC2053 2053-50-V1 | 10x10x8.5 | yes | C$14.89 | **chosen** |
| [GC2053 DH3138-F2053 RTJN](https://www.aliexpress.com/item/1005013561027627.html) | 10x10x12.9 (108° lens) | yes | C$17.99 | **second source** |
| [GC4653 SZ-G4M53](https://www.aliexpress.com/item/1005012661901265.html) | no drawing | yes | C$14.68 | no pin list |
| SC3336 (B) | 25x24x24 | yes | US$8.99 | bench |
| [SC3336 flex](https://www.aliexpress.com/item/1005012802507724.html) | not given, large lens | yes | C$90.99 | no |
| [OV5647](https://www.adafruit.com/product/3508) | 8.6x8.6x5.2 | **no** | US$19.95, sold out | Raspberry Pi only |

The second source uses the same software and has a 200 mm flex, but 18 pins in another order (`docs/camera/GC2053_DH3138-F2053-RTJN_drawing.jpg`), so it needs an adapter flex.

## Risks
- **Biggest:** I found no report of a GC2053 running on an RV1103. Test on a Pico before ordering boards.
- The tuning file was made for another lens; corners may be tinted.
- 1080p leaves no stabilisation margin (R15 wanted 1296p).
- A small SC3336 module would change my mind.

## Not verified
Lens options, stock, minimum quantity and shipping (hidden on the listing); GC2053 data sheet and I2C address; connector drawing; low-light footage.
