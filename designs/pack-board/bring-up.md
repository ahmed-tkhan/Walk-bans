# Bring-up: pack board, revision A

The order in which to power and test a new board. Each step uses only what the steps before it have proved, so a fault shows up before it can damage the next part.

Nothing here has been run yet, because no board exists. The expected values come from [calc.py](calc.py) and the datasheets.

Write each reading into the last column. Photograph the board and the scope screens, and save them under `evidence/bring-up/`.

**Three ways to destroy something**

- Fit R11 **or** R12, never both. R11 sends 12 V to the camera, R12 sends 5 V. Measure or read what the camera needs first.
- Power the Pi from this board only. Leave the Pi's own power port empty.
- With a bench supply, connect the cable first and switch the output on second. Plugging in a live, stiff supply can push the 5 V rail past the 6 V limit of U2, U7 and U8. A USB-C charger or power bank does not do this.

## What you need

- Bench supply with a current limit, and a USB-C breakout or cut cable for J1
- Multimeter, and an oscilloscope of 100 MHz or more with a 10:1 probe
- 3.3 V serial adapter for J3
- Two 8 Ω resistors of 2 W, to stand in for the transducers
- Raspberry Pi Zero 2 W with Raspberry Pi OS and the serial console turned on
- Short Micro-USB to Micro-USB cable from J6 to the Pi's data port, the one marked USB

The test pads and their names are in the [picture of the top side](evidence/pcb/board-top.png). Two are too crowded to have a name: TP16 sits just below J1, and TP10 is the round pad just above J6.

## 1. Look, with no power

| Check | Good | Seen |
| --- | --- | --- |
| U6 and U9 under a magnifier | Pin 1 at the printed dot, no solder bridges, sides wetted | |
| U1 to U5, U7, U8 | Pin 1 at the printed dot | |
| C3, D1 to D4, all LEDs, BZ1 | Polarity as printed | |
| T1, X1, Y1 | Pin 1 at the printed dot | |
| J1 and J6 | All four shell legs soldered, no bridges between contacts | |
| R11, R12, R47 | Empty | |
| J2 | Body under the board, solder on top, straight | |

## 2. Resistance to ground, with no power

Nothing plugged in, Pi off. Hold the probes until the reading settles, because the capacitors charge first. A dead short, below about 10 Ω, means stop. Otherwise note the value: the second board should read about the same.

| Pad | Rail | Seen |
| --- | --- | --- |
| TP16 | USB-C input | |
| TP1 VIN | After the fuse | |
| TP2 5V | +5V | |
| TP4 3V3 | +3V3, normally made by the Pi | |
| TP5 C5V | Camera 5 V, after switch U2 | |
| TP6 12V | Boost output | |
| TP8 CAMV | Camera connector | |
| TP17 E5V | Ethernet 5 V | |
| TP9 E3V3 | Ethernet 3.3 V | |
| TP10 | Ethernet 1.05 V. A few tens of ohms can be normal for a chip core | |
| TP12 3V3A | Codec 3.3 V | |
| TP13 1V8 | Codec 1.8 V | |

Also measure R3, across the two ends of the shunt: it should read as a short. From J2 pin 2 to TP2 should too.

## 3. First power, without the Pi

Supply at 5.0 V, limit at 0.3 A, into J1. LED1 lights.

| Pad | Expect | Seen |
| --- | --- | --- |
| Supply current | Under 0.15 A. More means stop | |
| TP2 5V | 5.0 V | |
| TP17 E5V | 5.0 V | |
| TP9 E3V3 | 3.3 V, made inside U9 | |
| TP10 | 1.05 V, made inside U9 | |
| TP4 3V3 | 0 V, because the Pi makes this rail | |
| TP12 3V3A, TP13 1V8 | 0 V, because they wait for the Pi's 3.3 V | |
| TP5, TP6, TP8 | 0 V, because the camera supply starts off | |

## 4. Stand in for the Pi's 3.3 V

This tests the codec's supplies and clock before a Pi is at risk. Keep the 5 V on. Feed 3.3 V, limited to 50 mA, into TP4. Switch it off before the 5 V when you finish.

| Point | Expect | Seen |
| --- | --- | --- |
| Current into TP4 | Under 20 mA | |
| TP12 3V3A | 3.25 to 3.35 V | |
| TP13 1V8 | 1.76 to 1.84 V | |
| R23, either end | 12.288 MHz square wave, 3.3 V high | |

Now the camera supply, still with nothing on J4. Connect pin 15 of J2 to TP4 through a 1 kΩ resistor.

| Point | Expect | Seen |
| --- | --- | --- |
| TP5 C5V | 5.0 V | |
| TP6 12V | 12.4 V, anywhere from 11.9 to 12.9 | |
| TP8 CAMV | 0 V, because neither link is fitted | |
| Sound | Listen for a whine from L1. With no load the boost skips pulses | |

## 5. With the Pi

Everything off. Plug the board onto the Pi, all 40 pins, screw holes lined up. Set the limit to 1.5 A, or use the power bank.

