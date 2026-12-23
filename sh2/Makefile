# Builds sh2.bin, the SH-2 program that 32X/Header.asm includes.
# Needs Chilly Willy's 32X devkit (sh-elf-gcc), default /opt/toolchains/sega:
#   https://github.com/viciious/32XDK/releases
# The normal ROM build does NOT need this: sh2.bin is checked in. Rebuild it
# only after changing the SH-2 code or the background art:
#   make            (runs mars_bg.py on ../art/ghz_bg.png and mars_pcm.py on
#                    ../../SampleTable.asm, then compiles)

GENDEV ?= /opt/toolchains/sega
PREFIX  = $(GENDEV)/sh-elf/bin/sh-elf-
CC      = $(PREFIX)gcc
OBJCOPY = $(PREFIX)objcopy
PYTHON ?= python3

CFLAGS  = -m2 -mb -O2 -fomit-frame-pointer -ffreestanding -Wall
LDFLAGS = -nostdlib -T mars.ld -Wl,-Map=sh2.map

all: sh2.bin mz_bg.bin sega_bg.bin syz_bg.bin sbz_bg.bin slz_bg.bin sbz3_bg.bin fz_bg.bin

bg_pal.bin bg_segs.bin bg_map.bin bg_info.h: ../art/ghz_bg.png mars_bg.py
	$(PYTHON) mars_bg.py ../art/ghz_bg.png .

# Labyrinth Zone background: lz_bg.bin goes in the 68000 ROM (32X/MarsBG.asm)
lz_bg.bin lz_info.h: ../art/lz_bg.png mars_bg.py
	$(PYTHON) mars_bg.py ../art/lz_bg.png . lz

# Marble Zone background: mz_bg.bin goes in the 68000 ROM (32X/MarsBG.asm)
mz_bg.bin mz_info.h: ../art/mz_bg_outdoor.png ../art/mz_bg_indoor.png ../art/mz_bg_torches.png mars_bg_mz.py
	$(PYTHON) mars_bg_mz.py ../art .

# Banded backgrounds (mars_bg_gen.py, drawn by render_gen in main.c): each
# <zone>_bg.bin is appended to the ROM past the 68000's 1MB window by
# build.lua (only the SH-2 reads them)
GEN_BG = sega_bg.bin syz_bg.bin sbz_bg.bin slz_bg.bin sbz3_bg.bin fz_bg.bin
sega_bg.bin: ../art/sega_frames.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . sega
syz_bg.bin: ../art/syz_bg_top.png ../art/syz_bg_bush.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . syz
sbz_bg.bin: ../art/sbz_bg.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . sbz
slz_bg.bin: ../art/slz_bg.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . slz
sbz3_bg.bin: ../art/sbz3_bg.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . sbz3
fz_bg.bin: ../art/fz_bg.png mars_bg_gen.py
	$(PYTHON) mars_bg_gen.py ../art . fz

pcm_data.bin pcm_table.h: ../../SampleTable.asm mars_pcm.py
	$(PYTHON) mars_pcm.py ../../SampleTable.asm ../.. .

main.o: main.c bg_info.h lz_info.h mz_info.h pcm_table.h
	$(CC) $(CFLAGS) -c $< -o $@

ss.o: ss.c bg_info.h ss_sin.h
	$(CC) $(CFLAGS) -c ss.c -o ss.o

crt0.o: crt0.s
	$(CC) -m2 -mb -c $< -o $@

bgdata.o: bgdata.s bg_pal.bin bg_segs.bin bg_map.bin pcm_data.bin
	$(CC) -m2 -mb -c $< -o $@

sh2.elf: crt0.o main.o ss.o bgdata.o mars.ld
	$(CC) $(CFLAGS) $(LDFLAGS) crt0.o main.o ss.o bgdata.o -lgcc -o $@

sh2.bin: sh2.elf
	$(OBJCOPY) -O binary -j .text $< $@

clean:
	rm -f *.o sh2.elf sh2.map

.PHONY: all clean
