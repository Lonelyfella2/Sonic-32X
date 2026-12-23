#!/usr/bin/env python3
"""Cut sonic_ca22_sheet.png (Sonic seen from behind in the special stage,
CA22 versions: 8 running frames and 2 ball frames on a green checked
background) into the indexed frames ss_data.py reads:
sonic_run0-7.png and sonic_ball0-1.png, sharing one 16-colour palette with
colour 0 clear. Running frames keep their place in a common box, so the
bounce of the run cycle is kept."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BG = {(64, 192, 64), (0, 96, 0), (32, 128, 32)}

im = Image.open(os.path.join(HERE, "sonic_ca22_sheet.png")).convert("RGB")
W, H = im.size
px = im.load()
fg = [[px[x, y] not in BG and x > 0 for x in range(W)] for y in range(H)]

# frames are the runs of columns that hold any sprite pixel
cols = [any(fg[y][x] for y in range(H)) for x in range(W)]
runs, x = [], 0
while x < W:
    if cols[x]:
        s = x
        while x < W and cols[x]: x += 1
        runs.append((s, x))
    x += 1
assert len(runs) == 10, runs

colours = sorted({px[x, y] for y in range(H) for x in range(W) if fg[y][x]},
                 key=lambda c: sum(c))
assert len(colours) <= 15
palette = [0, 0, 0] + [v for c in colours for v in c]
palette += [0] * (768 - len(palette))

def rows(s, e):
    r = [y for y in range(H) if any(fg[y][x] for x in range(s, e))]
    return r[0], r[-1] + 1

def cut(name, s, e, top, bottom, width):
    pad = (width - (e - s)) // 2
    out = Image.new("P", (width, bottom - top), 0)
    out.putpalette(palette)
    o = out.load()
    for y in range(top, bottom):
        for x in range(s, e):
            if fg[y][x]:
                o[x - s + pad, y - top] = colours.index(px[x, y]) + 1
    out.save(os.path.join(HERE, "sonic_%s.png" % name))

run, ball = runs[:8], runs[8:]
top = min(rows(s, e)[0] for s, e in run); bot = max(rows(s, e)[1] for s, e in run)
rw = max(e - s for s, e in run)
for i, (s, e) in enumerate(run): cut("run%d" % i, s, e, top, bot, rw)
rh = bot - top
top = min(rows(s, e)[0] for s, e in ball); bot = max(rows(s, e)[1] for s, e in ball)
bw = max(e - s for s, e in ball)
for i, (s, e) in enumerate(ball): cut("ball%d" % i, s, e, top, bot, bw)
print("8 running frames %dx%d, 2 ball frames %dx%d, %d colours" % (rw, rh, bw, bot - top, len(colours)))