| Check | Expect | Seen |
| --- | --- | --- |
| TP4 3V3 | 3.3 V within a second | |
| Supply current, idle | 0.2 to 0.5 A | |
| TP2 5V while the Pi boots | Never below 4.75 V. Use the scope, one shot | |
| J3 at 115200 baud | Boot messages. TX on the board is the Pi's output, so it goes to the adapter's RX | |

Then try the real power bank. The board has 273 µF behind the connector, more than USB allows at plug-in, so a cautious bank may refuse to start. If it does, try another bank before changing the board.

## 6. One block at a time

The commands are for Raspberry Pi OS with I2C turned on and `i2c-tools` installed. `pinctrl` sets a pin by hand, which is enough for these tests. Do them before installing the [overlay](../../software/pack-board/README.md): once its drivers hold the chips, `i2cdetect` shows `UU` instead of 18 and 40.

| Block | Do | Expect | Seen |
| --- | --- | --- | --- |
| Status light | `pinctrl set 24 op dh` | LED5 on | |
| Button | `pinctrl get 27`, then hold SW1 and repeat | `hi`, then `lo` | |
| Beacon | `pinctrl set 17 op dh`, then `dl` to stop | LED3, LED4 and the sounder. It is loud: 85 dB at 10 cm. If it only ticks, it has no tone generator of its own, although LCSC lists it with one. Then software has to switch GPIO17 at 2.7 kHz | |
| I2C | `pinctrl set 26 op dh`, then `i2cdetect -y 1` | 18 and 40 | |
| Current monitor | `echo ina219 0x40 \| sudo tee /sys/bus/i2c/devices/i2c-1/new_device`, then read `curr1_input` under `/sys/class/hwmon/` | Within 5 % of the bench supply, in mA | |
| Camera supply | `pinctrl set 22 op dh` | TP5 5 V, TP6 12.4 V | |
| Ethernet | `dtoverlay=dwc2,dr_mode=host` in `config.txt`, J6 cabled to the Pi, then `lsusb` | `0bda:8152` | |
| Ethernet link | Wire J4 to a network plug: 5 and 6 to contacts 1 and 2, 7 and 8 to contacts 3 and 6. The chip swaps the pairs by itself if needed. Then `ethtool eth0` | 100 Mb/s, full duplex | |

## 7. Camera

1. Read the voltage on the camera board or in its datasheet. Do not guess from the connector.
2. With the power off, fit R11 for 12 V or R12 for 5 V.
3. Turn the supply on with nothing in J4. Measure TP8 and contacts 1 and 2 of J4 against contacts 3 and 4.
4. Turn it off, plug the camera in, turn it on. LED2 lights.

| Check | Expect | Seen |
| --- | --- | --- |
| TP8 with the camera streaming | Within 5 % of the value without it | |
| Current from the monitor | About 0.45 A more for a 2 W camera on 12 V | |
| Ripple at TP6, probe on its ground spring | Around 10 mV at 2 W, plus switching spikes | |

## 8. Audio

Install the [overlay and set the mixer](../../software/pack-board/README.md) first. Use **8 Ω** loads only. Below 6.4 Ω the amplifiers are outside their rating.

| Check | Expect | Seen |
| --- | --- | --- |
| Microphone bias, at the ends of R29 and R31 that are joined, with recording on | 2.5 V, or 2.0 V if the driver is set that way | |
| Speaker contacts 6 to 7 and 8 to 9 of J5, no sound | Under 20 mV DC | |
| 1 kHz tone at full scale into 8 Ω | About 4 V peak, no clipping | |
| Noise with recording on and the inputs shorted | Write it down, camera supply on and off | |

If the noise changes with the camera supply, note the frequency. The boost switches near 1.0 to 1.2 MHz, so an audible tone would come from light-load skipping.

## 9. Heat, after 30 minutes under load

Measured in open air in a room. Inside a closed box everything runs warmer, by about 22 °C in typical use.

| Part | Rise above the room | Stop above | Seen |
| --- | --- | --- | --- |
| U2 | 35 °C at 1.3 A | 90 °C | |
| U3, L1, D2 | 32, 10 and 20 °C at 1.3 A | 90 °C | |
| U7, U8 | 44 °C at the worst sine level, a few degrees on speech | 90 °C | |
| U9 | 20 °C | 80 °C | |

## 10. Values that may need changing

| Measure | How | If it is out |
| --- | --- | --- |
| Crystal drive | Swing at Y1 pin 3 with a probe of 1 pF or less. Below 1.5 V peak to peak keeps the crystal under its 0.2 mW | Fit 27 pF at C65 and C66. That cuts the drive by about 30 % and moves the frequency by about +25 ppm |
| Boost output | TP6 at full load | R9 and R10 set it: 0.6 V × (1 + R9 / R10) |
| Camera current limit | Load TP5 until it drops: 1.3 to 2.2 A | R8 sets it: 6800 / R8, in amps |
| Current from the console into a board that is off | TP4 with the adapter plugged in and no 5 V. Write it down | R14 and R15 keep it under 3 mA. Raise them if TP4 comes up far enough to half-start something |

## Afterwards

Update the [status table](../../README.md#status), and put every change to a value into [spec.py](spec.py) so the next revision starts from it.
