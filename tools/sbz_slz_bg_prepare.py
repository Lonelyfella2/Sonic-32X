#!/usr/bin/env python3
"""Cut the Scrap Brain, Star Light and Final Zone background pictures out
of Philip's sheets (32X/art/source/) into the pictures mars_bg_gen.py reads:

  32X/art/sbz_bg.png   Scrap Brain acts 1-2: clouds, brown city, black city
                       (1280x560, from "SBZ bg source.png")
  32X/art/sbz_bg_smoke.png  its 8 factory smoke frames (16x48 each)
  32X/art/slz_bg.png   Star Light: stars, two city strips, buildings
                       (512x1048, "Star light bg source.png" as it is)
  32X/art/sbz3_bg.png  Scrap Brain act 3: brown pipe wall (768x512)
  32X/art/fz_bg.png    Final Zone: grey pipe wall (768x512)

The two pipe-wall sheets have the ripper's E/B/C/D labels (marking the
palette-cycled lights) drawn over the picture, at the same places on both.
They are found on the brown sheet (boxes of the sheet's own orange and
8x8 tile they cover is replaced by a tile from elsewhere in the picture that
matches it on every pixel outside the label.

usage: python3 32X/tools/sbz_slz_bg_prepare.py
"""
from PIL import Image

SRC = '32X/art/source/'
OUT = '32X/art/'


def save(im, name):
    im.save(OUT + name)
    print(name, im.size, len(im.getcolors(1 << 16)), 'colours')


sbz = Image.open(SRC + 'SBZ bg source.png').convert('RGB').crop((0, 264, 1280, 824))
save(sbz, 'sbz_bg.png')
# the factory smoke frames (top of the SBZ sheet: 8 frames of 16x48, 24
# pixels apart, frame 0 = no smoke)
sheet = Image.open(SRC + 'SBZ bg source.png').convert('RGB')
smoke = Image.new('RGB', (16 * 8, 48))
for k in range(8):
    smoke.paste(sheet.crop((556 + 24 * k, 24, 572 + 24 * k, 72)), (16 * k, 0))
save(smoke, 'sbz_bg_smoke.png')
save(Image.open(SRC + 'Star light bg source.png').convert('RGB'), 'slz_bg.png')

BOX = (24, 194, 792, 706)
brown_sheet = Image.open(SRC + 'SBZ act 3 bg source.png').convert('RGB')
grey_sheet = Image.open(SRC + 'Final zone bg source.png').convert('RGB')
LABELS = {brown_sheet.getpixel((5, 5)), (32, 177, 76)}   # the orange boxes and the green C boxes
brown = brown_sheet.crop(BOX)
grey = grey_sheet.crop(BOX)
W, H = brown.size

# label boxes: connected areas of the sheet's orange or green
bp = brown.load()
seen = set()
boxes = []
for y in range(H):
    for x in range(W):
        if bp[x, y] not in LABELS or (x, y) in seen:
            continue
        stack = [(x, y)]; seen.add((x, y))
        x0 = x1 = x; y0 = y1 = y
        while stack:
            a, b = stack.pop()
            x0, x1, y0, y1 = min(x0, a), max(x1, a), min(y0, b), max(y1, b)
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < W and 0 <= d < H and (c, d) not in seen and bp[c, d] == bp[a, b]:
                    seen.add((c, d)); stack.append((c, d))
        boxes.append((x0, y0, x1 + 1, y1 + 1))
# a label is a 16x16 or 16x8 box; smaller areas are the holes in its letter
inside = lambda a, b: a != b and b[0] <= a[0] and b[1] <= a[1] and a[2] <= b[2] and a[3] <= b[3]
boxes = [b for b in boxes if not any(inside(b, o) for o in boxes)]
# labels side by side or one above the other join up: split them again
split = []
for (x0, y0, x1, y1) in boxes:
    hs = 16 if (y1 - y0) % 16 == 0 else 8
    if (x1 - x0) % 16 or (y1 - y0) % hs:
        split.append((x0, y0, x1, y1)); continue
    for y in range(y0, y1, hs):
        for x in range(x0, x1, 16):
            split.append((x, y, x + 16, y + hs))
boxes = split
odd = [b for b in boxes if (b[2] - b[0], b[3] - b[1]) not in ((16, 16), (16, 8))]
if odd:
    raise SystemExit('label boxes of an unexpected size: %s' % odd)

# The legend ("Cycling Palette Blocks", top of each sheet): each letter's
# label, the tile it stands for, and the colours its lights cycle through.
LEGEND = {'E': 41, 'B': 65, 'C': 89, 'D': 113}     # top row; labels at x 332, tiles at x 356
LEGEND_H = {'E': 16, 'B': 16, 'C': 16, 'D': 8}
FLIPS = {'': lambda im: im, 'x': lambda im: im.transpose(Image.FLIP_LEFT_RIGHT),
         'y': lambda im: im.transpose(Image.FLIP_TOP_BOTTOM),
         'xy': lambda im: im.transpose(Image.ROTATE_180)}
templates = []
for k, y in LEGEND.items():
    lab = brown_sheet.crop((332, y, 348, y + LEGEND_H[k]))
    for f, fn in FLIPS.items():
        templates.append((k, f, list(fn(lab).get_flattened_data() if hasattr(lab, 'get_flattened_data') else fn(lab).getdata())))
placed = []
for (x0, y0, x1, y1) in boxes:
    cb = brown.crop((x0, y0, x1, y1)); cur = list(cb.get_flattened_data() if hasattr(cb, 'get_flattened_data') else cb.getdata())
    best = min(((sum(1 for u, v in zip(t, cur) if u != v), k, f) for k, f, t in templates if len(t) == len(cur)),
               default=None)
    if best is None:
        raise SystemExit('label box %s has no legend entry of its size' % ((x0, y0, x1, y1),))
    placed.append(((x0, y0), best[1], best[2], best[0]))
print('labels:', ', '.join('%s%s' % (k, ('/' + f) if f else '') for _, k, f, _ in placed),
      '(worst match: %d pixels)' % max(m for *_, m in placed))
for p_ in placed:
    if p_[3] > 12: print('  weak match:', p_)


def put_legend(sheet, im):
    for (x, y), k, f, _ in placed:
        t = sheet.crop((356, LEGEND[k], 372, LEGEND[k] + LEGEND_H[k]))
        im.paste(FLIPS[f](t), (x, y))


def cycles(sheet):
    """colours of the 4-step (E, D) and 2-step (E, B, C) light cycles"""
    px = sheet.load()
    return [[px[380 + 8 * i, 44] for i in range(4)], [px[380 + 16 * i, 52] for i in range(2)]]


import json
for sheet, im, name in ((brown_sheet, brown, 'sbz3_bg'), (grey_sheet, grey, 'fz_bg')):
    put_legend(sheet, im)
    save(im, name + '.png')
    json.dump({'cycles': [{'colours': cycles(sheet)[0], 'frames': 9}, {'colours': cycles(sheet)[1], 'frames': 7}]},
              open(OUT + name + '_cycles.json', 'w'))
