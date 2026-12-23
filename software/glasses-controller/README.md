# Controller firmware (ATtiny1626, left arm)

`core/` is the logic with no hardware access (`hal.h` is its only way out), `hw/main.c` the chip layer, `test/test.c` a pretend camera board and music module.

**Test:** `make test` (gcc, warnings are errors, address and undefined-behaviour sanitizers).

**Build:** `make firmware DFP=/path/to/dfp` (gcc-avr, avr-libc, and Microchip's ATtiny_DFP pack from packs.download.microchip.com, unzipped; built with 3.4.278). Result: `build/glasses.hex`, about 8 KB of 16 KB flash, 0.3 KB of 2 KB RAM plus stack.

**Program over UPDI** with a 3.3 V USB serial adapter: adapter RX to PA0, adapter TX to PA0 through 1 kohm, common ground, board powered. Then `pip install pymcuprog` and `pymcuprog write -d attiny1626 -t uart -u COM5 -f build/glasses.hex --erase --verify`. Leave the fuses at their defaults; consider enabling brown-out detection.

## States

    OFF <-> MUSIC          hold play 2 s (6 s: pairing)
    OFF/MUSIC -record-> STARTING -REC-> RECORDING -record, 10 min, hot, folded, low battery-> STOPPING
    STOPPING -SAVED-> READY -20 s-> CLOSING -SAFE or 5 s silence-> OFF/MUSIC
    READY -record-> STARTING (START)            CLOSING -record-> off, then STARTING
    STARTING: no HELLO/REC in 6 s: power cycle once, then FAULT (error tone, 3 s)
    any -USB plugged-> clip closed, power cycled -> USB -unplugged-> CLOSING
    USB plugged, camera off: CHARGING (status light shows the charger)

Camera states and music run side by side. ERR from the camera: error tone, CLOSING.

## Timings

Debounce and record press 30 ms; click gap 400 ms; STOP and OFF repeated every 1 s; SAVED awaited 8 s, then OFF; no STAT for 16 s: error, close; battery warning below 3.70 V, stop below 3.60 V for 5 s (about 15 % and 5 %); too hot at STAT 80 C; watchdog 1 s; off = power-down with a 1 s wake to look for USB.

## Tested on a PC

Every action of the architecture page, every LINK message and error, lost and wrong bytes, bounce, silent camera, USB during start and recording, new and dead music module, 50 rounds of random input.

## Needs the real board (none of this has run on a chip)

- Pull-downs on PB0, PB1, PB4 keep camera, amplifier and module quiet while the pins float; nothing may pull RST# low.
- LINK one-wire open-drain setup; VDD must be at least 3.0 V for the ADC reference.
- The module starts by itself when the battery is connected. The controller greets it, writes the settings into a new one, and switches it off.
- Music module: command spelling is from its manual. Check setup, the "Ready" line, boot by SYS_CTRL, POWER OFF OFF, pin 4, tone loudness. TONE_MS and the boot wait are guesses.
- The module is off unless music plays, so a tone during a silent recording waits for it to boot (about 1 s guessed), and the phone may reconnect meanwhile.
- Battery thresholds (voltage sags under load) and HOT_C must be set by measurement.
- Sleep current, and no current leaking into the module through PB2 while it is off.
