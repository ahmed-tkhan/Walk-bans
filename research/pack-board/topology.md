# Topology: pack-board

Status: design

## Blocks

| Block | Function | Talks to | Notes |
| --- | --- | --- | --- |
| Power in | USB-C, resettable fuse, surge clamp, bulk capacitor | Every 5 V load | 5.1 kΩ on both CC pins, so a USB-C power bank turns on |
| Current monitor | INA219 across a 10 mΩ shunt | Pi, I2C 0x40 | Powered from the Pi's 3.3 V so the I2C levels match. 10 mΩ drops 25 mV at 2.5 A |
| Camera supply | SY6280 power switch, then MT3608 boost to 12.4 V | Camera connector | Off at power-up. Switch limits at about 1.7 A |
| Pi | Raspberry Pi Zero 2 W on a 2×20 header | Everything | Powered through its 5 V header pins |
| Codec | TLV320AIC3104 with a 12.288 MHz oscillator | Pi (I2S, I2C 0x18), amplifiers, microphones | Generates the I2S clocks from the oscillator, so audio timing does not depend on the Pi |
| Amplifiers | Two TPA6203A1, class AB | Codec, transducers | 1 W each into 8 Ω. Class AB because switching amplifiers need output filters on a 1.5 m cable |
| Microphones | Two electret inputs, biased and balanced | Codec | 1 kΩ in each leg, so cable noise couples into both wires and cancels |
| Ethernet | RTL8152B USB to 100 Mb Ethernet, H1102NL magnetics | Pi (USB), camera | The camera firmware has no USB networking, so it connects by Ethernet |
| Beacon and controls | Sounder, two white LEDs, button, status LED | Pi GPIO | Beacon stays off while the Pi boots |

The Phase 0 bench setup uses a WM8960 audio HAT. That codec has been discontinued by its manufacturer, so this board uses the TLV320AIC3104 instead. Raspberry Pi OS kernels already include its driver.

## Power tree

```text
USB-C 5 V, power bank
  -> F1 fuse, 4 A hold -> D1 clamp -> R3 10 mΩ shunt -> +5V
       -> J2 pins 2, 4 -> Raspberry Pi                      0.35 A typical, 1.2 A peak
            -> +3V3 (made by the Pi) -> INA219, codec I/O,
               12.288 MHz oscillator, LEDs, button          15 mA
       -> U2 switch, 1.7 A limit -> CAM_5V
            -> U3 boost -> +12V -> R11 link -> camera       0.45 A typical at 5 V, 1.3 A at the design limit
            or R12 link, 5 V straight through -> camera
       -> U7, U8 amplifiers                                 0.2 A on speech, 0.65 A at full power
       -> FB10 -> RTL8152B                                  85 mA
            -> its own 3.3 V and 1.05 V regulators, not shared
       -> U4 TPS7A20 -> +3V3A -> codec analog               10 mA
            -> U5 LP5907 -> +1V8 -> codec core              5 mA
       -> beacon                                            50 mA when on
```

| Case | Current from the power bank |
| --- | --- |
| Typical: Pi streaming, 2 W camera, speech | about 1.2 A |
| Peak: busy Pi, full-power audio, beacon on | about 2.5 A |
| Every load at its own maximum at once | about 3.3 A |

The Pi's peak figure is an assumption. Raspberry Pi publishes 350 mA typical and recommends a 2 A supply.

Order of start-up: +5V, then the Pi's 3.3 V, then +3V3A, then +1V8. That is the order the codec asks for. Reset stays low until its driver loads. Camera, amplifiers and beacon each have a pull-down, so they stay off until software turns them on.

Power the Pi from this board only. Do not plug a second supply into the Pi's own power port.

## Critical nets

| Net | Target | Notes |
| --- | --- | --- |
| USB_DP, USB_DN | 90 Ω pair | U9 to D5 to J6, short, no layer change |
| MDI0_P/N, MDI1_P/N | 100 Ω pairs | U9 to D6 and D7 to T1. Cross the header between its pins |
| CAM_TXP/N, CAM_RXP/N | 100 Ω pairs | T1 to J4 |
| CAM_SW | As small as possible | U3, L1, D2, C7 and C8 form the switching loop |
| INA_P, INA_N | Kelvin | Taken from the inside edges of R3's pads |
| MIC1LP/LM/RP/RM | Short, over ground | Away from the boost and the amplifier outputs |
| OSC_OUT, MCLK, I2S | 33 Ω at the driver | Oscillator next to the codec |
| ETH_X1, ETH_X2 | Crystal within 5 mm of the pins | Ground plane below, no other signals |
| +5V | Wide copper | 3.3 A worst case |

The Pi's antenna sits under the front edge of this board. Every layer is kept free of copper there, x 20 to 36 mm and y 0 to 8 mm.

## Board

| Item | Choice |
| --- | --- |
| Stackup | JLCPCB JLC04161H-3313, 4 layers, 1.6 mm, 1 oz outer copper |
| Layer 1 | Parts, signals, ground fill |
| Layer 2 | Solid ground, 0.099 mm below layer 1 |
| Layer 3 | Solid +5V |
| Layer 4 | Signals, camera supply, ground fill |
| USB pair, 90 Ω | 0.15 mm traces, 0.18 mm gap. Computed 91 Ω |
| Ethernet pairs, 100 Ω | 0.13 mm traces, 0.20 mm gap. Computed 98 Ω |

[impedance.py](../../designs/pack-board/impedance.py) computes the impedances from the layer thicknesses and dielectric constants JLCPCB publishes for this stackup. Confirm both in [JLCPCB's calculator](https://jlcpcb.com/pcb-impedance-calculator) before ordering, and ask for this stackup in the order.

JLCPCB's [Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) takes standard stackups only. Its calculator lists JLC04161H-3313 as an ordinary option with no surcharge, so it should qualify, but JLCPCB does not say so outright. If it is refused, take the default JLC04161H-7628. Nothing on the board has to change: the pairs become 111 Ω and 119 Ω, and they are so short (9 mm and 40 mm) that the reflection stays below −26 dB.

The Ethernet traces are 0.13 mm wide, narrower than the 0.15 mm used elsewhere, because the pairs have to pass between the header's pins. EasyEDA's JLCPCB rule set for multilayer boards allows 0.102 mm.

The ground plane has one intentional gap, under the Pi's antenna.

## Hand-routed on purpose

| Net | Why |
| --- | --- |
| USB pair, both Ethernet pairs on both sides of T1 | Impedance and matching |
| Boost loop, CAM_SW, feedback | The loop area is the noise source |
| INA219 sense lines | Kelvin connection decides the accuracy |
| Crystal | Short and isolated |
| +5V, ground, thermal vias | Current and heat |

Everything else may be autorouted after placement.

## Schematic

Seven pages, signals joined by name:

| Page | Holds |
| --- | --- |
| 1_Power | Input, current monitor, camera supply |
| 2_Pi | Header, console, beacon, button, status LED |
| 3_Codec | Codec, its regulators and clock |
| 4_Microphones | Microphone inputs, amplifier output filters, audio connector |
| 5_Amplifiers | Both speaker amplifiers |
| 6_Ethernet | RTL8152B, crystal, straps, supplies |
| 7_CameraUSB | Magnetics, camera connector, USB connector |
