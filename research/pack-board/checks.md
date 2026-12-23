# Design checks: pack-board, revision A

The board against 221 checks from a private rule list. The IDs are from that list, the topics are reworded. All figures are from the design as exported on 23 December 2026. No board has been built.

| Result | Rows |
| --- | --- |
| pass | 134 |
| waived, with the reason | 21 |
| n/a, with the reason | 10 |
| open | 56 |

**Nothing goes to JLCPCB while a `must` row is open.** 18 of the open rows are `must`: PWR-13, PWR-14, PWR-15, PWR-17, PRO-11, GND-04, HS-02, ANA-04, ANA-09, ANA-12, MEC-07, MEC-10, SLK-05, SLK-06, FAB-03, FAB-04, FAB-09, FAB-12.

The open rows need a person's eyes or JLCPCB's own report. [The picture guide](../../designs/pack-board/eye-check.md) goes through them all. Then write `pass`, `waived: reason` or `fail` in the Result column here.

How each row is checked: `api` by reading the design with a program, `drc` by EasyEDA's rule check, `review` by reading datasheets and calculations, `eye` by a person, `fab` by JLCPCB. Rows with `eye` and something else were settled on the measurements quoted.

## Schematic

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| SCH-01 | Direction of signal flow | should | eye, review | waived: page 4 runs the other way | The microphone filters go from the connector on the right to the codec labels on the left. The other six pages run left to right. |
| SCH-02 | Which way supply symbols point | should | api, eye | waived: 8 of 74 ground symbols lie sideways | All 25 supply symbols point up. 66 grounds point down, 8 lie sideways at the end of flat pull-down resistors, none point up. |
| SCH-03 | Parts drawn the same way round | should | api, eye | waived: four strap resistors differ | Capacitors to ground stand upright and series resistors lie flat. R43 to R46 are pull-ups drawn flat, in a row beside U9. |
| SCH-04 | Polarity on the page | should | api, eye | pass | The plus end is at the top or on the left for all seven LEDs, D2 and C3. The clamps D1, D3 and D4 stand cathode up. |
| SCH-05 | Four wires at one point | should | api | pass | None. All 102 junctions are T-shaped. [Schematic checks][sch] |
| SCH-06 | Crossings and dots | must | api | pass | No wires cross on any page. The netlist that EasyEDA exports equals [spec.py][spec] pin for pin, so no wire ends on the wrong pin. |
| SCH-07 | Readable text | should | eye |  | EasyEDA's overlap check finds nothing on any page, and nothing runs past the border. Look at the [page images][pages]. Guide: [13](../../designs/pack-board/eye-check.md#13-schematic) |
| SCH-08 | One block per page | should | review | pass | Seven pages, one block each, as planned in the [topology]. Each title block has the name, revision, date and page number. |
| SCH-09 | How the supply capacitors are drawn | should | eye |  | They are drawn as one row per supply instead. The [parts list][parts] names the pin each one serves. Guide: [13](../../designs/pack-board/eye-check.md#13-schematic) |
| SCH-10 | Chips split into several symbols | must | review | n/a: none on this board |  |
| SCH-11 | Net names | should | api | pass | All 113 nets have a name that says what they carry. Supplies carry their voltage. EasyEDA made up none of them. |
| SCH-12 | Nets with a single pin | must | api | pass | 0 of 113. |
| SCH-13 | Clashing or look-alike names | must | api | pass | One name per net. No two differ only by case, a space, a dash, or O against 0. |
| SCH-14 | Hidden connections | should | review | pass | Every pin is visible: 518 are wired or labelled and 35 are marked as not connected. |
| SCH-15 | What feeds each supply | should | api | pass | One source each: J1 for +5V, the Pi for +3V3, U2 for CAM_5V, U3 for +12V, R11 or R12 for CAM_V, U4 for +3V3A, U5 for +1V8, FB10 for ETH_5V, U9 for ETH_3V3 and ETH_1V0, FB1 for OSC_3V3. |
| SCH-16 | Unused pins | must | review | pass | 35, all marked, with the reason for each in [Pins left open](#pins-left-open). |
| SCH-17 | Electrical rule check | must | api | pass | No errors and no warnings. [Schematic checks][sch] |
| SCH-18 | Chips against their datasheets | must | review | pass | Every pin of U1 to U9 and of the diodes, transistor, crystal, oscillator and transformer. Revisions are in [Datasheets used](#datasheets-used). |
| SCH-20 | Resets and enables | must | review | pass | Camera, amplifiers and beacon: 100 kΩ to ground. Codec reset: 10 kΩ to ground with 1 nF. U3, U4 and U5 follow the supply before them. U9 has no reset pin, and R45 holds its enable high. |
| SCH-21 | Pull-ups on open-drain lines | must | api, review | pass | I2C is the only such bus. Its 1.8 kΩ pull-ups are on the Pi, and this board adds none. |
| SCH-22 | I2C addresses | must | review | pass | 0x40 for the current monitor, 0x18 for the codec. |
| SCH-23 | Logic levels | must | review | pass | All logic is 3.3 V. The highest threshold is 2.0 V, at the enables of U2, U7 and U8. [Calculations][calc], section 10 |
| SCH-24 | Current into a chip that is off | should | review | pass | The codec's logic runs from the Pi's own 3.3 V, so both switch together. The console lines have 1 kΩ each, which keeps them under 3 mA. |
| SCH-26 | Values and part numbers | must | api | pass | All 171 parts have a value, a package and an LCSC number, in the project and in the [parts list][parts]. The maker's part number fixes the rating. |
| SCH-27 | Parts left off | must | api | pass | R11, R12 and R47 are marked as not fitted and are in neither assembly file. |

## Parts

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| PRT-01 | Chip pins against footprints | must | review | pass | Datasheet, symbol and footprint were compared for every chip, transistor and connector. |
| PRT-02 | Transistor pin order | must | review | pass | Q1, an AO3400A: gate 1, source 2, drain 3 in all three. |
| PRT-03 | Diode and LED polarity | must | review, eye | pass | Cathode pads agree with the makers' drawings for D1 to D4 and both LED types. For the printed marks, see SLK-05. |
| PRT-04 | Pin 1 of each chip | must | review, eye | pass | Footprint and datasheet agree. For the printed marks see SLK-05, for the placed parts FAB-12. |
| PRT-05 | Pads under the chips | must | api, review | pass | U6, U7, U8 and U9: all to ground, as their datasheets ask. |
| PRT-06 | Connector pinouts | must | review | pass | J2 was checked against the Pi seen from above: pins 1, 2, 39, 40 and every signal. J4 and J5 are listed on schematic pages 4 and 7. The far ends of those cables do not exist yet. |
| PRT-07 | Voltage margin | should | review | waived: six chips run closer to their limit than 80 % | U9 95 % of 5.5 V, U2, U7 and U8 88 % of 6 V, U6 86 % of 3.9 V, U4 81 % of 6.5 V. All are inside their recommended range. Ceramic capacitors reach 52 % at most. |
| PRT-08 | Ceramics under voltage | should | review | pass | Read from the makers' curves. The 12 V output keeps 11.1 of 44 µF, twice what the datasheet's own circuit keeps. [Calculations][calc], section 4 |
| PRT-09 | Capacitor types | should | review | pass | C0G for the crystal and the microphone filters. X7R or X5R everywhere else. |
| PRT-10 | Resistor power | should | review | waived: R18 and R19 reach 51 % of their rating | Only while the beacon is lit. The next one, R13, is at 42 %. |
| PRT-11 | Coil current | must | review | pass | The peak is 1.46 A at the design limit and 2.33 A if U2 lets its most through. L1 is shielded and saturates at 3.5 A. |
| PRT-12 | Stock and alternates | should | review | pass | All 59 part numbers were in stock on 22 December 2026. The scarcest was TPA6203A1DGNR with 2,380. [Alternates](#alternates) |
| PRT-13 | Moisture and hand work | consider | review | pass | T1 takes 245 °C at most. J2 and J3 are soldered by hand. The moisture level of the other chips was not looked up. |
| PRT-14 | 3D models | consider | eye |  | Every part has a 3D body except J4, which EasyEDA's library lacks. J2's body stands on the top there, but belongs underneath. Guide: [14](../../designs/pack-board/eye-check.md#14-in-easyedas-3d-view) |
| PRT-15 | Land patterns | should | review | waived: a few library footprints differ from the maker's drawing | U4: pads 1.0 × 0.6 mm at ±1.1 mm, TI draws 1.1 × 0.6 at ±1.3. D5 to D11: 0.53 × 1.07 mm, ST draws 0.60 × 1.20. D1 and D2: 2.0 mm long with a 2.4 mm gap, the maker asks for 2.1 and 2.3. D3: a 1.9 mm gap, the maker draws 2.0. All cover the leads. |

## Supplies

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| PWR-01 | Current budget | must | review | pass | Typical and peak for every load: [topology] and [calculations][calc], section 1. U3, U4 and U5 can each give more than twice what is asked. |
| PWR-02 | Heat in the linear regulators | must | review | pass | U4 39 mW, +7 °C. U5 9 mW, +2 °C. |
| PWR-03 | Input range and dropout | must | review | pass | U4 has 1.28 V where it needs 0.15 V. U5 has 1.39 V where it needs 0.25 V. The highest input at plug-in is 5.4 V, against 6.5 V. |
| PWR-04 | Regulator output capacitors | must | review | pass | U4 sees 5.2 to 8.8 µF and accepts 0.47 to 200. U5 sees 1.7 to 2.3 µF and accepts 0.7 to 10. |
| PWR-05 | Enable pins | should | review | pass | Each one is driven or tied on purpose, see SCH-20. U4 waits for the Pi's 3.3 V, and U5 waits for U4. |
| PWR-06 | Order of start-up | must | review | pass | 5 V, the Pi's 3.3 V, the codec's 3.3 V, the codec's 1.8 V. That is the order the codec asks for. |
| PWR-07 | Current at plug-in | should | review | waived: 273 µF against the 10 µF USB allows | C3 is what keeps the rail from ringing. A cautious power bank may refuse to start, so test the real one: [bring-up], step 5. |
| PWR-08 | Ferrite beads | should | review | pass | Rated 2 A. FB10 carries 85 mA and the speaker beads up to 0.5 A. FB10 with its capacitors resonates near 70 to 100 kHz, where nothing on the board drives it. [Calculations][calc], section 7 |
| PWR-09 | A capacitor at every supply pin | must | api, review | pass | 25 supply pins, each with its own. [Layout review][review], Decoupling |
| PWR-10 | Their distance and loop | must | api, eye | pass | 2.03 mm at most, on the same side. Capacitor ground pad to a ground hole: 0.45 mm in the middle case, 2.3 mm at most, at C42. C42 and C47 sit right across the amplifiers' supply and ground pins. |
| PWR-11 | Smallest capacitor closest | should | eye |  | Measured: the part closest to each supply pin of U9 and U6 is a 100 nF one. Guide: [6](../../designs/pack-board/eye-check.md#6-codec) |
| PWR-12 | Large capacitors at the inputs | should | review | pass | 220 µF at J1, 10 µF and 100 nF at the Pi's 5 V pins, 10 µF at U2, 22 µF at U3. |
| PWR-13 | Boost converter's fast loop | must | eye |  | U3, D2, C9, C8 and C7 on layer 1, solid ground 0.1 mm below. Pad to pad: D2 to C9 4.2 mm, C9 to U3's ground 3.2 mm, D2 to C8 6.9 mm, C8 to U3's ground 4.1 mm. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| PWR-14 | Switching node | must | eye |  | 19 mm² of copper between L1, D2 and U3. Below it, layer 2 is unbroken ground. No other net's track runs under it on any layer. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| PWR-15 | Feedback of the boost | must | eye |  | R10 is 1.4 mm and R9 2.7 mm from U3's feedback pin. R9 takes its voltage at C8, 5.1 mm away, on the far side from the coil. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| PWR-16 | Helper parts of the converters | should | eye |  | R8 is 1.6 mm from U2's limit pin. U3 needs none. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| PWR-17 | Shunt sensing | must | eye |  | R4 and R5 tap the inner edges of R3's pads, 2.1 mm away. From there two tracks of 3.7 and 3.8 mm go to U1. Guide: [2](../../designs/pack-board/eye-check.md#2-current-shunt) |
| PWR-18 | Power and signal ground | should | eye |  | One solid plane. The converter is at the front left, the codec at the back right, 40 mm apart. Guide: [5](../../designs/pack-board/eye-check.md#5-ground-and-5-v-planes) |
| PWR-19 | The coil's surroundings | should | eye |  | 41 mm to the codec and 35 mm to the nearest amplifier. Below L1, layer 2 is unbroken ground, and no other net's track runs under it on any layer. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| PWR-20 | Converter frequency | consider | review | pass | 1.0 to 1.2 MHz: above the audio band and far below the Pi's radio. With no load it skips pulses and may whine. [Bring-up], step 4, listens for that. |

## Protection

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| PRO-01 | Overcurrent protection at the input | must | review | pass | F1, 4 A hold, right behind J1. |
| PRO-02 | Fuse size | must | review | pass | Peak 2.45 A against 2.85 A hold at 60 °C. With every load at its own maximum, 3.30 A, it still holds up to 40 °C. Rated 12 V. |
| PRO-03 | Fuse ahead of the clamp | should | review | pass | F1 comes before D1. The camera's clamp D3 sits behind U2, which limits at 1.3 to 2.2 A. |
| PRO-05 | Current limits on outputs | should | review | pass | Camera: U2 limits it on both links, 12 V and 5 V. Speakers: the amplifiers switch off when they overheat, but their datasheet promises nothing for a shorted line. |
| PRO-06 | Plugging in the wrong way round | must | review | pass | J1 is USB-C. J4 and J5 are keyed and have different pin counts. J2 has no key, but turned round, two of the Pi's screw holes no longer line up, by 3.5 mm. Pin 1 is printed on both sides. |
| PRO-07 | Gate protection of a reverse-polarity MOSFET | must | review | n/a: there is none |  |
| PRO-09 | Ringing at plug-in | should | review | pass | C3's own resistance damps it. In simulation +5V peaks at 5.4 V on real USB ports and 6.1 V on a perfect source. [Calculations][calc], section 7 |
| PRO-10 | Clamp voltages | must | review | waived: D1 clamps at 9.2 V, above the 6 V limit of U2, U7 and U8 | D1 is only there for gross faults. Real ports stay at 5.4 V or less in simulation, and a static discharge lifts the rail by 5 mV. What is left is a faulty source above 6 V. D3 stands off 13 V against 12.85 V at most. |
| PRO-11 | Clamps next to their connector | must | eye |  | Middle to middle: D5 to J6 2.4 mm, D3 to J4 4.8 mm, D8 to D11 to their J5 pins 4.7 to 5.2 mm. D1 is 11.8 mm from J1, because the fuse sits between them. Guide: [3](../../designs/pack-board/eye-check.md#3-power-input-and-usb), [4](../../designs/pack-board/eye-check.md#4-cables-to-the-head) |
| PRO-12 | Static protection on every outside signal | must | review | waived: four places have no clamp of their own | J3 is an inside header with 1 kΩ in each line. The CC pins of J1 only meet resistors. The button has 1 kΩ and 100 nF. The camera's pairs are clamped on the chip side of T1. The USB clamp adds 3.5 pF, and ST specifies it for USB 2.0. |
| PRO-13 | Series resistors on outside signals | should | review | pass | 1 kΩ in the microphone, console and button lines, ferrite beads in the speaker lines. The USB and Ethernet pairs have none, on purpose. |
| PRO-14 | Outside signals while the board is off | should | review | pass | Only the console can be driven then: under 3 mA through 1 kΩ. T1 isolates the camera. |
| PRO-16 | Diode ratings | should | review | pass | D2: 40 V and 3 A against 13.4 V and 0.79 A. D4: 75 V against 5.2 V. |
| PRO-17 | Schottky leakage when hot | should | review | pass | D2 leaks 5 mA at most at 40 V and 125 °C. It only sees voltage while the camera supply is on. |
| PRO-18 | MOSFET off state | must | review | pass | Q1: 100 kΩ from its drive line to ground, 100 Ω in series with the gate. |
| PRO-20 | Fault outputs | should | review | n/a: no part on the board has one |  |

## Stored energy

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| HV-14 | Energy in the power bank | should | review | pass | The cells stay inside a finished USB power bank with its own protection. F1 is the first part after the connector. |

## Placement

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| PLC-01 | Parts grouped by block | should | api, eye | pass | Supply on the left, magnetics and Ethernet in the middle, codec and amplifiers on the right. [Board picture][top] |
| PLC-02 | Connectors on the edges | must | api, eye | pass | J1, J4 and J5 on the back edge, J6 on the front edge by the Pi's USB port. J1 sticks out 0.5 mm and J6 1.2 mm. J4 and J5 end 0.75 mm inside. |
| PLC-03 | Distances asked for in the topology | must | api | pass | Crystal pads 5.0 and 3.4 mm from U9. Oscillator 1.8 mm from R23, codec resistors 1.7 mm from the codec. The rest is under PWR-10, PRO-11 and HS-10. |
| PLC-04 | Noisy and quiet areas apart | should | eye |  | The boost converter is 40 mm from the codec. From left to right: supply, Ethernet, audio. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| PLC-05 | T1, D5 and U9 beside their connectors | should | eye |  | T1 is 2.4 mm from J4. D5 is 0.9 mm from J6, and U9 is 7.3 mm from it. Guide: [3](../../designs/pack-board/eye-check.md#3-power-input-and-usb), [8](../../designs/pack-board/eye-check.md#8-ethernet-pairs) |
| PLC-06 | Part angles | should | api | pass | 0°: 60 parts, 90°: 20, 180°: 58, 270°: 33. No other angle. |
| PLC-07 | Polarised parts facing the same way | should | api, eye | pass | LED1, LED2 and LED5 match. So do LED3 and LED4, LED6 and LED7, and all seven clamp arrays. |
| PLC-08 | Chips facing the same way | consider | api | pass | U4 matches U5, and U7 matches U8. The others follow their block. |
| PLC-09 | Even copper on small parts | should | eye |  | Pads inside a pour join it by 0.25 mm spokes, so neither end soaks up all the heat. Guide: [9](../../designs/pack-board/eye-check.md#9-amplifiers) |
| PLC-10 | Parts overlapping | must | drc | pass | No outlines overlap. Pads of different parts are 0.30 mm apart or more. |
| PLC-11 | Parts near the board edge | must | drc | pass | Apart from connectors the nearest is C17, 0.67 mm. The board is cut out by router, with no V-groove. |
| PLC-12 | Room to rework | should | eye |  | Heights at most: T1 6.2 mm, C3 5.8 mm, BZ1 5.5 mm, L1 4.5 mm. The two QFN chips have only small parts round them. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| PLC-13 | Distance from warm parts | should | eye |  | C3 is 14 mm from U2 and U3. Y1 is 2.0 mm from U9, and X1 is 2.8 mm from U6. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| PLC-14 | Areas kept free | must | api | pass | 3 mm round each screw hole, and x 20 to 36 mm, y 0 to 8 mm over the Pi's antenna, on all four layers. [layout.py][layout] refuses parts there. |
| PLC-15 | Lights, button and headers within reach | should | eye |  | Button and status lights on the front edge, beacon lights beside the sounder, console header free on top. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| PLC-16 | One-sided assembly | consider | review | pass | Every machine-placed part is on top. J2's body goes below and is soldered by hand. |
| PLC-17 | Room for tracks | should | eye |  | Every net is routed, with 390 vias. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |

## Routing

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| RTE-01 | Track width for the current | must | review, api | pass | The warmest copper is 0.5 °C above the plane beside it, by a heat solve. By the IPC-2152 curve, for a long track with no plane near: 14 °C at 3.3 A, 12 °C at J1's contacts, 11 °C at U2, 7 °C or less elsewhere. |
| RTE-02 | Net classes | should | drc | pass | Four: power, supplies, 90 Ω pair, 100 Ω pairs. [Board checks][pcb] |
| RTE-03 | Narrow places in power paths | must | api, eye | pass | 0.61 mm at each contact of J1 for 1.65 A, 1.79 mm at R3 for 3.3 A, 0.43 mm at U2 for 1.31 A. At 3.3 A the copper costs 14 mV on the 5 V path and 4 mV on the ground path. |
| RTE-04 | Enough vias for the current | must | api | pass | The busiest carries 0.79 A. The limit set here is 1 A. |
| RTE-05 | Right-angle bends | should | api | pass | None. 236 bends are at 135° or wider, 7 are between 100 and 135°. |
| RTE-06 | Corners sharper than 90° | must | api, fab | pass | None where tracks, pads or vias meet. EasyEDA's poured copper keeps some corners of its own at pad reliefs, 64° at the sharpest. [Layout review][review], Corners |
| RTE-07 | How tracks leave pads | should | eye |  | [Picture of the copper][layers]. Guide: [9](../../designs/pack-board/eye-check.md#9-amplifiers) |
| RTE-08 | Tracks between a small part's two pads | should | eye |  | Measured: no other net's track runs there, under any two-pad part. Guide: [9](../../designs/pack-board/eye-check.md#9-amplifiers) |
| RTE-09 | Loose ends | must | api, drc | pass | 0 track ends and 0 vias that join nothing. |
| RTE-10 | Rings in signal nets | should | api | pass | 0. |
| RTE-11 | Via size | must | drc | pass | All 390 are 0.6 mm with a 0.3 mm hole. |
| RTE-12 | Vias in pads | must | api | pass | Only the 17 ground vias in the heat pads of U6 to U9. The nearest other via hole is 0.10 mm outside a mask opening. |
| RTE-13 | Vias covered with solder mask | should | drc | pass | All, apart from those in the heat pads. |
| RTE-14 | Teardrops | consider | api | waived: not added | EasyEDA's scripting has no call for them. Every via keeps a 0.15 mm ring. |
| RTE-16 | Noisy tracks beside quiet ones | should | eye |  | No quiet net comes within 0.3 mm of a busy one. The longest neighbour is MICBIAS beside SCL, 10.7 mm at 0.38 mm. [Layout review][review], Pairs. Guide: [9](../../designs/pack-board/eye-check.md#9-amplifiers) |
| RTE-17 | Copper close to the outline | should | drc | pass | 0.5 mm at least for any copper, 4.6 mm for clocks and data. |

## Ground

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| GND-01 | Signals over gaps in the ground | must | api, eye | pass | The pairs cross 0.18 mm at most, at a header pin's clearance. The audio clocks on layer 4 cross up to 2.2 mm of clearances in the 5 V plane next to them. |
| GND-02 | One ground plane | should | review, eye | pass | One piece, 82 % of the board, for every circuit. |
| GND-03 | Gaps made on purpose | must | review | pass | One, over the Pi's antenna. It is in the [topology]. |
| GND-04 | Planes cut into strips | must | eye |  | Measured on layers 2 and 3: copper runs between all 58 neighbouring pairs of header pins. Guide: [5](../../designs/pack-board/eye-check.md#5-ground-and-5-v-planes) |
| GND-05 | Ground via beside each signal via | should | api | waived: 10 of 17 are farther than 1 mm | Worst 2.4 mm, on I2C. These are I2C and 3 MHz audio signals, the audio ones with 33 Ω in series, and there is no room nearer the header. The USB, Ethernet and master clock tracks have no vias at all. |
| GND-07 | Ground copper tied together | should | api | pass | No ground copper on the outer layers is farther than 4.2 mm from a ground via. |
| GND-08 | Ground vias round the edge | consider | api | waived: up to 10 mm apart, not 5 | 57 vias. The widest gap is 17.2 mm at the antenna window and 10.2 mm elsewhere. |
| GND-09 | Fingers of ground copper | should | api, eye | pass | 46 pieces on the outer layers, each with at least one ground via. The 17 with only one are a pad and its own via. |
| GND-10 | Copper that joins nothing | must | api, drc | pass | 0 pieces. |
| GND-11 | Thin strips in pours | should | fab, api | pass | 0 narrower than 0.2 mm, on any layer. No pinholes. |
| GND-12 | Thermal relief | should | drc | pass | Four spokes, 0.254 mm wide, across a 0.254 mm gap. |
| GND-13 | Spokes left after pouring | must | api, fab | pass | No pad is cut off. 33 ground pads join on one side only, through a drawn track of 0.32 mm or more instead of spokes. |
| GND-14 | Solid joints for high current | must | drc | pass | Vias and heat pads join solid. Pads that carry amps have a wide drawn joint as well as spokes: R3 2.8 mm, L1 2.5 mm, F1 and U2 2.2 mm, D2 1.4 mm, J1 0.6 mm at each contact. J2 keeps its spokes, so that it can be soldered by hand. |
| GND-15 | Current through the spokes | must | review | pass | The Pi's two 5 V pins carry 0.6 A each through four spokes, 1.0 mm of copper in all. |

## Fast signals

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| HS-01 | Stackup | must | review | pass | JLC04161H-3313, in the [topology] and in the order settings. |
| HS-02 | Pair widths from the fab's calculator | must | review |  | Open. [impedance.py][impedance] computes 91 Ω and 98 Ω. Enter both pairs in JLCPCB's calculator: [production notes][production], step 4. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| HS-03 | Unbroken ground under the pairs | must | api, eye | pass | All five pairs stay on layer 1 over the ground on layer 2. The largest opening crossed is 0.18 mm. |
| HS-04 | Pairs declared in the editor | must | api | pass | All five: USB, two from U9 to T1, two from T1 to J4. |
| HS-05 | USB pair | must | api | pass | 8.9 and 8.9 mm, no vias, 91 Ω computed. |
| HS-06 | Pair spacing along the way | must | eye, api | pass | Same layer, one gap all the way. They spread only at the pads of D5, D6, D7 and T1. For the look of it, see the [copper picture][layers]. |
| HS-07 | Length differences evened out where they arise | should | eye |  | They are too small to need it: USB 0.0 mm, Ethernet 0.5 and 0.6 mm, camera side 1.1 and 0.5 mm. Guide: [8](../../designs/pack-board/eye-check.md#8-ethernet-pairs) |
| HS-08 | Distance from pairs to other tracks | should | drc | waived: a few short stretches are closer than three widths | ETH_5V 0.27 mm for 7.4 mm, ETH_3V3 0.33 mm for 1.5 mm, CAM_V 0.28 mm for 1.1 mm, ETH_1V0 0.22 mm for 1.1 mm: all steady supplies. SDA 0.39 mm for 1.4 mm. |
| HS-09 | Parts sitting on the pairs | should | eye |  | Each line runs straight through its two joined pins of D5, D6 or D7. Guide: [7](../../designs/pack-board/eye-check.md#7-ethernet-chip-and-crystal), [8](../../designs/pack-board/eye-check.md#8-ethernet-pairs) |
| HS-10 | Where the 33 Ω resistors sit | should | api | pass | R23 1.8 mm from the oscillator, R24 to R26 1.7 mm from the codec, R27 2.5 mm from the Pi's pin. |
| HS-11 | Clock tracks | should | eye |  | Master clock 2.0 mm before R23 and 2.5 mm after it. The I2S bit clock is 56 mm long at 3 MHz. All stay 4.6 mm or more from the edge. Guide: [6](../../designs/pack-board/eye-check.md#6-codec) |
| HS-12 | Matched buses | consider | api | n/a: no parallel bus on this board |  |
| HS-13 | Branches on fast nets | should | eye |  | Every clock and data net has one driver, one receiver and no branch. Guide: [6](../../designs/pack-board/eye-check.md#6-codec) |
| HS-14 | Via stubs | consider | review | n/a: the fastest nets have no vias |  |

## Audio and crystal

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| ANA-01 | Where large return currents flow | should | eye |  | 5 V enters at the back left. The codec is at the back right, past everything that draws power except the amplifiers. Guide: [5](../../designs/pack-board/eye-check.md#5-ground-and-5-v-planes) |
| ANA-02 | Codec supply | should | review | pass | Its own low-noise regulators, U4 and U5, with capacitors at each pin. |
| ANA-03 | Voltage references | must | review | n/a: the codec's reference is inside and has no pin |  |
| ANA-04 | Converter grounds | must | eye |  | U6's analog and digital ground pins all join the pad under the chip, and that joins the one plane through 5 vias. Guide: [6](../../designs/pack-board/eye-check.md#6-codec) |
| ANA-05 | Converter input filters | should | review | pass | 1 kΩ and 100 pF C0G in each microphone line: 1.6 MHz, against radio noise. The converter is an oversampling type with its own filter. |
| ANA-06 | Amplifiers driving capacitance | should | review | pass | The codec's outputs only drive the inputs of U7 and U8. Those are made for speaker lines, and a ferrite bead separates each from its 1 nF. |
| ANA-07 | Feedback parts by the input pin | should | eye |  | The resistors at each amplifier's inputs are 1.7 to 3.3 mm from the pins. Both sides are laid out alike. Guide: [9](../../designs/pack-board/eye-check.md#9-amplifiers) |
| ANA-08 | Guard rings | consider | eye | n/a: no input of 10 MΩ or more |  |
| ANA-09 | Precision sensing | must | eye |  | Same as PWR-17. Guide: [2](../../designs/pack-board/eye-check.md#2-current-shunt) |
| ANA-10 | Heat and microvolts | consider | review | pass | The finest reading is the current monitor's: 10 µV, or 1 mA, per step. |
| ANA-11 | Crystal beside its chip | must | api, eye | pass | Pads 5.0 and 3.4 mm from U9's pins, load capacitors 2.2 and 2.0 mm from the crystal. Tracks 8.2 and 5.7 mm with the branch to each capacitor. |
| ANA-12 | Nothing under the crystal | must | eye |  | Measured: ground covers 99.7 % of layer 2 under Y1, and no other net's track crosses it on any layer. Guide: [7](../../designs/pack-board/eye-check.md#7-ethernet-chip-and-crystal) |
| ANA-13 | Crystal capacitors | must | review | pass | 33 pF each side gives 18.8 pF with 4.5 pF of stray, assumed. U9 wants 16 to 20 pF. |
| ANA-14 | Crystal drive | should | review | waived: only a real board can show it | Estimated 82 µW at a 1.0 V swing and 264 µW at 1.8 V, against 200 µW allowed. [Bring-up], step 10, measures it and says what to change. |
| ANA-15 | Bus lines near the microphone side | should | eye |  | Only the codec's own bus lines go there. They pass between the header and the codec. Guide: [6](../../designs/pack-board/eye-check.md#6-codec) |
| ANA-16 | Clean audio clock | should | review | pass | A 12.288 MHz oscillator 2 mm from the codec, with its own bead and capacitors. The codec makes the I2S clocks from it. |
| ANA-17 | Microphone inputs left open | should | review | pass | U6 pins 14 and 16 stay open. The datasheet makes unselected inputs high-impedance. |

## Radio

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| RF-10 | Noisy circuits and the Pi's antenna | should | eye |  | To the antenna window: D2 3.1 mm, L1 7.4 mm, U3 10.1 mm, Y1 11.5 mm. The boost runs at 1.2 MHz, some 2,000 times below the radio. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| RF-15 | Long tracks acting as antennas | should | eye |  | The longest fast one is the I2S bit clock, 3 MHz: 56 mm, of which 51 mm run on layer 4 beside the 5 V plane. 33 Ω at its source. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |

## Emissions

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| EMC-01 | Loops with fast current | must | review, eye | pass | Two: the boost's output loop, see PWR-13, and the amplifiers' supply pins, see PWR-10. Both lie over solid ground 0.1 mm below. |
| EMC-02 | Edge speed | should | review | pass | 33 Ω in every audio clock and data line, 100 Ω at Q1's gate. The amplifiers are class AB, so they have no switching edges. |
| EMC-03 | Filters where cables leave | should | review | pass | Microphones 1 kΩ and 100 pF, speakers a bead and 1 nF, camera supply 100 nF at J4, Ethernet through T1. |
| EMC-04 | Where the cables leave | consider | eye |  | J1, J4 and J5 share the back edge. J6, the short jumper to the Pi, is on the front edge. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| EMC-05 | Fast tracks near the edge | should | drc, eye | pass | 4.6 mm or more for every clock and data track. |
| EMC-06 | Frequencies on the board | consider | review | pass | 25 MHz, 12.288 MHz, 3.072 MHz, 48 kHz, 1.0 to 1.2 MHz. Harmonics of the 25 MHz fall in the Wi-Fi band, as with any Ethernet chip. The crystal is 11.5 mm from the antenna window. |
| EMC-07 | Ground on unused area | should | eye |  | Ground covers 52 % of layer 1 and 71 % of layer 4. No loose pieces. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| EMC-08 | Chassis ground | should | review | pass | No metal case. Connector shells join the one ground, and the screw holes are bare. |
| EMC-09 | Cable shields | should | review | waived: the cable is not chosen yet | If it has a shield, its drain wire goes to pin 5 or 10 of J5. |
| EMC-10 | Heat sinks | consider | review | n/a: none |  |

## Heat

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| THM-01 | Chip temperatures | must | review | pass | In 60 °C air: U7 and U8 104 °C at the worst sine level, U2 95 °C, both of 125 °C allowed. The thermal resistance of U3, D2 and U9 is assumed. [Calculations][calc], section 6 |
| THM-02 | Heat in the case | should | review | pass | 1.6 W here and 1.8 W in the Pi give about +22 °C in a closed 70 × 62 × 25 mm box. Long runs near peak, +58 °C, need vents. |
| THM-03 | Vias under the hot chips | must | api | pass | U6 has 5, U7, U8 and U9 have 4 each. 0.3 mm, joined solid, covered from below. |
| THM-04 | Paste on the large pads | should | review | waived: U7, U8 and U9 have full openings | The library footprints set this. The order remark in the [production notes][production] asks for about 65 %. U6 is at 66 %. |
| THM-05 | Hot parts apart | should | eye |  | C3 is 14 mm from U2 and U3. Y1 is 2.0 mm from U9, which warms by about 20 °C. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| THM-06 | Copper that spreads heat | consider | eye |  | The 5 V, 12 V and camera supplies have poured areas at U2, U3 and D2. The switching node is kept small. Guide: [1](../../designs/pack-board/eye-check.md#1-camera-supply) |
| THM-07 | Parts too hot to touch | consider | eye |  | By calculation U7 and U8 warm by 44 °C at the worst sine level and by a few degrees on speech. Guide: [10](../../designs/pack-board/eye-check.md#10-placement) |
| THM-08 | Temperature measurement | consider | review | pass | No battery cells on this board. U2, U3, U7 and U8 switch off by themselves when too hot, and the Pi reads its own temperature. |

## Mechanics

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| MEC-01 | Screw hole positions | must | review | pass | The front four follow Raspberry Pi's drawing: 58 × 23 mm apart, 2.7 mm for M2.5 screws. The back two stand clear of the Pi. |
| MEC-02 | Plated or bare holes | must | review | pass | All six are bare. They only hold the board. |
| MEC-03 | Free area round the screws | must | api, drc | pass | 3.0 mm radius on every layer, for heads up to 5 mm wide. |
| MEC-04 | Rings round the holes | should | eye |  | A 5 mm ring at all six holes, on both sides. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| MEC-05 | Fitting the board backwards | consider | review | pass | Turned round, two of the Pi's four screw holes no longer line up, by 3.5 mm. |
| MEC-06 | Board outline | must | api, fab | pass | One closed outline, 65 × 56.5 mm, with no cut-outs. |
| MEC-07 | Inside corners and slots | must | fab |  | Open until JLCPCB's report. There are no inside corners. The narrowest slots are the plated ones for J6's shell, 0.50 mm. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| MEC-08 | Copper to the outline | must | drc | pass | 0.5 mm on every layer. |
| MEC-09 | Moving parts | must | api | n/a: none |  |
| MEC-10 | Heights | must | eye |  | Above the board 6.2 mm at T1, or 9 mm with J3 fitted. Below it 11 mm down to the Pi. [Case page][case]. Guide: [14](../../designs/pack-board/eye-check.md#14-in-easyedas-3d-view) |
| MEC-11 | Openings in the case | must | review | n/a: there is no case yet | Connector middles, from the front left corner: J1 x 12.5, J4 x 28.0, J5 x 46.7 mm on the back edge, J6 x 41.4 mm on the front edge. [Case page][case] |
| MEC-12 | Fiducials | should | review | pass | Three, not symmetric: (18.4, 6.4), (8.0, 45.0) and (56.8, 48.0). |
| MEC-14 | Parts over the edge | should | fab |  | Open until JLCPCB's report. J1 sticks out 0.5 mm and J6 1.2 mm. No edge plating and no half holes. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |

## Print

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| SLK-01 | Which way part numbers read | should | api | pass | 58 from the bottom, 23 from the right, none upside down. |
| SLK-02 | Part numbers beside their part | should | eye |  | 81 of 171 fit on the board. The [parts picture][partspic] shows all of them. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| SLK-03 | Print on pads | must | drc, fab | waived: library outlines touch the mask openings in four places | 0.018 mm² in all, which JLCPCB clips. No text is closer than 0.10 mm. 367 of 799 printed shapes are closer than 0.15 mm, all of them part outlines. |
| SLK-04 | Print size | must | drc | waived: the outlines of U5 and J6 use 0.10 mm lines | 24 strokes from the library, none of them a polarity mark. Every text is 1.04 mm high or more, with 0.15 mm lines. |
| SLK-05 | Polarity marks visible after assembly | must | eye |  | Dots at the chips, a bar at D1 to D4, plus and minus at C3 and BZ1, a notched outline at the LEDs. Check that each one stays visible beside the fitted part. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| SLK-06 | Name, revision, date | must | eye |  | WALK-BANS, PACK BOARD REV A, 2026-12-22, on top. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| SLK-07 | Connector labels | should | eye |  | 5V IN, CAM, AUDIO, TO PI USB, UART with G TX RX, header pins 1, 2 and 39. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| SLK-08 | Labels on test pads, links and button | should | eye |  | Links: FIT R12 FOR 5V OR R11 FOR 12V. Button: BTN. Test pads: see TST-06. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| SLK-09 | Place for JLCPCB's order number | consider | review | pass | Marker on the underside. |
| SLK-11 | Print past the edge or on the screw area | should | drc | pass | Only the outlines of J1 and J6 pass the edge, because the connectors do. The rings round the screw holes lie on bare board. |
| SLK-12 | One export for every assembly file | must | review | pass | One export for all of them. [assembly.py][assembly] compares them with the design: 0 differences. |

## Test access

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| TST-01 | A test pad on every supply | must | api | waived: three small filtered supplies have none | ETH_1V0U can be probed at C64, OSC_3V3 at C28, MICBIAS at R29. The other 12 have a pad, with a ground pad within 10.0 mm. |
| TST-02 | Reaching the other signals | should | review | pass | The header's joints on top give I2C, console, I2S, enables and reset. The master clock is at R23. |
| TST-03 | Test pad size and spacing | should | drc, api | waived: laid out for hand probes, not a fixture | 1.0 mm wide, the closest two 1.5 mm apart, TP14 1.7 mm from the edge. |
| TST-04 | Test pads free of mask | must | drc | pass | All 17, with no paste on them. |
| TST-06 | Test pad labels | should | eye |  | 15 of 17. TP10 and TP16 had no room. Guide: [12](../../designs/pack-board/eye-check.md#12-print) |
| TST-08 | Splitting off a supply | consider | review | waived: only the camera's can be | By its links R11 and R12 and by U2's enable. The others are small enough to check together. |
| TST-09 | Power light | consider | review | pass | LED1, 1.4 mA from the 5 V rail. |
| TST-10 | Values that may change | consider | review | pass | C65, C66, R8 and R10 are ordinary 0402 parts that can be swapped. R47 is a spare place for U9's strap. |
| TST-11 | Bring-up order | should | review | pass | [Bring-up notes][bring-up] |

## Production

| ID | Topic | Severity | Checked by | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| FAB-01 | Rules set before routing | must | drc | pass | Copper 0.15 mm, to pours 0.2 mm, to the edge 0.5 mm, hole to copper 0.25 mm, hole to hole 0.5 mm, vias 0.6 with 0.3 mm. [Board checks][pcb] |
| FAB-02 | Design rule check | must | drc | pass | 0 errors, run after saving and reopening the board. Nothing was waived. |
| FAB-03 | The fab's own check | must | fab |  | Open. Upload the zip and read the report: [production notes][production], step 3. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| FAB-04 | Every layer in the fab's viewer | must | eye |  | Open. The [copper picture][layers] is drawn from the same files. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| FAB-05 | Thickness, copper, finish, colour | should | review | pass | 1.6 mm, 1 oz outside and 0.5 oz inside, ENIG, green. The reasons are in the [production notes][production]. |
| FAB-06 | Impedance control | must | review | pass | In the order settings, with the stackup's name. |
| FAB-07 | Via treatment | should | review | pass | Covered with solder mask. Nothing needs filling. |
| FAB-08 | Mask strips between J1's contacts | should | fab |  | Open until JLCPCB's report. 11 strips between J1's contacts are 0.098 mm, at the published limit of 0.10 mm for green. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| FAB-09 | Paste layer | must | eye |  | Measured: every surface pad has paste, and no test pad or fiducial does. That includes R11, R12 and R47, which stay empty. Guide: [11](../../designs/pack-board/eye-check.md#11-solder-paste) |
| FAB-10 | Part numbers with stock | must | review | pass | Same as PRT-12. Check again before ordering. |
| FAB-11 | Parts the machine does not place | should | review | pass | J2 and J3 are left out of the assembly files. Nothing is placed on the underside. |
| FAB-12 | Rotations in the placement preview | must | eye |  | Open. Look at every chip, diode, LED and connector: [production notes][production], step 5. Guide: [15](../../designs/pack-board/eye-check.md#15-at-jlcpcb-before-ordering) |
| FAB-13 | Order only when asked | must | review | pass | Nothing has been ordered. |

## Datasheets used

| Part | Datasheet and revision |
| --- | --- |
| U1 | INA219, SBOS448G, December 2015 |
| U2 | SY6280, revision 0.1, 2011 |
| U3 | MT3608, undated |
| U4 | TPS7A20, SBVS338H, July 2024 |
| U5 | LP5907, SNVS798Q, July 2025 |
| U6 | TLV320AIC3104, SLAS510G, February 2021 |
| U7, U8 | TPA6203A1, SLOS364F, June 2008. Heat figures from the TPA6211A1, SLOS367E, November 2015, in the same package |
| U9 | RTL8152B-VB, 1.0, March 2013 |
| Q1 | AO3400A, revision 3, December 2011 |
| D1 | SMAJ series, Littelfuse, November 2015 |
| D2 | SS34, MDD, 2024 |
| D3 | SMF series, October 2020 |
| D4 | 1N4148W, revision 5, September 2016 |
| D5 to D11 | USBLC6-2, revision 5, October 2011 |
| T1 | H1102NL, H325.R, April 2013 |
| X1 | YXC YSO110TR, undated |
| Y1 | YXC YSX321SL, undated |
| LED1 to LED7 | KT-0603R and KT-0603W, A.0, December 2018 |

## Alternates

For parts that are likely to run out. Stock is from JLCPCB on 23 December 2026.

| Place | Fitted | Alternate | Difference |
| --- | --- | --- | --- |
| C3 | HV1A227M0605PZ, C5246513 | KNM2220UF10V149EC0050, C2982820. 8,755 in stock | Same 6.3 mm can, 7 mm tall instead of 5.8 |
| U5 | LP5907MFX-1.8, C92498 | TPS7A2018PDBVR, C963430. 29,660 in stock | Same pins |
| U4 | TPS7A2033PDBVR, C2862740 | LP5907MFX-3.3, C80670. 8 in stock | Same pins, 5.5 V input at most |
| U7, U8 | TPA6203A1DGNR | TPA6211A1DGNR, C7718. 7 in stock | Same pins, more output power |

## Pins left open

| Pins | Why |
| --- | --- |
| J1 A6, A7, B6, B7, A8, B8 | USB data and side-band. The input takes power only |
| J2 7, 16, 19, 21 to 24, 26 to 29, 31 to 33 | Pi signals this board does not use |
| J6 1, 4 | USB supply and ID. The Pi must not be powered through this cable |
| T1 4, 5, 12, 13 | Not connected inside the part |
| U3 6, U4 4, U5 4 | Not connected inside the chip |
| U6 14, 16 | Second pair of microphone inputs. Unselected inputs are high-impedance |
| U6 19, 20, 22, 23 | Headphone outputs, switched off |

[assembly]: ../../designs/pack-board/assembly.py
[bring-up]: ../../designs/pack-board/bring-up.md
[calc]: ../../designs/pack-board/evidence/calc.txt
[case]: ../../designs/pack-board/case/README.md
[impedance]: ../../designs/pack-board/impedance.py
[layers]: ../../designs/pack-board/evidence/pcb/layers.png
[layout]: ../../designs/pack-board/layout.py
[pages]: ../../designs/pack-board/evidence/schematic/
[parts]: parts.md
[partspic]: ../../designs/pack-board/evidence/pcb/parts.png
[pcb]: ../../designs/pack-board/evidence/pcb-checks.json
[production]: ../../designs/pack-board/production/README.md
[review]: ../../designs/pack-board/evidence/layout-review.txt
[sch]: ../../designs/pack-board/evidence/schematic-checks.json
[spec]: ../../designs/pack-board/spec.py
[top]: ../../designs/pack-board/evidence/pcb/board-top.png
[topology]: topology.md
