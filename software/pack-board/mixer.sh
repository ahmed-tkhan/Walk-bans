#!/bin/sh
# Set up the pack board's codec: microphones in, transducers out, both quiet to start with.
# Not tested on hardware. Run it once, listen, raise the levels, then: sudo alsactl store
set -eu

set_to() { amixer -q -c WalkBansPack cset name="$1" "$2"; }

# Microphones: differential into the amplifier, 20 dB of gain (0 to 119, half a dB each)
set_to 'Left Line1L Mux' differential
set_to 'Right Line1R Mux' differential
set_to 'Left PGA Mixer Line1L Switch' on
set_to 'Right PGA Mixer Line1R Switch' on
set_to 'PGA Capture Volume' 40,40
set_to 'PGA Capture Switch' on,on

# Transducers: 40 dB below full scale (0 to 127, half a dB each). Full scale is 1 W into 8 ohms.
set_to 'PCM Playback Volume' 47,47
set_to 'Left DAC Mux' DAC_L1
set_to 'Right DAC Mux' DAC_R1
set_to 'Left Line Mixer DACL1 Switch' on
set_to 'Right Line Mixer DACR1 Switch' on
set_to 'Line DAC Playback Volume' 118,118
set_to 'Line Playback Volume' 0,0
set_to 'Line Playback Switch' on,on
