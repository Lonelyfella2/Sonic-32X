#!/usr/bin/env python3
"""Cut the Spring Yard Zone 32X background sheet into the two pictures the
SH-2 draws.

usage: python3 syz_bg_prepare.py "<SYZ 32X background.png>" <art dir>

The sheet (32X/art/source/SYZ 32X background.png) has the sky, mountains
and city as one 2560-pixel-wide picture in rows 0-367, and under it the
bush/tree strips (512 wide, one strip per scroll speed, separated by rows of
the sheet colour). Writes <art dir>/syz_bg_top.png (2560x368) and
<art dir>/syz_bg_bush.png (512 wide, the strips stacked with no gaps).
"""
import sys
from PIL import Image

src, art = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
TOP_H = 368
SEP = (149, 177, 200)       # gap between strips on the sheet (give or take a few levels)
BACK = (84, 109, 142)       # sheet background

im.crop((0, 0, im.size[0], TOP_H)).save(art + '/syz_bg_top.png')
px = im.load()
strips, start = [], None
for y in range(TOP_H, im.size[1]):
    gap = all(min(sum(abs(a - b) for a, b in zip(px[x, y], c)) for c in (SEP, BACK)) <= 12 for x in range(0, 512, 7))
    if not gap and start is None:
        start = y
    if gap and start is not None:
        strips.append((start, y)); start = None
if start is not None:
    strips.append((start, im.size[1]))
h = sum(b - a for a, b in strips)
out = Image.new('RGB', (512, h))
y = 0
for a, b in strips:
    out.paste(im.crop((0, a, 512, b)), (0, y)); y += b - a
out.save(art + '/syz_bg_bush.png')
print('bush strips:', [b - a for a, b in strips], 'total', h)
