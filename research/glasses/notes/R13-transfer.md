# R13: Moving videos, storage, antenna

Stock and prices: parts.py, 23 Dec 2026, USD. "(memory)" means not checked. Nothing was tested on hardware.

## Decisions for version 1

1. **Transfer by USB-C cable.** The same port charges. The glasses appear as a plain USB drive, no app.
2. **Storage is a 64 GB microSD card in a hinged socket inside the closed temple.** No outside slot, because of sweat.
3. **The card holds one FAT32 partition with videos only.** The glasses format it; new 64 GB cards come as exFAT (memory).
4. **The system sits on a small SPI flash chip** (part still open), so a dead card cannot stop the glasses.
5. **No Wi-Fi.**
6. **The Bluetooth antenna goes at the front end of the left temple.**

## What the owner sees

| Device | Behaviour |
|---|---|
| iPhone 15 or newer | Photos → Collections → Devices → Import ([Apple](https://support.apple.com/en-us/118280)). Accepts FAT32 and exFAT, but [only one data partition](https://support.apple.com/guide/iphone/external-storage-devices-iph95baac91f/ios) |
| Lightning iPhone | Needs Apple's Lightning to USB 3 Camera Adapter, or a computer |
| Android | Drive in the Files app. FAT32 is safest: Pixels read exFAT only [from Android 13](https://www.androidpolice.com/pixel-android-13-exfat-support-history/) |
| Windows, Mac | Normal removable drive |

[XREAL's Eye camera](https://tutorials.xreal.com/docs/accessories/eye/how-to-use/capture-and-file-management) already works this way on all of these.

Firmware rules:
- Apple also says thumb drives are not supported for photo import. Copy a camera's naming: `DCIM/100GLASS/GLAS0001.MP4`. Backup: the Files app.
- Split clips every 5 minutes. FAT32 stops at 4 GB, about 47 minutes at an assumed 12 Mbit/s.
- On plug-in: stop recording, unmount, show the drive. Check the file system afterwards.
- Draw at most 500 mA from a phone or computer. iPhones supply [up to 4.5 W](https://support.apple.com/en-us/105099).
- 1 GB takes about 50 s (estimate). The [public RV1103 setup](https://raw.githubusercontent.com/LuckfoxTECH/luckfox-pico/main/sysdrv/source/kernel/arch/arm/boot/dts/rv1103g-luckfox-pico.dts) limits the card to 25 MB/s.
- With R01's magnetic connector, the cable's USB-C plug needs a 5.1 kΩ pull-down, or phones will not power it (memory).

## Storage

| Part | LCSC | Size, mm | Stock | Price | Boots an RV1103? |
|---|---|---|---|---|---|
| **Socket, Hirose DM3CS-SF** | C202111 | about 14.4 × 15.5 × 1.83 | 4,666 | $1.13 | Yes, with a card |
| **64 GB card** | C56390997 or any good brand | 15 × 11 × 1 (memory) | 5 | $11.70 | Yes |
| SD-NAND 64 GB | C55590755 | 9 × 13 × 0.88 | 173 | $61.51 | Probably |
| eMMC 64 GB | C55090336 | 11.5 × 13 × 0.9 | 152 | $27.19 | RV1103BG2 yes, RV1103G1 unproven |

The [RV1103G1](https://www.lcsc.com/datasheet/C5307358.pdf) and [RV1103BG2](https://www.lcsc.com/datasheet/C54952088.pdf) data sheets both list SPI flash and SD/MMC as boot sources, so a bootable card is the recovery route.

The card works with both chips, can be swapped and costs least. This eMMC needs 1.8 V signals, and only the BG2, which the public Luckfox software does not cover, has its own port for it. SD-NAND is the fallback if the socket does not fit.

Allow about 16 mm of board width for the socket. Card supply: 3.3 V, 200 mA (memory).

## Wi-Fi: left out

The cable is faster. An ESP32 adapter peaks at [43.5 Mbit/s](https://raw.githubusercontent.com/espressif/esp-hosted-linux/master/README.md), so 1 GB takes over 3 minutes. R14 also rules out Wi-Fi while worn.

Reserve on the camera board:
- port SDMMC1 (RV1103G1 pins 16–21, RV1103BG2 pins 9–14)
- an empty 12 × 12 mm AP6256 footprint (C5248079, 3,979 in stock, $8.24), or test pads if space is short
- supply for its 1 A peaks
- 35 × 9 mm of metal-free outer wall for the Molex 1461530050 antenna (C916292, 36 in stock, $2.60)

## Antenna rules, left temple

Efficiency at 2.44 GHz near a 90 × 90 mm metal plate, read from [Molex's charts](https://docs.rs-online.com/6e3c/A700000014359548.pdf). Without metal it is 76 %.

| Distance | Metal flat behind | Metal edge-on |
|---|---|---|
| 5 mm | 14 % | 50 % |
| 10 mm | 30 % | 64 % |
| 15 mm | 53 % | 72 % |
| 20 mm | 64 % | 76 % |

1. From the front: hinge, antenna, module, speaker, battery. On a head, [eyewear antennas](https://comptes-rendus.academie-sciences.fr/physique/item/10.1016/j.crhy.2015.10.009.pdf) measured 20–35 % at the front end and 9–18 % between eye and ear.
2. Never put battery, speaker or board copper beside the antenna: a 12 mm temple leaves under 10 mm.
3. Keep speaker and battery 15 mm behind it (at least 10 mm) and hinge metal 10 mm in front. The speaker then starts about 30 mm behind the hinge metal.
4. Let the antenna end hang over the board's front edge, with no copper under it on any layer.
5. Keep hinge and speaker wires 5 mm away.
6. Mount the module at the outer wall, away from the skin. No metallic paint.

Range: about 10 m indoors (my estimate), worst with the phone in the right pocket.

## Biggest risk

An iPhone may not offer the import. Test the owner's own phone with a Luckfox board before ordering PCBs. If Photos and Files both fail, Wi-Fi moves into version 1.

## Not verified

- iPhone import from an RV1103, and real copy speed.
- Socket outline: numbers taken from the drawing's text. Check catalogue page 7 before layout.
- RV1103G1 starting from eMMC or SD-NAND.
- Exact values for a module's printed antenna: the charts show a flexible one near a large plate.

Data sheets: `docs/transfer/`.
