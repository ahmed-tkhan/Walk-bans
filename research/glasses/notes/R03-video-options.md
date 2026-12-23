# R03: ready-made video boards

**Decision:** keep the custom RV1103 board, with the Luckfox Pico Mini B as the bench board. I found no ready-made board that could go straight into a temple.

Prices and stock are from 23 December 2026. An asterisk (*) means I saw the fact only in a search summary, because the page was blocked or I did not open it.

## Is there a ready board at most 16 mm wide?

No. I found none that records 1080p with sound, is sold singly and has public software. The narrowest I found on sale with public software is the Pico Mini B, at 21 mm. I did not search AliExpress or Taobao themselves, where a narrower one is most likely to turn up.

Two boards are narrow enough but fail on the rest:

- **Board inside cheap camera glasses (Allwinner V821 chip):** about [10 x 50 mm, 1080p at 30 fps](https://finance.sina.cn/2025-06-03/detail-ineyvkur6257180.d.html). I found it only inside finished glasses, with no public firmware. Only [the phone app](https://github.com/FerSaiyan/Alternative-HeyCyan-App-and-SDK) has an open version.
- **Seeed reGoggles main board (Allwinner V881 chip):** 13 x 67 mm*, so also too long. [Seeed's page](https://www.seeedstudio.com/regoggles) says it is still in development and shows no price or downloads.

## What to buy and order

- **Bench:** [Luckfox Pico Mini B](https://www.waveshare.com/luckfox-pico-min.htm), US$9.99 to 15.99 depending on version, [just over 4 g](https://habr.com/en/articles/852376). Use the [SC3336 camera](https://wiki.luckfox.com/Luckfox-Pico-Plus-Mini/CSI-Camera), the one Luckfox documents for it.
- **Final board:** RV1103G1 (C5307358, 337 in stock, US$10.53), not RV1103BG2. Waveshare lists the G1 on the Pico Mini, so the recording program, camera driver and tuning file should carry over. I did not check whether the BG2 runs the same software.
- **Backup chip:** ESP32-P4NRW32X (C54540373), 1,560 in stock at US$8.65. The brief lists only the ESP32-P4NRW32, which is out of stock.

## Options checked

| Option | Size, mm | Power while recording | Software | Verdict |
|---|---|---|---|---|
| Luckfox Pico Mini B (RV1103) | [28.1 x 21.0](https://www.waveshare.com/img/devkit/Luckfox-Pico-Mini/Luckfox-Pico-Mini-details-size.jpg) | Not found | Public SDK, English documents | **Bench board** |
| Luckfox Pico Zero (RV1106) | [65 x 30](https://www.waveshare.com/luckfox-pico-zero.htm) | Not found | Same family, Wi-Fi on board | Too wide |
| Avaota F1 (V821) | [35 x 22](https://www.cnx-software.com/2025/04/17/avaota-f1-a-tiny-camera-board-based-on-allwinner-v821-risc-v-soc-with-built-in-wifi-and-64mb-ddr2/) | [283 to 295 mW](https://finance.sina.cn/2025-06-03/detail-ineyvkur6257180.d.html), chip only, maker's figure | [Open board files](https://github.com/AvaotaSBC/AvaotaF1), SDK in Chinese | Best chip on paper, but JLCPCB has none |
| LicheeRV Nano W (SG2002) | [35.6 x 22.9](https://wiki.sipeed.com/hardware/en/lichee/RV_Nano/1_intro.html) | [About 500 mW](https://habr.com/en/articles/880230), chip only, AI included. Board idles near 0.7 W | Public SDK, microphone on board | Too wide, and JLCPCB has no SG2002 |
| M5Stack Stamp-P4 (ESP32-P4) | [29.8 x 22.0 x 4.3](https://docs.m5stack.com/en/core/Stamp-P4) | Not found | Public, English, [H.264 at 1080p30](https://components.espressif.com/components/espressif/esp_h264) | Backup route |
| OpenIPC Thinker (SSC338Q) | [25 x 25](https://docs.openipc.org/hardware/openipc/vtx/fpv-thinker-aio/) | Not found | Public firmware | Too wide, needs two battery cells |
| Hawkeye Thumb 4K | [49 x 22 x 13.5](https://www.firstquadcopter.com/reviews/hawkeye-thumb-ultra-light-4k-camera) with case | Not found | Closed (memory) | Records by itself, cannot be adapted |
| RunCam Thumb 2 | 55 x 27.5 x 26* | Up to 3.5 W* | Closed (memory) | Too big and too hot |
| V851s chip | Needs our own board | Not found | [Camera only on Linux 4.9](https://github.com/YuzukiHD/TinyVision) | 169 in stock, no gain over RV1103 |

## What would make me drop the RV1103

Start time. A user reports 6 to 8 s to boot a Luckfox board with the related RV1106*. If the Pico Mini B cannot save its first frame within about 3 s of power-on, even with a fast-start image, I would move to the ESP32-P4NRW32X, which runs no Linux. The 3 s limit is my judgement.

Sleeping instead of switching off may not help. The best figure reported for a Luckfox board is 22 mA at 5 V*, which empties a [270 mAh glasses battery](https://p.globalsources.com/IMAGES/PDT/SPEC/662/K1226787662.pdf) in about 9 hours.

The ESP32-P4 is unproven too: one user recorded 1080p to a card at only about 5 fps*.

## Not verified

- **RV1103 power while recording:** I found no figure. Measure it on the Pico Mini B before fixing the battery size.
- **Sound on the Pico Mini B:** the chip has an audio codec, but I did not check that the board brings out the microphone pins.
- **Fast start:** Luckfox's notes mention it for the RV1106*. I did not confirm it for the RV1103.
- **Canadian supply:** Waveshare offered the board without a stock count. RobotShop showed 5 in stock at 11.29, currency unclear*.
