#!/usr/bin/env python3
"""Build ss_data.bin for the 3D special stage (32X/sh2/ss.c).

Inputs, next to this script:
  ss_bg.png          512x128 background, up to 15 colours; it repeats
                     every 512 pixels across and every 128 down
  sonic_<name>.png   Sonic's frames, 16-colour indexed PNGs, colour 0 clear:
                     run0-run7 (running, seen from behind), ball0-ball1 (jump);
                     made from sonic_ca22_sheet.png by ca22_frames.py

Layout (all big-endian, offsets from the start of the file):
  0   "SSD1"
  4   u32 offset of background tiles (8x8, one byte per pixel, colours 1-15)
  8   u32 offset of background map (64x16 u16 tile numbers)
  12  u32 offset of background palette (16 u16, 32X colour format)
  16  u32 offset of Sonic palette (16 u16)
  20  u32 offset of Sonic frame table: 10 x {u16 w, u16 h, u32 offset}
"""
import os, struct
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = ["run%d" % i for i in range(8)] + ["ball0", "ball1"]

def c32x(rgb):
    r, g, b = [min(31, v * 31 // 252) for v in rgb[:3]]
    return (b << 10) | (g << 5) | r

def bg():
    im = Image.open(os.path.join(HERE, "ss_bg.png")).convert("RGB")
    assert im.size == (512, 128)
    px = im.load()
    cols = []
    idx = [[0] * 512 for _ in range(128)]
    for y in range(128):
        for x in range(512):
            c = px[x, y]
            if c not in cols: cols.append(c)
            idx[y][x] = cols.index(c) + 1
    assert len(cols) <= 15, "background has more than 15 colours"
    tiles, tmap = [], []
    for ty in range(16):
        for tx in range(64):
            t = bytes(idx[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8))
            if t not in tiles: tiles.append(t)
            tmap.append(tiles.index(t))
    pal = [0] + [c32x(c) for c in cols] + [0] * (15 - len(cols))
    return b"".join(tiles), struct.pack(">%dH" % len(tmap), *tmap), struct.pack(">16H", *pal)

def sonic():
    pal = None; table = b""; pix = b""
    for name in FRAMES:
        im = Image.open(os.path.join(HERE, "sonic_%s.png" % name))
        assert im.mode == "P"
        if pal is None:
            p = im.getpalette()[:48]
            pal = struct.pack(">16H", *[c32x(p[i * 3:i * 3 + 3]) for i in range(16)])
        w, h = im.size
        table += struct.pack(">HHI", w, h, len(pix))
        pix += bytes(im.getdata()) if not hasattr(im, "get_flattened_data") else bytes(im.get_flattened_data())
        while len(pix) % 4: pix += b"\0"
    return pal, table, pix

tiles, tmap, bgpal = bg()
spal, stab, spix = sonic()
hdr = 24
parts = [tiles, tmap, bgpal, spal, stab]
offs = []; pos = hdr
for p in parts:
    offs.append(pos); pos += len(p)
    pos = (pos + 3) & ~3
# frame table offsets point into the pixel block, which follows the table
pix_off = pos
stab = b"".join(struct.pack(">HHI", *struct.unpack(">HHI", stab[i:i + 8])[:2],
                pix_off + struct.unpack(">HHI", stab[i:i + 8])[2]) for i in range(0, len(stab), 8))
parts[4] = stab
out = bytearray(b"SSD1" + struct.pack(">5I", *offs))
for p, o in zip(parts, offs):
    out += b"\0" * (o - len(out)); out += p
out += b"\0" * (pix_off - len(out)); out += spix
open(os.path.join(HERE, "ss_data.bin"), "wb").write(out)
print("%d bytes: %d background tiles" % (len(out), len(tiles) // 64))
