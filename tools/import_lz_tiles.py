"""Put a recoloured Labyrinth Zone foreground tile sheet into the game.

usage: python3 import_lz_tiles.py <LZ_fg_tiles.png> <LZ_fg_tiles.txt>

Labyrinth Zone's own objects (blocks, doors, cork, pole, rising platform,
gargoyle, switch...) are drawn with the level's palette line 2, so instead
of picking new colours freely this keeps every tile's line and colour
numbers and changes the colours themselves: each colour slot takes the
colour the sheet mostly painted its pixels with (so the objects follow the
level, e.g. the yellow blocks). A pixel painted with another colour moves to
the slot of its line that has that colour (or the nearest one; listed).
The waterfall (line 2 colours 11-14) and conveyor belt (line 3 colours
11-13) slots are colour-cycled and are left alone.

Underwater (palette/Labyrinth Zone Underwater.bin): a slot that changed
colour gets a new underwater colour. Yellow/orange slots (the blocks, their
shadows and highlights; changed or not) become shades of blue, darkest to lightest in the
same order as the new colours; other changed slots get a blue-green tint.
Scrap Brain act 3 uses the same tiles: its palettes (palette/SBZ Act 3.bin
and SBZ Act 3 Underwater.bin) get desaturated versions of the new colours
in the changed slots.

The waterfall/splash cycle colours become blues (palette/Cycle - LZ
Waterfall.bin and line 2 colours 11-14).

The water surface gets its own dark blues (line 3 colours 2-4; its art,
artnem/LZ Water Surface.nem, is remapped to them).

Rewrites artnem/8x8 - LZ.nem, artnem/LZ Water Surface.nem, those four
palettes and the waterfall cycle. Run from the
repository root, after `git checkout` of them (it reads the original
colours from them).
"""
import sys, os
from collections import Counter, defaultdict
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode, eni_decode

def q(c):
    if tuple(c[:3]) in ((255, 0, 255), (252, 0, 252)): return None
    return tuple(min(252, round(v / 36) * 36) for v in c[:3])
