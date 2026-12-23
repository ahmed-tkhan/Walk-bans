#!/bin/sh
# Run on the board, from the folder that build.sh made.
set -e
cd "$(dirname "$0")"
cp recorder mp4tool-arm usb-mode.sh /usr/bin/
[ -f /etc/recorder.conf ] || cp recorder.conf /etc/
cp S21recorder /etc/init.d/
chmod +x /usr/bin/recorder /usr/bin/usb-mode.sh /etc/init.d/S21recorder
# The kit's own camera application and its loader must not also run. On the bench the kit's USB
# service stays, because adb needs it. In the glasses the recorder owns the USB port.
usb=
grep -q '^export USB_GPIO=[0-9]' /etc/recorder.conf && usb=S50usbdevice
for f in S21appinit S99_auto_reboot $usb; do
    [ -f "/etc/init.d/$f" ] && mv "/etc/init.d/$f" "/etc/$f.off"
done
sync
echo "installed; reboot"
