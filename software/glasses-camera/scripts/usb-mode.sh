#!/bin/sh
# Show the card to the computer as a plain drive. Chosen once per power-up.
[ -f /etc/recorder.conf ] && . /etc/recorder.conf
dev=${CARD_DEV:-/dev/mmcblk1p1}
dir=${CARD_DIR:-/mnt/sdcard}
i=0
while grep -q " $dir " /proc/mounts && [ $i -lt 20 ]; do umount "$dir" || sleep 1; i=$((i + 1)); done
grep -q " $dir " /proc/mounts && exit 1     # never share a mounted card

mount -t configfs none /sys/kernel/config 2>/dev/null
g=/sys/kernel/config/usb_gadget/drive
mkdir -p $g/strings/0x409 $g/configs/c.1 $g/functions/mass_storage.0
echo 0x1d6b > $g/idVendor
echo 0x0104 > $g/idProduct
echo glasses > $g/strings/0x409/product
echo 0001 > $g/strings/0x409/serialnumber
echo 1 > $g/functions/mass_storage.0/lun.0/removable
echo "$dev" > $g/functions/mass_storage.0/lun.0/file
ln -s $g/functions/mass_storage.0 $g/configs/c.1/
ls /sys/class/udc | head -n 1 > $g/UDC
