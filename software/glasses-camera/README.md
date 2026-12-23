# Recorder for the glasses

Records from power-on to the SD card: 30 fps H.265 (or H.264) with AAC sound, 3-minute files
`DCIM/100GLASS/GLASnnnn.MP4`, a `.gcsv` motion log beside each. A power cut costs about the last
second; the file is finished later. Talks to the controller over LINK.

## Build (Ubuntu 22.04)

    apt-get install git build-essential autoconf automake libtool ffmpeg   # plus the kit's own list
    make test                          # PC tests
    scripts/build.sh ~/luckfox-pico    # kit, sound encoder, recorder; result in build/card/
    GLASSES=1 scripts/build.sh ~/luckfox-pico    # the same for our own board

## Onto a Luckfox Pico Plus with SC3336 camera

1. Flash the image from the kit's `output/image` as the Luckfox wiki describes.
2. Copy `build/card/` to the board (`adb push`), run `sh install.sh`, format a card FAT32, reboot.
3. Log: `/tmp/recorder.log`. Stop cleanly: `killall recorder`.

On the bench nothing needs wiring. LINK is UART3; `USB_GPIO` unset means USB never switches to
drive mode. Settings: `/etc/recorder.conf`.

## First evening

1. A file appears; it plays on a PC and a phone; 30 fps, correct length (`ffprobe`).
2. Clap on camera: sound in step? If not, change `AAC_PRIMING`. Listen for encoder noise.
3. Pull power 20 times while recording; `mp4tool-arm repair FILE` must give 1 and the file must play.
4. 100 power-on cycles; `boot.log` on the card gets the seconds from kernel start to first saved
   frame. Add the loader time (film a stopwatch). No hangs; above 5 s is a fail.
5. `clock_gap_ms` in `boot.log` small (else the motion log is out of step).
6. Ten minutes: temperature, dropped frames ("queue full" in the log), free memory.
7. Wire 5 V through a divider (100k/150k) to a free pin, set its number as `USB_GPIO`, run `install.sh`
   again: the drive appears on the computer and the phone. adb over USB is off from then on.

## Tested and not tested

Tested on a PC, under address and undefined-behaviour sanitizers: the MP4 writer and repair with
ffmpeg streams (per format: finished file, late and missing sound, 30 cuts while recording,
10 cuts of a finished file, 5 torn tails), LINK lines, repeated commands and STAT timing. The MP4
tests also pass with the ARM build under qemu. The device tree addition compiles.

Only compiled and linked, never run: camera, encoder, microphones, motion log, the recorder's
main loop. Never run at all: `build.sh` as a whole (kernel rebuild), the start, USB and install
scripts. Written from the kit's driver but never tried: `gc2053.dtsi`, for the camera of the
glasses (copy the kit's `gc2053_*` tuning file to `/oem/usr/share/iqfiles`). Open: microphone gain.
