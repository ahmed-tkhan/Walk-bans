# Music board (left arm), 26 x 14.4 x 0.8 mm

Circuit only: `spec.py` (parts, pins, nets, checks) and `module-footprint.json`. Not laid out, nothing built or measured.

## Blocks

```
harness VBUS -> BQ25185 <-> cell (Renata ICP621333PA-01), NTC on TS
                  | VSYS 3.0-4.6 V
                  +-> IDC777-1 VBAT        +-> TPS7A0233 -> 3V3 (ATtiny, Hall, LINK, module I/O)
                  +-> TPA2012D2            +-> SY6280AAC -> VCAM -> harness
module HP1/HP2 -> 560R + 4.7nF -> 6.8nF -> TPA2012D2 -> ferrite + 1nF -> left pads, right via harness
ATtiny1626 <-> module (UART, SYS_CTRL, RST#, PIO_32), charger STAT, buttons, Hall, LED, LINK
```

## Chosen values

| What | Calculation and source |
| --- | --- |
| Charge voltage, input limit | ILIM/VSET 18 k = 4.20 V and 500 mA (BQ25185 table 6-1) |
| Charge current | 300 / 2.49 k = 120 mA = 0.5 C, the cell's normal charge current. Stops at 10 % (12 mA). CE# to ground |
| System voltage | 4.5 V +-2 % on USB (at most 4.59 V, module limit 4.6 V), cell voltage otherwise |
| Charge temperature | TS bias 38 uA; hot at 0.115 V = 3.03 k, cold at 1.0075 V = 26.5 k. 5 k B3950 bead + 820R gives 45 C (about +-3 C) and -8 C. The cell allows 0 to 45 C, so **-8 to 0 C is not blocked**. No 10 k B3435 value gives both limits: without extra parts it allows 0 to 60 C |
| VCAM limit | 6800 / 8.2 k = 0.83 A typical, about 0.62 to 1.04 A (+-25 %, the sheet's spread at 6.8 k). Passes the 0.6 A of the harness. Soft start is only the switch's 120 us turn-on; inrush is bounded by the limit. Output discharges when off, no back-feed |
| Dividers | VBUS 100 k/100 k: 2.5 V. Cell 1 M/1 M + 100 nF: 2.1 V, 2 uA |
| Regulator | Dropout at 200 mA is 0.36 V at most; the load here is some tens of mA, so 3V3 holds 3.3 V with the cell at 3.5 V (ADC needs 3.0 V or more) |
| Gain | G1 G0 = 00: 6 dB, input 28.1 k. With 560R: 1.96. Module full scale 1 Vrms (its data sheet) gives 1.96 Vrms, **0.48 W into 8 ohm**; speaker rated 1 W |
| High-pass | 1 / (2 pi x 28.7 k x 6.8 nF) = 820 Hz, first order. At the speaker's 420 Hz resonance about -7 dB (0.1 W at full scale). The maker's life test used 850 Hz second order, so also cap the module's VOLUME_CONTROL until listened to. 10 nF gives 560 Hz if too thin |
| Low-pass | 560R each side + 4.7 nF across: 30 kHz, as the module sheet asks before an external amplifier |
| Ferrites | MPZ1608S221A + 1 nF on each speaker wire (TPA2012D2 figure 36) |
| Status light | (3.3 - about 2.1) / 1 k = 1.2 mA |
| Pull-ups | LINK 10 k to 3V3. Buttons and STAT1/2 use the controller's internal pull-ups |

## Start-up states (controller blank or in reset)

- PB0, PB1: 100 k to ground; camera supply and amplifier off.
- PB4: 100 k to ground. This does **not** keep the module off: its data sheet says it starts when VBAT is applied. The controller therefore greets it after every restart and sends `POWER OFF`.
- PB5 (RST#): no external pull, only 1 k in series; nothing holds reset. The pull-up voltage inside the module is not documented, hence the resistor. Firmware: drive low or leave as input, never high.
- PB2: 1 k in series, about 3 mA at worst into an unpowered input. The module's I/O supply is the always-on 3V3, but the module itself can be off. It also lets a serial adapter on TP MOD_RX override the controller.
- PIO_3: 1 k to ground, so it cannot factory reset. PIO_32 (play) is pulled up while the module boots: ignore it until configured. Never wire it to the amplifier.

## Standby current (cell only)

| Part | uA |
| --- | --- |
| BQ25185 battery only | 4 (5 max) |
| Cell divider | 2.1 |
| TPA2012D2 shutdown | 1.5 |
| DRV5032FA | 1.3 (typ at 1.8 V) |
| ATtiny1626 power-down | about 1 (not looked up) |
| SY6280 off, TPS7A02 | 0.1 (1 max) |
| **Sum without module** | **about 10** |

Module: below 1 mA connectable (about 9 days on 230 mAh); its current after `POWER OFF` is not given. Measure it.

## Area and placement

Head side: about 263 mm2 of parts (rough courtyards, pads not counted) against 374 - 36 (antenna keep-out) = 339 mm2 usable: **78 %**. That is very full; if it will not route, use 0201 passives or lengthen the board. The module takes 262 mm2 of the outer side.

- Module: flush with the front end and the lower edge, antenna forward, pins 1-21 down. From outside, the footprint's x and y match the arm (no mirroring). Keep 8 x 4.44 mm free of copper and parts on all layers.
- About 2 mm stays free above the module. The buttons' two 0.9 mm boss holes must fall there; check in layout, or use a switch without bosses.
- Wire and test pads: outer side, the 3.8 mm behind the module and the strip above it. This is the one departure from "everything else on the head side".

## Module footprint

Page 4: pads 1-21 from x = 5.1 mm (from the antenna end) at 0.8 pitch; 35-60 back from 1.1 mm before the far end; 22-34 centred, 0.8 mm from each side to the pad edge. Page 5: land 1.0 x 0.6, 0.4 mm outside the body. The chain closes on the 22.2 and 11.8 mm outline, and the pad spacing measured in the page 8 picture agrees.

## First power-up

1. Before the module: apply 5 V (limit 100 mA) without cell. Check VSYS 4.5 V, 3V3, VCAM 0 V, amplifier off.
2. Program the ATtiny over UPDI. Toggle CAM_EN with a load; check VCAM and the limit.
3. Check the bead reads 5 k, then connect the cell (check polarity); check 120 mA and that STAT changes. Warm and cool the bead.
4. Solder the module. Check current, then on TP MOD_TX/RX (9600 8N1): `SET GPIO_CONFIG=OFF OFF 00`, `SET DEEP_SLEEP=ON ON`, a volume limit, `WRITE`, `RESET`.
5. With dummy 8 ohm loads, play a full-scale 1 kHz tone: expect about 2 Vrms. If more, raise R16-R19. Then speakers.
6. Measure standby current in each module state.

## Open

- Harness enters from the hinge at the **front**, where the antenna is. The connector must sit behind the keep-out and the strip must avoid the antenna; range is at risk. Decision: the strip passes on the side of the board away from the antenna's 8 x 4.44 mm corner, and the range gets measured.
- J1 is bottom-contact: check the strip's contact face and pin order against the right board. Height 2 mm.
- ATTINY1626-MUR is not in EasyEDA's library (draw VQFN-20 3 x 3; pin numbers from the data sheet only). C5227674 had 8 in stock.
- Above about 54 C the NTC network looks like a held button to the charger (TS below 90 mV); after 10 s, unplugging USB would then disconnect the cell until USB returns.
- The switch limit is far above the cell's 240 mA continuous, 480 mA short rating; only the pack's own protection and short clips cover that.
- Not checked: module SYS_CTRL input threshold, module full-scale level (measure), DRV5032 magnet and position, NTC part's own tolerance, ESD on harness lines (none fitted), button actuator height in the 8 mm arm.
