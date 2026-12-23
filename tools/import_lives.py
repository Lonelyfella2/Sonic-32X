#!/usr/bin/env python3
"""Put the lives counter's "SONIC x" text (32X/hud/Sonic lives.png) into
artnem/HUD - Life Counter Icon.nem.

Run from the repository root: python3 32X/tools/import_lives.py

The art is 12 tiles: 0-3 Sonic's head (2x2, unchanged), 4-7 the text's left
half (2x2: "SO" over "x"), 8-9 the rest of "SONIC" (2x1), 10-11 the lives
digits (2x1, written by Hud_Lives). The text is drawn with palette line 1
(the HUD's line: the same in every zone), the digits with line 0.
Magenta (224,96,224) is transparent; the picture goes 1 pixel down so the
text sits on the same baseline as before.
"""
import sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode

ART = 'artnem/HUD - Life Counter Icon.nem'
IDX = {(252, 252, 0): 12, (180, 144, 0): 13, (216, 144, 0): 13, (108, 72, 0): 14,
       (144, 72, 0): 14, (252, 252, 252): 6, (180, 180, 252): 7, (72, 72, 144): 8,
       (108, 108, 216): 8, (0, 0, 0): 1}
TRANSPARENT = (224, 96, 224)

im = Image.open('32X/hud/Sonic lives.png').convert('RGB')
pix = [[0] * 32 for _ in range(16)]
for y in range(im.size[1]):
    for x in range(im.size[0]):
        c = im.getpixel((x, y))
        if c != TRANSPARENT and y + 1 < 16:
            pix[y + 1][x] = IDX[c]

def tile(tx, ty):
    out = bytearray()
    for y in range(8):
        for x in range(0, 8, 2):
            out.append(pix[ty * 8 + y][tx * 8 + x] << 4 | pix[ty * 8 + y][tx * 8 + x + 1])
    return bytes(out)

old = nem_decode(open(ART, 'rb').read())
art = old[:4 * 32]                                    # Sonic's head
art += tile(0, 0) + tile(0, 1) + tile(1, 0) + tile(1, 1)   # 2x2, column by column
art += tile(2, 0) + tile(3, 0)                        # 2x1
art += bytes(64)                                      # digits (Hud_Lives)
open(ART, 'wb').write(nem_encode(art))
print('wrote', ART)
