# R05 Bluetooth audio

Stock and prices: 23 December 2026.

## Decision: IOT747 IDC777-1

A pre-programmed Bluetooth 6.0 audio module for music, playback control and calls. It has 60 half-hole pads at 0.8 mm pitch on three edges and none underneath [2].

| | |
|---|---|
| Size | 11.8 × 22.2 × 3.2 mm (outline up to +0.5); board at least 13.5 mm high [2] |
| Stock, price | DigiKey.ca 5,900, CAD 51.68 each [1]. JLCPCB lists it with none in stock: hand-solder it afterwards |
| Playing | 5 mA at 3.3 V [2] |
| Connected or pairing | below 1 mA [2], so about a week on 200 mAh |
| Supply | VBAT 3.0–4.6 V from the cell; VDD_PADS from a 3.3 V regulator [2] |
| Audio out | differential analog (default), 1 Vrms, 30 mW into 16 or 32 Ω; or I2S [2] |
| Microphones | two analog inputs, echo cancelling for calls [2][3] |
| UART | ASCII commands, 9600 8N1 [3] |
| Charger | built in, 2–200 mA [2]; do not use it (see below) |

A twentieth of an ESP32's current, and no firmware of ours for music.

## Is the current plan right?

Mostly. One receiver on the left with a wire pair to the right speaker is right. Two corrections:

1. **The module cannot drive 8 Ω.** Put a stereo amplifier beside it.
2. **200 mAh is enough for music, not for music plus a hungry camera.**

| Cell, 90 % usable | 5 mW per speaker (my guess at normal level), 14 mA | 50 mW per speaker nonstop, 43 mA |
|---|---|---|
| 200 mAh | 13 h | 4.2 h |
| 1.5 Wh | 26 h | 8.5 h |
| 2 Wh | 34 h | 11 h |

Calculated from module 5 mA, amplifier idle 5 mA [4], controller 1 mA (estimate), speakers 3 or 32 mA.

If this cell also feeds the camera board, 4 h of normal music plus 30 min of video leaves the whole camera side 0.9 W (1.3 W without music). Above that, use a bigger or second cell.

## Firmware

**Out of the box** it appears as "AA-xxxxxx". Five buttons work without a controller: volume up (pin 23), volume down (5), play/pause/answer (24), back (25), forward (7), each switched to 3.3 V [3][5].

**To configure**, use a serial terminal and 3.3 V USB adapter: `SET NAME=…`, `SET GPIO_CONFIG=OFF OFF 00`, `SET DEEP_SLEEP=ON ON`, `WRITE`, `RESET` [3].

**A small controller is still needed.** The module cannot switch the camera on from a button. In button mode I found no documented "audio playing" output, so the idle amplifier (5 mA) would empty 200 mAh in 36 h. An ATtiny1626 reads the buttons and cell voltage, sends `MUSIC 11 PLAY` or `VOLUME 10 UP`, and enables the camera. With GPIO_CONFIG=OFF, pin 4 is high while audio plays [3]; the controller then enables the amplifier.

## Around it

| Part | LCSC | Stock, price |
|---|---|---|
| TPA2012D2RTJR stereo amplifier, QFN-20 4×4 | C7717 | 912, $1.62 |
| TPS7A0233DBVR 3.3 V regulator, SOT-23-5 | C5142805 | 3,856, $0.71 |
| ATTINY1626-MF, VQFN-20 3×3 | C5227674 | 8, $1.68 |
| or ATTINY1626-XU, SSOP-20 | C3235624 | 178, $2.04 |
| MPZ1608S221ATA00 ferrite, one per speaker lead | C76815 | 474,763, $0.015 |
| Per channel: 2 × 536 Ω, 5.6 nF, 2 × 2.2 µF [5] | not looked up | |

- No crystal or antenna to add [5]. Tie the amplifier's G0 and G1 to ground for 6 dB [4].
- Never wire pin 4 directly to the amplifier: its pull-up (up to 150 µA [2]) could enable it at start. Put 22 kΩ from the amplifier's enable pins to ground.
- Full volume gives about 2 Vrms, 0.5 W into 8 Ω. Check the speaker rating or cap it with `VOLUME_CONTROL`.
- Both speaker wires are live: twist them, ground neither. TI asks for an LC filter on long leads [4]; leave pads for it.
- Power-on is SYS_CTRL (pin 13) high for 20 ms [2]. Bring out UART, RST#, USB and VCHG as test pads.
- **Charger:** its limit is a software setting (default 200 mA) that a factory reset wipes; pin 23 high at boot triggers one [3]. Hold pin 23 low with 1 kΩ and use a charger chip with resistor-set current.
- **Antenna** [2]: antenna end at a board corner; no copper on any layer in the 8 × 4.44 mm area below it; ground vias along that area; component side away from the head; cell, magnet, hinge and wires at the other end. If range is poor, IDC767-1 takes an external antenna: CAD 51.68, 2,818 in stock [6].

## Second choice

ESP32-PICO-MINI-02-N8R2 (C2980306), 13.2 × 16.6 mm, 1,503 in stock, $5.58. It replaces the extra controller, but needs our own firmware and takes 101 mA playing, 20 mA connected [7]: 1.7 h on 200 mAh.

Rejected:

- **BM83:** 12 mA, but 15 × 32 mm [8]; DigiKey has 0, 56 due 22 February 2027 [9].
- **Feasycom BT1036:** 6 mA, from 10 × 11.9 mm [10]; DigiKey dropped the C version [11].
- **ESP32-S31:** 96 mA receiving [12]; none at JLCPCB.
- **JieLi chips:** in stock, but the public kit has no audio support [13].
- **Music through the camera chip, or two wireless halves:** no figures collected. One keeps the camera chip running; the other doubles cells and chargers.

## Not verified

- Currents are the maker's; I found no independent user report.
- Whether "below 1 mA" needs DEEP_SLEEP=ON (default off), and whether UART still wakes it then.
- Whether AAC is on by default (the manual contradicts itself).
- Canadian certification: claimed [2], number not seen.
- The December 2026 manual needs a login; I used the July 2024 one.
- Regulator and controller: stock seen, data sheets not opened.
- Loudness, hiss and range on a head. Test one module with an iPhone and an Android phone first.

## Sources

Copies of 2–5, 8 and the IDC767 data sheet: docs/bluetooth.

1. https://www.digikey.ca/en/products/detail/iot747/IDC777-1/21764286
2. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8937/IDC777-1.pdf
3. https://download.mikroe.com/documents/datasheets/IDC777-1_Command_Manual.pdf
4. https://www.ti.com/lit/ds/symlink/tpa2012d2.pdf
5. https://download.mikroe.com/documents/add-on-boards/click/bt-audio-4-click/bt-audio-4-click-schematic.pdf
6. https://www.digikey.ca/en/products/detail/iot747/IDC767-1/22079586
7. https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/bt/br-edr.html
8. https://static.chipdip.ru/lib/292/DOC011292890.pdf
9. https://www.digikey.ca/en/products/detail/microchip-technology/BM83SM1-00AB/12823501
10. https://www.feasycom.com/datasheet/fsc-bt1036.pdf
11. https://www.digikey.ca/en/products/detail/shenzhen-feasycom-co-ltd/FSC-BT1036C/19722538
12. https://documentation.espressif.com/esp32-s31_datasheet_en.pdf
13. https://github.com/Jieli-Tech
