#!/bin/sh
# Records the USB camera's own H.264 to 5-minute files until power is removed.
# No re-encoding, so a Pi Zero 2 W has little to do. No sound.
# The files are fragmented MP4, so a power cut leaves the last one playable.
set -eu

DEVICE=${DEVICE:-/dev/video0}
OUT=${OUT:-$HOME/videos}

# The Pi has no battery clock, so sessions are numbered, not dated.
mkdir -p "$OUT"
n=1
while [ -e "$OUT/$(printf 'session%04d' "$n")" ]; do
    n=$((n + 1))
done
dir="$OUT/$(printf 'session%04d' "$n")"
mkdir "$dir"

exec ffmpeg -hide_banner -loglevel warning -nostdin \
    -f v4l2 -input_format h264 -video_size 1920x1080 -framerate 30 \
    -use_wallclock_as_timestamps 1 -i "$DEVICE" \
    -c:v copy -an \
    -f segment -segment_time 300 -reset_timestamps 1 \
    -segment_format_options movflags=+frag_keyframe+empty_moov \
    "$dir/clip%03d.mp4"
