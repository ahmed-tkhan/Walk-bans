# Errand camera: test recorder

For the table test in [the plan](../../research/errand-camera/plan.md). **Not yet run on a Pi or with a camera.**

On Raspberry Pi OS Lite, with the camera plugged in through the OTG adapter:

    sudo apt install ffmpeg v4l-utils
    v4l2-ctl --list-formats-ext          # the camera must list H264 at 1920x1080, 30 fps
    sudo install -m 755 record.sh /usr/local/bin/
    sudo install -m 644 errand-camera.service /etc/systemd/system/
    sudo systemctl enable --now errand-camera

It now records whenever the Pi has power. Videos are in `~/videos`, one folder per power-on.

    journalctl -u errand-camera          # if nothing appears
    sudo systemctl stop errand-camera    # before copying files

Check after the first run: the files play, their length is right, and `vcgencmd measure_temp` stays reasonable. If the camera lists more than one video device, set `DEVICE` in the service file.

Pulling the power can lose the last moments and, rarely, damage the card. Stop the service first when you can.
