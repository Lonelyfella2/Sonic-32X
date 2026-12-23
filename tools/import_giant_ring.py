#!/usr/bin/env python3
"""Giant ring frames from 32X/art/source/Giant ring.png -> artunc/Giant Ring.unc

The sheet is one column of 8 cells, 66x66 with a 1-pixel border, so each frame
is 64x64. A frame becomes 64 tiles in the layout of _maps/Giant Ring.asm: four
4x4-tile pieces (top left, top right, bottom left, bottom right), each stored
column by column. Colours go to palette line 1's ring colours (6 white, C yellow,
D orange, E brown), the only ring colours every zone's palette has.
PREVIEW=file.png renders the result.
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
SRC = os.path.join(ROOT, '32X', 'art', 'source', 'Giant ring.png')
OUT = os.path.join(ROOT, 'artunc', 'Giant Ring.unc')

COLOURS = {
    (240, 240, 240): 6,		# white highlight
    (240, 240, 0): 0xC,		# yellow
    (240, 216, 0): 0xC,		# light gold (no slot of its own)
    (240, 176, 0): 0xD,		# gold
    (184, 104, 0): 0xD,		# dark gold
    (136, 56, 0): 0xE,		# brown outline
}
BACKGROUND = {(38, 123, 218), (27, 89, 153), (147, 187, 236)}

im = Image.open(SRC).convert('RGB')
frames = []
for f in range(8):
    px = [[0] * 64 for _ in range(64)]
    for y in range(64):
        for x in range(64):
            c = im.getpixel((1 + x, 66 * f + 1 + y))
            if c in BACKGROUND:
                continue
            if c not in COLOURS:
                raise SystemExit('frame %d: unknown colour %s at %d,%d' % (f, c, x, y))
            px[y][x] = COLOURS[c]
    frames.append(px)

out = bytearray()
for px in frames:
    for py0, px0 in ((0, 0), (0, 32), (32, 0), (32, 32)):
        for tx in range(4):
            for ty in range(4):
                for y in range(8):
                    row = px[py0 + ty * 8 + y][px0 + tx * 8: px0 + tx * 8 + 8]
                    for i in range(0, 8, 2):
                        out.append((row[i] << 4) | row[i + 1])
assert len(out) == 8 * 0x800
open(OUT, 'wb').write(out)
print('8 frames, %d bytes -> %s' % (len(out), os.path.relpath(OUT, ROOT)))

if os.environ.get('PREVIEW'):
    pal = {0: (40, 40, 80), 6: (252, 252, 252), 0xC: (252, 252, 0), 0xD: (216, 144, 0), 0xE: (144, 72, 0)}
    p = Image.new('RGB', (8 * 68, 68), pal[0])
    for f, px in enumerate(frames):
        for y in range(64):
            for x in range(64):
                p.putpixel((f * 68 + 2 + x, 2 + y), pal[px[y][x]])
    p.resize((p.width * 2, p.height * 2), Image.NEAREST).save(os.environ['PREVIEW'])
