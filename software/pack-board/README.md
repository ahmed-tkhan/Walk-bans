# Pack board: Linux setup

What the Raspberry Pi Zero 2 W needs to use the [pack board](../../designs/pack-board/bring-up.md).

**Never run on hardware.** The overlay compiles without warnings and applies to the Zero 2 W's own device tree. [check_overlay.py](check_overlay.py) finds its pins, addresses and clock equal to the board's netlist. The names in [mixer.sh](mixer.sh) were compared with the source of the Pi's 6.12 kernel. Every driver used here is switched on in Raspberry Pi's 32-bit and 64-bit kernels of that version.

It is for the pack board only. The WM8960 HAT used on the bench needs Waveshare's setup instead.

## Install

On the Pi, in this folder:

```text
sudo apt install device-tree-compiler
dtc -@ -I dts -O dtb -o walk-bans-pack.dtbo walk-bans-pack-overlay.dts
sudo cp walk-bans-pack.dtbo /boot/firmware/overlays/
```

Add these lines to `/boot/firmware/config.txt`, then reboot:

```text
dtoverlay=walk-bans-pack
dtoverlay=dwc2,dr_mode=host
enable_uart=1
```

The second line makes the Pi's USB port talk to the Ethernet chip. The third turns on the serial console at J3.

## Use

| To | Do |
| --- | --- |
| See the sound card | `aplay -l` lists `WalkBansPack` |
| Set the levels | `sh mixer.sh`. It starts quiet, 40 dB below full scale. Raise `PCM Playback Volume` in `alsamixer`, then `sudo alsactl store` |
| Turn the amplifiers on | `echo 1 \| sudo tee /sys/class/leds/pack:amplifiers/brightness`, and `0` for off |
| Play a tone, left then right | `speaker-test -D plughw:WalkBansPack -c 2 -t sine -f 440 -l 1` |
| Record five seconds | `arecord -D plughw:WalkBansPack -f S16_LE -r 48000 -c 2 -d 5 test.wav` |
| Turn the camera supply on | `echo 1 \| sudo tee /sys/class/leds/pack:camera/brightness` |
| Start the beacon, half a second on and off | `echo timer \| sudo tee /sys/class/leds/pack:beacon/trigger`, and `none` to stop. It is loud |
| Read the current | `grep . /sys/class/hwmon/hwmon*/name` finds the folder called `ina219`. Its `curr1_input` is in mA |
| Watch the button | `sudo evtest`, from the package of that name. It sends `KEY_PROG1` |

The camera supply and the amplifiers are listed as LEDs because Linux has a ready on and off switch for those. All four outputs are off after a reboot.

Use 8 Ω transducers only. Playing and recording at the same time works at one sample rate for both. 48 kHz comes straight from the board's oscillator, 44.1 kHz goes through the codec's PLL.

The microphone bias is 2.5 V. For 2.0 V write `dtoverlay=walk-bans-pack,micbias=1`, for 3.3 V `micbias=3`.

## Check it after a change

With `dtc` and `fdtoverlay` installed, from the repository root:

```text
python software/pack-board/check_overlay.py /boot/firmware/bcm2710-rpi-zero-2-w.dtb
```
