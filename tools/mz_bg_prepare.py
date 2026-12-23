"""Turn the Marble Zone background art as supplied into the three PNGs the
32X background converter (32X/sh2/mars_bg_mz.py) reads.

usage: python3 mz_bg_prepare.py "<indoors sheet.png>" "<outdoors.png>" <out dir>

Indoors: the sheet holds the 5120x768 indoor wall (at 24,264), plus four
16x40 torch frames in its legend (at 580,50, 24 pixels apart). The wall has
65 empty torch spaces (14x38, filled with the sheet's border blue 62,96,145)
with a soft glow drawn round them. The glow is removed by copying the same
patch of wall from another place where the bricks, windows and pillars around
it match exactly; then torch frame 0 is put in each space (a torch covers the
space plus one pixel all round, always on the 8-pixel grid).

Writes <out dir>/mz_bg_outdoor.png, mz_bg_indoor.png, mz_bg_torches.png.
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

SLOT = (62, 96, 145)
IN_BOX = (24, 264, 5120, 768)
TORCH_AT, TORCH_STEP, TW, TH = (580, 50), 24, 16, 40

sheet_f, out_f, dst = sys.argv[1], sys.argv[2], sys.argv[3]
sheet = Image.open(sheet_f).convert('RGB')
x0, y0, W, H = IN_BOX
wall = np.array(sheet.crop((x0, y0, x0 + W, y0 + H))).astype(np.int32)
F = (wall[:, :, 0] << 16) | (wall[:, :, 1] << 8) | wall[:, :, 2]
torches = [sheet.crop((TORCH_AT[0] + k * TORCH_STEP, TORCH_AT[1],
                       TORCH_AT[0] + k * TORCH_STEP + TW, TORCH_AT[1] + TH)) for k in range(4)]

# --- the torch spaces ------------------------------------------------------
slot = (wall[:, :, 0] == SLOT[0]) & (wall[:, :, 1] == SLOT[1]) & (wall[:, :, 2] == SLOT[2])
rects = []
seen = np.zeros_like(slot)
for y, x in zip(*np.nonzero(slot)):
    if seen[y, x]:
        continue
    w = 0
    while x + w < W and slot[y, x + w]: w += 1
    h = 0
    while y + h < H and slot[y + h, x]: h += 1
    seen[y:y + h, x:x + w] = True
    rects.append((x, y, w, h))
assert all((x - 1) % 8 == 0 and (y - 1) % 8 == 0 and w + 2 == TW and h + 2 == TH for x, y, w, h in rects), rects
print('%d torch spaces' % len(rects))

# --- the glow: the area round a space that differs from the wall 48 and 96
#     pixels to either side (the brick pattern repeats every 48) in most spaces
R = 20
sh, sw = TH - 2 + 2 * R, TW - 2 + 2 * R
diff = np.zeros((sh, sw)); cnt = np.zeros((sh, sw))
for x, y, w, h in rects:
    for dy in range(sh):
        yy = y - R + dy
        if not 0 <= yy < H:
            continue
        xx = (np.arange(sw) + x - R) % W
        refs = np.stack([F[yy, (xx + s) % W] for s in (-48, 48, -96, 96)])
        same = (refs == refs[0]).sum(0) >= 3
        diff[dy] += same & (F[yy, xx] != refs[0])
        cnt[dy] += same
shape = binary_dilation(diff / np.maximum(cnt, 1) > 0.5, iterations=1)
shape[R:R + TH - 2, R:R + TW - 2] = True
band = binary_dilation(shape, iterations=3) & ~shape

# --- fill each glow from the best matching place (same wall round it) -----
P = 32
Fp = np.pad(F, ((P, P), (0, 0)), constant_values=-1)
allm = np.zeros(Fp.shape, bool)
for x, y, w, h in rects:
    for dy in range(sh):
        allm[y + P - R + dy, (np.nonzero(shape[dy])[0] + x - R) % W] = True
grown = binary_dilation(shape, iterations=1)
out = Fp.copy()
for x, y, w, h in rects:
    ya, xa = y + P - R, x - R
    here = Fp[ya:ya + sh][:, (np.arange(sw) + xa) % W]
    best = None
    for ddy in (0, -256, 256, -512, 512):
        if not (0 <= ya + ddy and ya + ddy + sh <= Fp.shape[0]):
            continue
        for ddx in range(-1024, 1025, 8):
            if ddx == 0 and ddy == 0:
                continue
            xs = (np.arange(sw) + xa + ddx) % W
            if (allm[ya + ddy:ya + ddy + sh][:, xs] & grown).any():
                continue
            src = Fp[ya + ddy:ya + ddy + sh][:, xs]
            if (src[shape] < 0).any():
                continue
            sc = ((src != here) & (src >= 0) & (here >= 0))[band].sum()
            if best is None or sc < best[0]:
                best = (sc, ddx, ddy)
    sc, ddx, ddy = best
    if sc:
        print('torch space at %d,%d: %d pixels round the glow differ from the patch used' % (x, y, sc))
    for dy in range(sh):
        for dx in np.nonzero(shape[dy])[0]:
            out[ya + dy, (xa + dx) % W] = Fp[ya + dy + ddy, (xa + dx + ddx) % W]
out = out[P:-P]
img = Image.fromarray(np.stack([(out >> 16) & 255, (out >> 8) & 255, out & 255], 2).astype(np.uint8))
for x, y, w, h in rects:
    img.paste(torches[0], (x - 1, y - 1))
img.save(dst + '/mz_bg_indoor.png')

strip = Image.new('RGB', (TW * 4, TH))
for k, t in enumerate(torches):
    strip.paste(t, (k * TW, 0))
strip.save(dst + '/mz_bg_torches.png')
Image.open(out_f).convert('RGB').save(dst + '/mz_bg_outdoor.png')
