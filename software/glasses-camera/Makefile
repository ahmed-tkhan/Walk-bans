# make test                 PC tests (gcc, ffmpeg, python3)
# make all KIT=... AACENC=... cross build against a built luckfox-pico kit
CC ?= gcc
CFLAGS = -O2 -g -Wall -Wextra -std=gnu11
SAN = -fsanitize=address,undefined -fno-sanitize-recover=all
B = build

KIT ?= $(HOME)/luckfox-pico
AACENC ?= $(B)/vo-aacenc
CROSS ?= $(KIT)/tools/linux/toolchain/arm-rockchip830-linux-uclibcgnueabihf/bin/arm-rockchip830-linux-uclibcgnueabihf-
MEDIA = $(KIT)/output/out/media_out
INC = -I$(MEDIA)/include -I$(MEDIA)/include/rockchip -I$(MEDIA)/include/rkaiq \
      -I$(MEDIA)/include/rkaiq/uAPI2 -I$(MEDIA)/include/rkaiq/common -I$(MEDIA)/include/rkaiq/xcore \
      -I$(MEDIA)/include/rkaiq/algos -I$(MEDIA)/include/rkaiq/iq_parser -I$(MEDIA)/include/rkaiq/iq_parser_v2 \
      -I$(AACENC)/include
LIBS = -L$(MEDIA)/lib -Wl,-rpath-link,$(MEDIA)/lib -lrockit -lrkaiq -lrockchip_mpp -lrga -lpthread -lm
SRC = src/recorder.c src/camera.c src/audio.c src/gyro.c src/mp4.c src/link.c src/ctl.c

test: $(B)/mp4tool $(B)/test_link $(B)/test_ctl
	$(B)/test_link
	$(B)/test_ctl
	python3 -I tests/test_mp4.py $(B)/mp4tool $(B)/test-files

$(B)/mp4tool: src/mp4tool.c src/mp4.c src/mp4.h | $(B)
	gcc $(CFLAGS) $(SAN) -o $@ src/mp4tool.c src/mp4.c

$(B)/test_link: tests/test_link.c src/link.c src/link.h | $(B)
	gcc $(CFLAGS) $(SAN) -o $@ tests/test_link.c src/link.c

all: $(B)/recorder $(B)/mp4tool-arm

$(B)/recorder: $(SRC) src/*.h | $(B)
	$(CROSS)gcc $(CFLAGS) -DRV1106_1103 $(INC) -o $@ $(SRC) $(wildcard $(AACENC)/lib/libvo-aacenc.a) $(LIBS)

$(B)/mp4tool-arm: src/mp4tool.c src/mp4.c src/mp4.h | $(B)
	$(CROSS)gcc $(CFLAGS) -o $@ src/mp4tool.c src/mp4.c

$(B):
	mkdir -p $(B)

clean:
	rm -rf $(B)
.PHONY: test all clean

$(B)/test_ctl: tests/test_ctl.c src/ctl.c src/ctl.h | $(B)
	gcc $(CFLAGS) $(SAN) -o $@ tests/test_ctl.c src/ctl.c
