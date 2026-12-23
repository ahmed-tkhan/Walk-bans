#!/bin/sh
# Builds everything from a fresh clone of the kit.  usage: scripts/build.sh [KIT_DIR]
# Result: build/card/ (copy to the board, then run install.sh there).
# Without more it builds for the bench: Luckfox Pico Plus with SC3336 camera.
# GLASSES=1 scripts/build.sh builds for our own board, a copy of the Pico Mini with a GC2053.
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
KIT=${1:-${KIT:-$HOME/luckfox-pico}}
if [ "${GLASSES:-0}" = 1 ]; then name=Mini; tree=mini; ours="glasses.dtsi gc2053.dtsi"
else name=Plus; tree=plus; ours=glasses.dtsi; fi
BOARD=${BOARD:-BoardConfig_IPC/BoardConfig-SPI_NAND-Buildroot-RV1103_Luckfox_Pico_$name-IPC.mk}
# the kit's build fails on paths with spaces, which WSL adds from Windows
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

[ -d "$KIT" ] || git clone https://github.com/LuckfoxTECH/luckfox-pico "$KIT"

# our kernel options and device tree additions, added once
K=$KIT/sysdrv/source/kernel
conf=$K/arch/arm/configs/luckfox_rv1106_linux_defconfig
changed=0
for o in CONFIG_VIDEO_GC2053=m CONFIG_IIO=y CONFIG_IIO_ST_LSM6DSX=m; do
    grep -qx "$o" "$conf" || { echo "$o" >> "$conf"; changed=1; }
done
dts=$K/arch/arm/boot/dts/rv1103g-luckfox-pico-$tree.dts
for f in $ours; do
    cmp -s "$here/scripts/$f" "$(dirname "$dts")/$f" || { cp "$here/scripts/$f" "$(dirname "$dts")/"; changed=1; }
    grep -q "$f" "$dts" || { echo "#include \"$f\"" >> "$dts"; changed=1; }
done

cd "$KIT"
if [ "$changed" = 1 ] || [ ! -f output/out/media_out/lib/librockit.so ]; then
    ln -sf "$KIT/project/cfg/$BOARD" .BoardConfig.mk
    ./build.sh
fi

[ -d "$here/build/vo-aacenc-src" ] || git clone --depth 1 --branch v0.1.3 \
    https://github.com/mstorsjo/vo-aacenc "$here/build/vo-aacenc-src"
TC=$KIT/tools/linux/toolchain/arm-rockchip830-linux-uclibcgnueabihf/bin
( cd "$here/build/vo-aacenc-src"
  [ -x configure ] || autoreconf -fi
  PATH=$TC:$PATH ./configure --host=arm-rockchip830-linux-uclibcgnueabihf \
      --prefix="$here/build/vo-aacenc" --disable-shared --enable-static
  PATH=$TC:$PATH make -j"$(nproc)" install )

make -C "$here" all KIT="$KIT"

out=$here/build/card
mkdir -p "$out"
cp "$here/build/recorder" "$here/build/mp4tool-arm" "$out/"
cp "$here/scripts/S21recorder" "$here/scripts/usb-mode.sh" "$here/scripts/recorder.conf" \
   "$here/scripts/install.sh" "$here/NOTICES" "$out/"
echo "done: $out"
echo "flash the kit's images from $KIT/output/image, then see README.md"
