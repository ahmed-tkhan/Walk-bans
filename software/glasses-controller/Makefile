CC = gcc
MCU = attiny1626
DFP ?= dfp
CORE = core/app.c core/buttons.c core/link.c core/music.c
HDR = $(wildcard core/*.h)
WARN = -std=c11 -Wall -Wextra -Werror

all: test firmware

test: build/test
	./build/test

build/test: $(CORE) test/test.c $(HDR)
	@mkdir -p build
	$(CC) $(WARN) -g -fsanitize=address,undefined -fno-sanitize-recover=all -Icore $(CORE) test/test.c -o $@

firmware: build/glasses.hex
	avr-size build/glasses.elf

build/glasses.elf: $(CORE) hw/main.c $(HDR)
	@mkdir -p build
	avr-gcc -mmcu=$(MCU) -B $(DFP)/gcc/dev/$(MCU) -I $(DFP)/include -DF_CPU=3333333UL $(WARN) -std=gnu11 -Os -ffunction-sections -fdata-sections -Wl,--gc-sections -Icore $(CORE) hw/main.c -o $@

build/glasses.hex: build/glasses.elf
	avr-objcopy -O ihex -R .eeprom $< $@

clean:
	rm -rf build

.PHONY: all test firmware clean
