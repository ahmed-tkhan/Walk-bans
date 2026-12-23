# Review of D2 music board

Second look at the first version by another agent, 23 December 2026, against data sheets. Fixed since: the controller disables the PLAYING input while the module is off. Accepted: charging below 0 °C is not blocked, so do not charge the glasses straight from the frost.

No wiring, pin-number or footprint error found in what was checked.

## Certain errors
1. **TH1, R3, net TS: charges below 0 C.** Cell allows 0 to 45 C (Renata ICP621333PA sheet). TS bias 38 uA, cold trip 1.0075 V = 26.5 k (BQ25185 electrical table). 26.5 k - 820 = 25.7 k NTC = about -8 C. The hot side is right (about 45 C; 48 to 41 C over threshold spread). The README already says so; it is still outside the cell rating. No fixed resistor fixes it with B3950 (series or parallel only narrows the span). Fix: an NTC with B of about 4200 or more (about 6.8 k, series about 270 ohm; my estimate, no part checked), or accept and keep the glasses from charging in frost.

## Doubts
- **U1 pin 30/31, VSYS:** 4.5 V +2 % = 4.59 V against a 4.6 V limit (module sheet p10-11; p3 says 4.7 V). 10 mV margin, plug-in overshoot not covered. Scope VSYS at first power-up.
- **PLAYING (PC3, U1 pin 4):** when the module is off, nothing documents this pin's level, and hw/main.c leaves PC3 as a floating input with its buffer on (module_port() handles only PB2/PB3). Possible sleep current. Fix in firmware: disable PC3 input while the module is off.
- **HP1/HP2 outputs:** module sheet p20 asks for Class-AB output when driving an external amplifier. I found no command in the manual that selects it and no statement of the default. The RC filter (30 kHz) matches. Ask the maker or check on a scope.
- **SW1-SW3:** symbol pins are only numbered 1-5; I did not check against the Alps drawing that pins 1 and 2 are the two contacts and that 3-5 may be grounded. Check before layout.

## Checked and right
- module-footprint.json: all 60 pads against data sheet p4, p5, p8 (order, positions, 0.8 pitch, 0.6 x 1.0 land, 0.4 outward, top view, antenna at -x, 8 x 4.44 keep-out on the pad-1 side). Pin names against p6-7.
- U1: grounds, VBAT/VBAT_SENSE to VSYS, VDD_PADS to 3V3, VCHG pins open (p10-12), UART directions, CTS/RTS open, SYS_CTRL pull-down (no internal pull), RST# internal pull-up and open-drain firmware, audio output pin numbers.
- BQ25185: pins 1-10 and pad; 18 k = 4.2 V/500 mA; 2.49 k = 120 mA; CE low; minimum capacitors; STAT table matches core/app.c; button-threshold note (about 54 C).
- ATtiny1626 VQFN-20: all 20 pins (DS40002234A p15), matching the architecture page and hw/main.c.
- U7, U4, U3, U6 pin numbers (library symbols; U7 also G1/G0 = 00: 6 dB, 28.1 k); SDL level; high-pass 816 Hz; gain 1.96; 0.48 W; LED polarity.
- J1 contacts 1-10 against the harness table; cell pads polarity by name.

## Not done
SY6280 limit formula, enable level and ratings; TPS7A02 capacitors and dropout; TPA2012D2 ferrite filter and absolute maximum; DRV5032 behaviour; passive LCSC numbers and voltage ratings; speaker rating; module baud rate default, PIO_3 function, HP1 = left; firmware SYS_CTRL timing; J1 contact face.