def c2rgb(c): return ((c & 0xE) * 18, ((c >> 4) & 0xE) * 18, ((c >> 8) & 0xE) * 18)
def rgb2c(r, g, b): return ((b // 36) << 9) | ((g // 36) << 5) | ((r // 36) << 1)
def d2(a, b):
    dr, dg, db = (x - y for x, y in zip(a, b))
    dy = 0.299 * dr + 0.587 * dg + 0.114 * db
    return dy * dy + 3 * ((dr - dy) ** 2 + (dg - dy) ** 2 + (db - dy) ** 2)
def luma(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
def snap(v): return max(0, min(252, int(round(v / 36)) * 36))
def tpix(t): return [(t[k // 2] >> (4 if k % 2 == 0 else 0)) & 15 for k in range(64)]
def tpack(p):
    out = bytearray(32)
    for i, v in enumerate(p): out[i // 2] |= v << (4 if i % 2 == 0 else 0)
    return out

NEM, ENI = 'artnem/8x8 - LZ.nem', 'map16/LZ.eni'
PALS = {  # file: line number of the file's first line
    'palette/Labyrinth Zone.bin': 1, 'palette/Labyrinth Zone Underwater.bin': 0,
    'palette/SBZ Act 3.bin': 1, 'palette/SBZ Act 3 Underwater.bin': 0}
CYC = {2: {11, 12, 13, 14}, 3: {11, 12, 13}}
def read_pal(f):
    d = open(f, 'rb').read(); first = PALS[f]
    return {first + l: [c2rgb(d[(l * 16 + i) * 2] << 8 | d[(l * 16 + i) * 2 + 1]) for i in range(16)] for l in range(len(d) // 32)}
def write_pal(f, P):
    d = bytearray(open(f, 'rb').read()); first = PALS[f]
    for l, cols in P.items():
        for i, c in enumerate(cols): d[((l - first) * 16 + i) * 2:((l - first) * 16 + i) * 2 + 2] = rgb2c(*c).to_bytes(2, 'big')
    open(f, 'wb').write(d)
N, W, S, SW = (read_pal(f) for f in PALS)

sheet, listf = sys.argv[1], sys.argv[2]
tiles = [int(l, 16) for l in open(listf) if l.strip() and not l.startswith('#')]
im = Image.open(sheet).convert('RGB'); px = im.load()
a = nem_decode(open(NEM, 'rb').read()); ntiles = len(a) // 32
art = [bytearray(a[k * 32:k * 32 + 32]) for k in range(ntiles)]
line = {}
for w in eni_decode(open(ENI, 'rb').read()):
    line.setdefault(w & 0x7FF, Counter())[(w >> 13) & 3] += 1
line = {t: c.most_common(1)[0][0] for t, c in line.items()}

# Line 3 colour 15 stays white: the water surface's highlights use it.
LOCK = {(3, 15)}
# Line 3 colours 1 and 14 were only used by the Mega Drive background (now
# on the 32X layer), so a colour the sheet needs that its line lacks goes
# there before falling back to the nearest colour.
SPARE = {2: [], 3: [14, 1]}
newt = {}
votes = defaultdict(Counter)
for i, t in enumerate(tiles):
    if t >= ntiles or line.get(t) not in (2, 3): continue
    newt[t] = [q(px[(i % 16) * 8 + k % 8, (i // 16) * 8 + k // 8]) for k in range(64)]
    for p, c in zip(tpix(art[t]), newt[t]):
        if p and c is not None and p not in CYC[line[t]] and (line[t], p) not in LOCK: votes[(line[t], p)][c] += 1

changed = []
for (l, p), v in sorted(votes.items()):
    c = v.most_common(1)[0][0]
    if c != N[l][p]:
        print('line %d colour %2d: %s -> %s' % (l, p, N[l][p], c))
        changed.append((l, p, N[l][p])); N[l][p] = c

moved = Counter()
for t, cols in newt.items():
    l = line[t]; old = tpix(art[t]); out = []
    for p, c in zip(old, cols):
        if p == 0 or p in CYC[l] or c is None or N[l][p] == c:
            out.append(p); continue
        slots = [i for i in range(1, 16) if i not in CYC[l]]
        i = next((i for i in slots if N[l][i] == c), None)
        if i is None and SPARE[l]:
            i = SPARE[l].pop(0); print('line %d colour %2d: spare slot now %s' % (l, i, c))
            changed.append((l, i, N[l][i])); N[l][i] = c
        if i is None:
            i = min(slots, key=lambda i: d2(c, N[l][i])); moved[(c, N[l][i], l)] += 1
        out.append(i)
    art[t] = tpack(out)
open(NEM, 'wb').write(nem_encode(b''.join(bytes(x) for x in art)))
for (c, r, l), n in moved.most_common(): print('  %s -> %s (line %d): %d pixels' % (c, r, l, n))

# underwater: yellow/orange slots -> blue ramp, other changed slots -> a tint
def is_yellow(c):
    r, g, b = c
    return r >= 108 and b < r * 0.6 and g >= r * 0.3
BLUES = [(0, 0, 72), (0, 0, 108), (0, 36, 144), (0, 72, 180), (36, 108, 216), (72, 144, 252), (108, 180, 252), (144, 216, 252), (180, 252, 252)]
yel = sorted([(l, p) for l in (2,) for p in range(1, 16) if p not in CYC[l] and is_yellow(N[l][p])], key=lambda k: luma(N[k[0]][k[1]]))
for k, (l, p) in enumerate(yel):
    j = round(k * (len(BLUES) - 2) / max(1, len(yel) - 1)) + 1     # skip the darkest blue
    W[l][p] = BLUES[j]
    print('underwater line %d colour %2d: %s (was %s)' % (l, p, W[l][p], N[l][p]))
for l, p, _ in changed:
    if (l, p) in yel: continue
    if is_yellow(N[l][p]):  # a yellow in line 3: same blue as the nearest line 2 yellow
        q2 = min(yel, key=lambda k: d2(N[k[0]][k[1]], N[l][p]))
        W[l][p] = W[q2[0]][q2[1]]
        print('underwater line %d colour %2d: %s (as line 2 colour %d)' % (l, p, W[l][p], q2[1]))
        continue
    r, g, b = N[l][p]
    W[l][p] = (snap(r * 0.4), snap(g * 0.75 + 20), snap(b * 0.75 + 30))
    print('underwater line %d colour %2d: %s (tint)' % (l, p, W[l][p]))
# Scrap Brain act 3: desaturated new colours (and underwater ones)
def desat(c, k=0.35):
    y = luma(c)
    return tuple(snap(y + (v - y) * k) for v in c)
for l, p in set((l, p) for l, p, _ in changed) | set(yel):
    S[l][p] = desat(N[l][p]); SW[l][p] = desat(W[l][p])
# Waterfalls and splashes (line 2 colours 11-14, cycled by PalCycle_LZ in
# both palettes from palette/Cycle - LZ Waterfall.bin): blue instead of
# the original's sea green, lightest stays lightest.
WATERFALL = {(0, 144, 108): (0, 108, 180), (36, 180, 144): (36, 144, 216),
             (72, 216, 180): (72, 180, 252), (108, 252, 216): (144, 216, 252)}
CYCF = 'palette/Cycle - LZ Waterfall.bin'
cd = bytearray(open(CYCF, 'rb').read())
for i in range(0, len(cd), 2):
    c = c2rgb(cd[i] << 8 | cd[i + 1])
    cd[i:i + 2] = rgb2c(*WATERFALL.get(c, c)).to_bytes(2, 'big')
open(CYCF, 'wb').write(cd)
for P in (N, W):
    for i in range(11, 15): P[2][i] = WATERFALL.get(P[2][i], P[2][i])
print('waterfall colours:', N[2][11:15])
# Water surface (object 1B, artnem/LZ Water Surface.nem): its greens were
# shared with the plant tufts, so it now draws with line 3 (see
# _incObj/1B Water Surface.asm) and its own dark blues in line 3 colours
# 2-4, which only the background tiles used (the background is on the 32X
# layer in LZ and SBZ 3). White stays white (15 in both lines).
SURF = 'artnem/LZ Water Surface.nem'
SURF_MAP = {8: 2, 9: 3, 10: 4}
SURF_BLUE = {2: (36, 72, 180), 3: (0, 36, 144), 4: (0, 0, 108)}
sa = bytearray(nem_decode(open(SURF, 'rb').read()))
if any(((b >> 4) in (2, 3, 4)) or ((b & 15) in (2, 3, 4)) for b in sa):
    sys.exit(SURF + ' already remapped: git checkout it first')
for i, b in enumerate(sa):
    hi, lo = b >> 4, b & 15
    sa[i] = SURF_MAP.get(hi, hi) << 4 | SURF_MAP.get(lo, lo)
open(SURF, 'wb').write(nem_encode(bytes(sa)))
for i, c in SURF_BLUE.items():
    N[3][i] = c; W[3][i] = c; S[3][i] = desat(c, 0.5); SW[3][i] = desat(c, 0.5)
print('water surface colours (line 3, 2-4):', [N[3][i] for i in (2, 3, 4)])
# Backdrop (line 0 colour 0) stays black underwater too: the original's dark
# green made the border around the 32X layer change colour at the water line.
W[0][0] = (0, 0, 0)
# Sonic and the HUD keep their normal colours underwater: line 0 is Sonic's
# palette (palette/Sonic.bin), and the lives counter's name and number use
# line 1 colours 6-8 and 12-14 (those stay normal too, so rings keep gold).
_sp = open('palette/Sonic.bin', 'rb').read()
SONIC = [c2rgb(_sp[i * 2] << 8 | _sp[i * 2 + 1]) for i in range(16)]
HUD1 = (6, 7, 8, 12, 13, 14)
W[0] = list(SONIC); SW[0] = list(SONIC)
for i in HUD1:
    W[1][i] = N[1][i]; SW[1][i] = S[1][i]
for f, P in zip(PALS, (N, W, S, SW)):
    write_pal(f, {l: P[l] for l in ((0, 1, 2, 3) if PALS[f] == 0 else (2, 3))})
print('slots changed:', len(changed))
