# Camera board review

Second look at the first version by another agent, 23 December 2026, against data sheets. Fixed since: the USB_SENSE divider (doubt 3) is now 200k/300k. PWDN low (doubt 5) agrees with the kit's driver. The transistor that darkens the light while the camera is off was added after this review.

## Certain errors
None found in what was checked (limits below).

## Doubts (none proven to be a fault)
1. EA3036C order (EN nets): data sheet p5 gives only EN low 0.4 V, high 1.4 V. At VCAM 3.4 V, 1.8 V may start anywhere in 1.3-5.3 ms (100k/100n), 3.3 V in 2.5-10.6 ms (200k/100n), so the README order is typical, not guaranteed. Same as Luckfox Mini; no RV1103 sequence table found (data sheet V1.5, text search). Keep; check on a scope.
2. C139378 footprint (both 1.8 V LDOs): in EasyEDA's library the bounding box of pad 1 (OUT) reaches inside the rotated centre pad (GND). The pads are polygons and may be chamfered; vertices not checked. Run DRC and look before ordering.
3. USB_SENSE (pin 53): with USB in and board off (normal charging) about 40 uA flows into the unpowered 3.3 V pin, above VDDO+0.3 (data sheet p22). Likely harmless; 200k/300k would halve it.
4. MICBIAS minimum (0.8 x 1.8 = 1.44 V) is below the microphone's 1.5 V (ZTS6216 p3). The README's VREFx0_975 setting is needed.
5. PWDN: the driver toggles a pwdn GPIO, but CAM_PWDN is only strapped. Low assumed right; test on the module.

## Checked and right
- RV1103: all 88 pins and pad against pins.csv; supplies, decoupling, ZQ 240R, REXT 6.04k, 1R+100n on 17/88, crystal nets, recovery, flash, SD, UART, CSI polarity, audio pins. Intended differences from pins.csv: 15 = VCAM sense, 42 open, 53 = USB sense, 56/57 = LINK (not Bluetooth). From Mini: SoC mics used, codec has own LDO, pin 3 is camera enable.
- EA3036C: pinout, VIN range, dividers (3.25/0.88/1.80 V, Vref 0.6), L, C, EN parts match Mini.
- Camera connector: all 24 contacts match the 2053-50-V1 drawing (orientation on the real flex still open).
- microSD: contacts, card switch = pads 11/12, closes with card, shields 9/10/13/14 (Molex drawing).
- Flash pins incl. WP#/HOLD# pull-ups (Mini).
- MOSFET G/S/D, diode and LED polarity, TPS3700, LDO, crystal pin numbers (library symbols). Window 1.82/3.18 V nominal.
- LINK: both directions work, nothing leaks unpowered (body diode blocks); low about 0.3 V.
- Microphone circuit matches its p1 figure.
- USB-C CC 5.1k, D+/D- joined.

## Not checked against a data sheet
TPS3700 (thresholds and logic from knowledge only, incl. start-up), LP5907, TLV75512, USBLC6, LSM6DS3, W25N, crystal load, inductor rating. Record switch and FFC connector orientation.
