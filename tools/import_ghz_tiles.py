"""Put a recoloured Green Hill foreground tile sheet into the game.

usage: python3 import_ghz_tiles.py <GHZ_fg_tiles.png> <GHZ_fg_tiles.txt> <ghz_ref.vram>

<GHZ_fg_tiles.png> is the sheet from 32X/tile-grids, coloured (RGB or indexed;
magenta 255,0,255 = transparent), <GHZ_fg_tiles.txt> its tile numbers, and
<ghz_ref.vram>/.ram/.cram a VRAM/RAM/CRAM dump taken in GHZ act 1 (used for the
original palette and to see which palette line each tile used).

Rewrites, in the repository root (run from there):
  artnem/8x8 - GHZ1.nem, artnem/8x8 - GHZ2.nem, artnem/GHZ Flower Stalk.nem,
  artunc/GHZ Waterfall.bin, artunc/GHZ Flower Large.bin, artunc/GHZ Flower Small.bin,
  map16/GHZ.eni, palette/Green Hill Zone.bin and palette/Ending.bin (line 3)
"""
import sys, os
from collections import Counter
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode, eni_decode, eni_encode

MAG = (252, 0, 252)
def q(c): return tuple(min(252, round(v / 36) * 36) for v in c[:3])
def c2rgb(c): return ((c & 0xE) * 18, ((c >> 4) & 0xE) * 18, ((c >> 8) & 0xE) * 18)
def rgb2c(r, g, b): return ((b // 36) << 9) | ((g // 36) << 5) | ((r // 36) << 1)
def sw(b): return bytes(b[i ^ 1] for i in range(len(b)))
def d2(a, b):
    # colour distance: brightness, plus hue changes counted three times over
    # (a slightly darker green is fine; green turning peach is not)
    dr, dg, db = (x - y for x, y in zip(a[:3], b[:3]))
    dy = 0.299 * dr + 0.587 * dg + 0.114 * db
    return dy * dy + 3 * ((dr - dy) ** 2 + (dg - dy) ** 2 + (db - dy) ** 2)

sheet, listf, ref = sys.argv[1], sys.argv[2], sys.argv[3]
base = os.path.splitext(ref)[0]
ram = sw(open(base + '.ram', 'rb').read())
cram = sw(open(base + '.cram', 'rb').read())
pal = [c2rgb(cram[i * 2] << 8 | cram[i * 2 + 1]) for i in range(64)]

tiles = [int(l, 16) for l in open(listf) if l.strip() and not l.startswith('#')]
im = Image.open(sheet).convert('RGB'); px = im.load()
newt = {}
for i, t in enumerate(tiles):
    ox, oy = (i % 16) * 8, (i // 16) * 8
    newt[t] = [q(px[ox + x, oy + y]) for y in range(8) for x in range(8)]

# Stray colours (a handful of pixels, usually left by soft brushes or
# resizing) that aren't in the palette already: snap them to the nearest
# colour the sheet uses a lot.
cnt = Counter(c for t in newt.values() for c in t if c != MAG)
have = set(pal[17:48])
common = [c for c, n in cnt.items() if n >= 16 or c in have]
stray = {c: min(common, key=lambda r: d2(c, r)) for c, n in cnt.items() if n < 16 and c not in have}
for c, r in stray.items():
    print('stray colour %s (%d pixels) becomes %s' % (c, cnt[c], r))
for t in newt: newt[t] = [stray.get(c, c) for c in newt[t]]

# --- original art, laid out by VRAM tile number --------------------------
FILES = [('artnem/8x8 - GHZ1.nem', 0x000), ('artnem/8x8 - GHZ2.nem', 0x1CD),
         ('artnem/GHZ Flower Stalk.nem', 0x358)]
ANIM = [('artunc/GHZ Waterfall.bin', 0x378, 8), ('artunc/GHZ Flower Large.bin', 0x35C, 16),
        ('artunc/GHZ Flower Small.bin', 0x36C, 12)]
art = {}
for f, v0 in FILES:
    a = nem_decode(open(f, 'rb').read())
    for k in range(len(a) // 32): art[v0 + k] = bytearray(a[k * 32:k * 32 + 32])
orig_art = {k: bytes(v) for k, v in art.items()}
def tpix(tile): return [(tile[y * 4 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for y in range(8) for x in range(8)]
def tpack(p):
    out = bytearray(32)
    for i, v in enumerate(p): out[i // 2] |= v << (4 if i % 2 == 0 else 0)
    return out
anim_tiles = {}
for f, v0, n in ANIM:
    for k in range(n): anim_tiles[v0 + k] = f

# --- blocks and the palette line each tile used ---------------------------
blocks = eni_decode(open('map16/GHZ.eni', 'rb').read())
orig_line = {}
for w in blocks: orig_line.setdefault(w & 0x7FF, Counter())[(w >> 13) & 3] += 1

# --- animated pieces: learn old colour -> new colour from the painted frame
vram = sw(open(base + '.vram', 'rb').read())
animmap = {}
for f, v0, n in ANIM:
    m = {}
    for k in range(n):
        t = v0 + k
        if t not in newt: continue
        line = orig_line[t].most_common(1)[0][0]
        old = tpix(vram[t * 32:t * 32 + 32])
        for o, nw in zip(old, newt[t]):
            m.setdefault(o, Counter())[nw] += 1
    animmap[f] = {o: c.most_common(1)[0][0] for o, c in m.items()}
    animmap[f][0] = MAG

# colours each piece/tile needs
need_sets = {}
for t in tiles:
    if t in anim_tiles: continue
    need_sets[('t', t)] = set(newt[t]) - {MAG}
for f, v0, n in ANIM:
    need_sets[('a', f)] = set(animmap[f].values()) - {MAG}

# --- palette ---------------------------------------------------------------
# Lines 1 and 2 stay as they are (objects share them, and line 2's colours
# 8-11 are the waterfall cycle). Line 3 is rebuilt: colours 7-9 stay for the
# purple rock object, 0 is transparent, and the other 12 are picked to fit
# the tiles that don't fit lines 1 or 2. A tile that fits no line exactly
# goes in the line where its colours change least.
# Objects that draw level tiles with a fixed palette line (the collapsing
# ledge and the floating platforms, both line 2): their tiles must stay on
# line 2, or the object shows them with the wrong colours (line 2's colours
# 8-11 are the flashing waterfall cycle).
# Level tiles copied into objects: find them again (any flip), and learn how
# the sheet changed line-2 colours, for object tiles that aren't on the sheet.
def flip(p, fi):
    xf, yf = fi >> 1, fi & 1
    return [p[(7 - y if yf else y) * 8 + (7 - x if xf else x)] for y in range(8) for x in range(8)]
lvl_index = {}
for k in tiles:
    if k in anim_tiles: continue
    pp = tpix(orig_art[k])
    for fi in range(4): lvl_index.setdefault(tuple(flip(pp, fi)), (k, fi))
cmap = {}
for t in tiles:
    if t in anim_tiles or orig_line.get(t, Counter()).most_common(1)[0][0] != 2: continue
    for o, nw in zip(tpix(orig_art[t]), newt[t]): cmap.setdefault(o, Counter())[nw] += 1
cmap = {o: c.most_common(1)[0][0] for o, c in cmap.items()}
cmap[0] = MAG

# A tile that is close to a sheet tile (most pixels the same, any flip) takes
# that tile's painted pixels where the two match, so details carry over.
sheet_pp = []
for k in tiles:
    if k in anim_tiles: continue
    pp0 = tpix(orig_art[k])
    for fi in range(4): sheet_pp.append((flip(pp0, fi), k, fi))
def transfer(pp):
    best = min(sheet_pp, key=lambda e: sum(a != b for a, b in zip(e[0], pp)))
    d = sum(a != b for a, b in zip(best[0], pp))
    nw = flip(newt[best[1]], best[2]) if d <= 40 else None
    return [nw[i] if nw is not None and best[0][i] == v else cmap.get(v, pal[32 + v]) for i, v in enumerate(pp)], d
import re as _re
OBJMAPS = ('_maps/Collapsing Ledge.asm', '_maps/Platforms (GHZ).asm')
PIECE = _re.compile(r'(spritePiece\s+[^,]+,\s*[^,]+,\s*(\d+),\s*(\d+),\s*(\$?[0-9A-Fa-f]+),\s*\d+,\s*\d+,\s*)(\d+)')
gpar = {}
def gfind(t):
    while gpar[t] != t: t = gpar[t]
    return t
pieces = []
for mf in OBJMAPS:
    for m in PIECE.finditer(open(mf).read()):
        w_, h_ = int(m.group(2)), int(m.group(3))
        t_ = int(m.group(4)[1:], 16) if m.group(4).startswith('$') else int(m.group(4))
        ts = list(range(t_, t_ + w_ * h_)); pieces.append(ts)
        for t in ts: gpar.setdefault(t, t)
        for t in ts[1:]: gpar[gfind(t)] = gfind(ts[0])
pinned = set(gpar)
# Tiles only the objects use aren't on the sheet: copy a matching sheet tile
# if there is one, otherwise swap colours the way the sheet did.
obj_only = Counter()
for t in sorted(pinned):
    if t in newt: continue
    pp = tpix(orig_art[t])
    hit = lvl_index.get(tuple(pp))
    if hit and any(pp):
        newt[t] = flip(newt[hit[0]], hit[1]); obj_only['copied'] += 1
    else:
        newt[t], d = transfer(pp); obj_only['near match' if d <= 40 else 'recoloured'] += 1
print('ledge/platform tiles not on the sheet:', dict(obj_only))
group_of = {t: gfind(t) for t in pinned}
# One entry per group of tiles that share a sprite piece (they must share a line).
for t in pinned:
    need_sets.pop(('t', t), None)
for t in pinned:
    g = ('g', group_of[t])
    need_sets.setdefault(g, set()).update(set(newt[t]) - {MAG})
L = {l: list(pal[l * 16:l * 16 + 16]) for l in range(4)}
hist = {}
for k, S in need_sets.items():
    if k[0] == 't':
        h = Counter(c for c in newt[k[1]] if c != MAG)
    elif k[0] == 'g':
        h = Counter(c for t in pinned if group_of[t] == k[1] for c in newt[t] if c != MAG)
    else:
        h = Counter({c: 16 for c in S})      # animated piece: weight its colours
    hist[k] = h
def cost(h, line):
    cols = line[1:]
    return sum(n * min(d2(c, r) for r in cols) for c, n in h.items())
# 6-9 and 11-15 are also used by the ending's animated flowers (artkos/Flowers
# at Ending.kos, VRAM $380, line 3); 6-11 by the purple rock object
# (artnem/GHZ Purple Rock.nem; its white top used 5, which is moved to the
# white in 6 below so 5 is free). Colours the new art also wants (11-14 are
# greens/browns) can still be used from there.
fixed3 = {i: L[3][i] for i in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15)}
ROCK = 'artnem/GHZ Purple Rock.nem'
rock = bytearray(nem_decode(open(ROCK, 'rb').read()))
if any((b >> 4) == 5 or (b & 15) == 5 for b in rock):
    rock = bytes(((6 if (b >> 4) == 5 else b >> 4) << 4) | (6 if (b & 15) == 5 else b & 15) for b in rock)
    open(ROCK, 'wb').write(nem_encode(rock))
free3 = [i for i in range(1, 16) if i not in fixed3]
exact12 = {k for k, S in need_sets.items() if (S <= set(L[1][1:]) and k[0] != 'g') or S <= set(L[2][1:])}
rest = [k for k in need_sets if k not in exact12]
cand = Counter()
for k in rest:
    for c, n in hist[k].items():
        if c not in fixed3.values(): cand[c] += n
pick = [c for c, _ in cand.most_common(len(free3))]
pick += [L[3][i] for i in free3 if L[3][i] not in pick][:len(free3) - len(pick)]
def build3(pick):
    l3 = list(L[3])
    for i, c in zip(free3, pick): l3[i] = c
    return l3
def total(pick):
    l3 = build3(pick)
    return sum(min(cost(hist[k], L[2]), cost(hist[k], l3), cost(hist[k], L[1]) if k[0] != 'g' else 1 << 60) for k in rest)
best = total(pick); improved = True
while improved:
    improved = False
    for si in range(len(pick)):
        for c in cand:
            if c in pick: continue
            trial = pick[:si] + [c] + pick[si + 1:]
            t = total(trial)
            if t < best:
                best, pick, improved = t, trial, True
# colours that were already in line 3 keep their old slots (objects may use them)
order = {}
for c in pick:
    if c in L[3] and L[3].index(c) in free3: order[L[3].index(c)] = c
left = [i for i in free3 if i not in order]
for c in pick:
    if c not in order.values(): order[left.pop(0)] = c
l3 = list(L[3])
for i, c in order.items(): l3[i] = c
L[3] = l3

# The purple rock's grass (its colours 10 and 11) is drawn in the sheet's
# grass highlight, #FCB46C, when line 3 has that colour.
ROCK_GRASS = (252, 180, 108)
if ROCK_GRASS in L[3][1:]:
    gi = L[3].index(ROCK_GRASS, 1)
    rk = bytearray(nem_decode(open(ROCK, 'rb').read()))
    sub = lambda v: gi if v in (10, 11) else v
    rk = bytes((sub(b >> 4) << 4) | sub(b & 15) for b in rk)
    open(ROCK, 'wb').write(nem_encode(rk))
    print('purple rock grass -> line 3 colour %d %s' % (gi, ROCK_GRASS))

line_of = {}
for k in need_sets:
    if k[0] == 'g':
        line_of[k] = 2 if k in exact12 else min((2, 3), key=lambda l: cost(hist[k], L[l]))
    elif k in exact12:
        line_of[k] = next(l for l in ([l for l, _ in orig_line.get(k[1], Counter()).most_common()] if k[0] == 't' else []) + [2, 1]
                          if l in (1, 2) and need_sets[k] <= set(L[l][1:]))
    else:
        line_of[k] = min((1, 2, 3), key=lambda l: cost(hist[k], L[l]))

for t in pinned: line_of[('t', t)] = line_of[('g', group_of[t])]
changed = Counter()
cur_pinned = [False]
changed_pinned = Counter()
def to_index(c, l):
    if c == MAG: return 0
    if c in L[l][1:]: return L[l].index(c, 1)
    r = min(L[l][1:], key=lambda x: d2(c, x))
    changed[(c, r)] += 1
    if cur_pinned[0]: changed_pinned[(c, r)] += 1
    return L[l].index(r, 1)

for t in tiles:
    if t in anim_tiles or t in pinned: continue
    l = line_of[('t', t)]
    cur_pinned[0] = t in pinned
    art[t] = tpack([to_index(c, l) for c in newt[t]])
for t in pinned:
    l = line_of[('t', t)]
    cur_pinned[0] = True
    art[t] = tpack([to_index(c, l) for c in newt[t]])
cur_pinned[0] = False
for f, v0, n in ANIM:
    l = line_of[('a', f)]
    data = bytearray(open(f, 'rb').read())
    out = bytearray()
    for k in range(len(data) // 32):
        out += tpack([to_index(animmap[f].get(p, MAG), l) for p in tpix(data[k * 32:k * 32 + 32])])
    open(f, 'wb').write(out)
    for k in range(n): line_of[('t', v0 + k)] = l

# --- blocks: point every foreground tile at its new palette line -----------
tl = {k[1]: l for k, l in line_of.items() if k[0] == 't'}
blocks = [(w & ~0x6000) | (tl[w & 0x7FF] << 13) if (w & 0x7FF) in tl else w for w in blocks]
open('map16/GHZ.eni', 'wb').write(eni_encode(blocks))

for f, v0 in FILES:
    n = len(nem_decode(open(f, 'rb').read())) // 32
    open(f, 'wb').write(nem_encode(b''.join(bytes(art[v0 + k]) for k in range(n))))

pf = bytearray(open('palette/Green Hill Zone.bin', 'rb').read())
for i, c in enumerate(L[3]):
    pf[64 + i * 2:66 + i * 2] = rgb2c(*c).to_bytes(2, 'big')
open('palette/Green Hill Zone.bin', 'wb').write(pf)
# the ending sequence uses Green Hill's art and blocks with its own palette
# (64 colours, lines 0-3): give it the same line 3
pe = bytearray(open('palette/Ending.bin', 'rb').read())
for i, c in enumerate(L[3]):
    pe[96 + i * 2:98 + i * 2] = rgb2c(*c).to_bytes(2, 'big')
open('palette/Ending.bin', 'wb').write(pe)
print('pixels changed to the nearest colour in their line:')
for (c, r), n in changed.most_common(): print('  %s -> %s: %d' % (c, r, n))
print('of those, in tiles the ledge/platform objects use:')
for (c, r), n in changed_pinned.most_common(): print('  %s -> %s: %d' % (c, r, n))
print('lines used:', Counter(line_of.values()))
print('line 3:', L[3])

# --- the ledge and platform objects: each sprite piece names its palette line
#     (the objects draw with line 2; piece palette 1 makes it line 3) -------
for mf in OBJMAPS:
    src = open(mf).read()
    def fix(m):
        t_ = int(m.group(4)[1:], 16) if m.group(4).startswith('$') else int(m.group(4))
        return m.group(1) + str(line_of[('t', t_)] - 2)
    open(mf, 'w').write(PIECE.sub(fix, src))
print('ledge/platform groups:', Counter(line_of[('g', g)] for g in set(group_of.values())))

# --- wall objects (edge walls, breakable wall): separate art made from level
#     tiles. Each tile that is a copy of a level tile takes that tile's new
#     pixels; the rest have their colours swapped the way the sheet swapped
#     them. They stay on line 2 (the breakable wall's pieces are shared with SLZ).
# The edge walls are only in GHZ: each 2x2 piece picks line 2 or 3 (written
# into _maps/GHZ Edge Walls.asm). The breakable wall draws with line 3 in GHZ
# (_incObj/3C Smashable Wall.asm; its mappings are shared with SLZ).
for f, mf in (('artnem/GHZ Edge Wall.nem', '_maps/GHZ Edge Walls.asm'), ('artnem/GHZ Breakable Wall.nem', None)):
    a = nem_decode(open(f, 'rb').read()); nm = 0; newp = []
    for k in range(len(a) // 32):
        pp = tpix(a[k * 32:k * 32 + 32])
        hit = lvl_index.get(tuple(pp)) if any(pp) else None
        if hit and hit[0] in newt:
            nwp = flip(newt[hit[0]], hit[1]); nm += 1
        else:
            nwp, d = transfer(pp)
        # The edge walls stand in front of the plain checker wall (tile $54,
        # flipped to make the 16px squares), but were drawn as the lit,
        # offset checker of a wall's side face. Draw their checker parts
        # (colours 4 and 6) as the wall behind them instead, so they line up
        # with it; grass, shadow and the yellow edge highlight are kept.
        if mf and k >= 4 and 0x54 in newt:
            base = flip(newt[0x54], (0, 2, 2, 0)[k % 4])
            nwp = [base[i] if v in (4, 6) else nwp[i] for i, v in enumerate(pp)]
        newp.append(nwp)
    lines = {}
    for g in range(0, len(newp), 4):
        h = Counter(c for t in newp[g:g + 4] for c in t if c != MAG)
        lines[g] = min((2, 3), key=lambda l: cost(h, L[l])) if mf else 3
    out = bytearray()
    for k, nwp in enumerate(newp):
        out += tpack([to_index(c, lines[k - k % 4]) for c in nwp])
    open(f, 'wb').write(nem_encode(bytes(out)))
    if mf:
        src = open(mf).read()
        def fixe(m):
            t_ = int(m.group(4)[1:], 16) if m.group(4).startswith('$') else int(m.group(4))
            return m.group(1) + str(lines[t_ - t_ % 4] - 2)
        open(mf, 'w').write(PIECE.sub(fixe, src))
    print('%s: %d of %d tiles copied from the sheet, the rest matched by likeness; lines %s' % (f, nm, len(a) // 32, lines))
