"""Put a recoloured Marble Zone foreground tile sheet into the game.

usage: python3 import_mz_tiles.py <MZ_fg_tiles.png> <MZ_fg_tiles.txt>

<MZ_fg_tiles.png> is the sheet from 32X/tile-grids, coloured (RGB or indexed;
magenta 255,0,255 = transparent) and <MZ_fg_tiles.txt> its tile numbers.
Lines 1 and 2 of the palette (palette/Marble Zone.bin) stay as they are:
line 1 is the object line, and line 2's colours are used by the green
blocks, glass pillar, button and swinging platform. Line 3 keeps the lava's
colours (2 and 4-7, also used by the animated lava tiles) and its other ten
colours are picked to fit the sheet. Each tile goes in the line that holds
its colours; any colour a line lacks becomes the nearest one it has (listed
at the end).

Rewrites, in the repository root (run from there):
  palette/Marble Zone.bin (line 3), artnem/8x8 - MZ.nem, map16/MZ.eni (palette line of each block tile),
  _maps/MZ Bricks.asm and _maps/MZ Large Grassy Platforms.asm (piece palette)
The animated lava tiles ($2D2-$2E9) come from artunc/MZ Lava.bin and
artunc/MZ Lava Surface.bin; if the sheet changes their colours, those files
are recoloured the same way (old colour -> new colour, learnt from the sheet).
"""
import sys, os, re
from collections import Counter
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode, eni_decode, eni_encode

# Transparent: exactly 255,0,255 or 252,0,252 on the sheet. Any other pixel
# is opaque, so an opaque bright magenta can be painted as e.g. 250,0,250.
MAG = (-1, -1, -1)
def q(c):
    if tuple(c[:3]) in ((255, 0, 255), (252, 0, 252)): return MAG
    return tuple(min(252, round(v / 36) * 36) for v in c[:3])
def c2rgb(c): return ((c & 0xE) * 18, ((c >> 4) & 0xE) * 18, ((c >> 8) & 0xE) * 18)
def d2(a, b):
    dr, dg, db = (x - y for x, y in zip(a[:3], b[:3]))
    dy = 0.299 * dr + 0.587 * dg + 0.114 * db
    return dy * dy + 3 * ((dr - dy) ** 2 + (dg - dy) ** 2 + (db - dy) ** 2)
def tpix(tile): return [(tile[y * 4 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for y in range(8) for x in range(8)]
def tpack(p):
    out = bytearray(32)
    for i, v in enumerate(p): out[i // 2] |= v << (4 if i % 2 == 0 else 0)
    return out

sheet, listf = sys.argv[1], sys.argv[2]
pf = open('palette/Marble Zone.bin', 'rb').read()
L = {1 + l: [c2rgb(pf[(l * 16 + i) * 2] << 8 | pf[(l * 16 + i) * 2 + 1]) for i in range(16)] for l in range(3)}
OLDL = {l: c[:] for l, c in L.items()}

tiles = [int(l, 16) for l in open(listf) if l.strip() and not l.startswith('#')]
im = Image.open(sheet).convert('RGB'); px = im.load()
newt = {}
# an older, shorter sheet (without the platform tiles added at the bottom)
# still works: tiles past its end keep their colours
tiles = tiles[:(im.size[1] // 8) * 16]
for i, t in enumerate(tiles):
    ox, oy = (i % 16) * 8, (i // 16) * 8
    newt[t] = [q(px[ox + x, oy + y]) for y in range(8) for x in range(8)]

# stray colours (a few pixels, not in the palette): nearest common colour
cnt = Counter(c for t in newt.values() for c in t if c != MAG)
have = set(c for l in L.values() for c in l[1:])
common = [c for c, n in cnt.items() if n >= 16 or c in have]
stray = {c: min(common, key=lambda r: d2(c, r)) for c, n in cnt.items() if n < 16 and c not in have}
for c, r in stray.items(): print('stray colour %s (%d pixels) becomes %s' % (c, cnt[c], r))
for t in newt: newt[t] = [stray.get(c, c) for c in newt[t]]

NEM = 'artnem/8x8 - MZ.nem'
a = nem_decode(open(NEM, 'rb').read()); ntiles = len(a) // 32
art = {k: bytearray(a[k * 32:k * 32 + 32]) for k in range(ntiles)}
blocks = eni_decode(open('map16/MZ.eni', 'rb').read())
orig_line = {}
for w in blocks: orig_line.setdefault(w & 0x7FF, Counter())[(w >> 13) & 3] += 1

# how far a tile's colours move if it's drawn with this line (pixels times
# colour distance, so near-black for black costs little, a hue change a lot)
_dc = {}
def near(c, line):
    k = (c, tuple(line))
    if k not in _dc: _dc[k] = min(d2(c, x) for x in line[1:]) ** 0.5
    return _dc[k]
# The grass highlight (#B4FC90) must survive on every grass tile, so losing
# it costs much more than losing other colours.
KEEP = {(180, 252, 144): 6}
def cost(h, line):
    return sum(n * KEEP.get(c, 1) * (0 if c in line[1:] else 8 + near(c, line)) for c, n in h.items())
def hist(ts): return Counter(c for t in ts for c in newt[t] if c != MAG)
def best(ts, choices):
    h = hist(ts)
    ol = Counter(l for t in ts for l in orig_line.get(t, Counter()).elements())
    return min(choices, key=lambda l: (cost(h, L[l]), -ol[l]))

# --- animated lava ($2D2-$2E9) ---------------------------------------------
# The sheet shows one moment of the animation. Lava keeps palette line 3's
# lava colours (2 = white, 4-7 = reds, orange, yellow), so a painted pixel
# takes the nearest of those.
#  * Surface (artunc/MZ Lava Surface.bin): 3 frames of 8 tiles, copied to
#    VRAM as they are. The frame on the sheet takes the painted pixels; the
#    other two take the same change wherever they have the same old colour.
#  * Magma (artunc/MZ Lava.bin): 3 frames, each a 32x32 picture stored as
#    rows (16 bytes a row), which the game copies to VRAM as 4 columns of
#    4 tiles, each row slid sideways by a wobble. Each sheet row is matched to
#    its source row and slide, so painted pixels go back to the right place
#    in that frame. Yellow turned white (highlights) in the other two frames
#    follows a rule instead: the middle of each long yellow streak (9+ pixels,
#    2 left yellow at each end).
ANIM = [('artunc/MZ Lava.bin', 0x2D2, 16), ('artunc/MZ Lava Surface.bin', 0x2E2, 8)]
anim_tiles = {}
for f, v0, n in ANIM:
    for k in range(n): anim_tiles[v0 + k] = (f, v0, k)
oim = Image.open(os.path.join(os.path.dirname(listf), 'MZ_fg_tiles.png')).convert('RGB'); opx = oim.load()
oldt = {t: [q(opx[(i % 16) * 8 + p % 8, (i // 16) * 8 + p // 8]) for p in range(64)] for i, t in enumerate(tiles)}
LAVA = [2, 4, 5, 6, 7]
def lava_index(c):
    if c == MAG: return 0
    return min(LAVA, key=lambda i: d2(c, L[3][i]))
YEL, WHT = 7, 2

f = 'artunc/MZ Lava Surface.bin'
data = bytearray(open(f, 'rb').read()); nfr = len(data) // 256
fr = [[tpix(data[(k * 8 + j) * 32:(k * 8 + j) * 32 + 32]) for j in range(8)] for k in range(nfr)]
shown = next((k for k in range(nfr) if all([MAG if v == 0 else L[3][v] for v in fr[k][j]] == oldt[0x2E2 + j] for j in range(8))), None)
if shown is not None and any(newt[0x2E2 + j] != oldt[0x2E2 + j] for j in range(8)):
    for j in range(8):
        for p in range(64):
            if newt[0x2E2 + j][p] == oldt[0x2E2 + j][p]: continue
            ov, nv = fr[shown][j][p], lava_index(newt[0x2E2 + j][p])
            for k in range(nfr):
                if k == shown or fr[k][j][p] == ov: fr[k][j][p] = nv
    open(f, 'wb').write(b''.join(bytes(tpack(t)) for k in fr for t in k))
    print('%s: frame %d painted, others follow' % (f, shown))

f = 'artunc/MZ Lava.bin'
data = bytearray(open(f, 'rb').read()); nfr = len(data) // 0x200
def rows(k): return [[(data[k * 0x200 + r * 16 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for x in range(32)] for r in range(32)]
F = [rows(k) for k in range(nfr)]
def strip(tt, c, r): return tt[0x2D2 + c * 4 + r // 8][(r % 8) * 8:(r % 8) * 8 + 8]
def slides(k, c, r):
    row = [MAG if v == 0 else L[3][v] for v in F[k][r]]
    return [s_ for s_ in range(32) if [row[(s_ + i) % 32] for i in range(8)] == strip(oldt, c, r)]
shown = next((k for k in range(nfr) if all(slides(k, c, r) for c in range(4) for r in range(32))), None)
if shown is not None and any(newt[0x2D2 + k] != oldt[0x2D2 + k] for k in range(16)):
    hl = set()
    for c in range(4):
        for r in range(32):
            sl = slides(shown, c, r)[0]
            for i in range(8):
                o_, n_ = strip(oldt, c, r)[i], strip(newt, c, r)[i]
                if o_ != n_:
                    x = (sl + i) % 32
                    F[shown][r][x] = lava_index(n_)
                    if F[shown][r][x] == WHT: hl.add(1)
    if hl:
        for k in range(nfr):
            if k == shown: continue
            for r in range(32):
                row = F[k][r]; st = next((i for i in range(32) if row[i] != YEL), None)
                if st is None: continue
                run = []
                for x in [(st + i) % 32 for i in range(32)] + [None]:
                    if x is not None and row[x] == YEL: run.append(x)
                    else:
                        if len(run) >= 9:
                            for x_ in run[2:-2]: row[x_] = WHT
                        run = []
    out = bytearray()
    for k in range(nfr):
        for r in range(32):
            for x in range(0, 32, 2): out.append(F[k][r][x] << 4 | F[k][r][x + 1])
    open(f, 'wb').write(out)
    print('%s: frame %d painted, highlights added to the others' % (f, shown))

# --- free palette slots: line 3 keeps the lava colours (2, 4-7); line 2
#     keeps what the objects use (1-12, 15), so 13 and 14 are free. The
#     free slots are filled with the colours that leave the fewest pixels
#     changed (local search, started from the old colours and from a line 3
#     made of the colours that tiles most often use with line 1's). ---------
FREE = [(3, i) for i in [1, 3] + list(range(8, 16))] + [(2, 13), (2, 14)]
# optional pins on the command line, e.g. 2:13=72,180,0 keeps that colour in
# that free slot (so grass next to line 2 bricks isn't drawn in another green)
FORCE = {}
for a_ in sys.argv[3:]:
    if a_.startswith('k:'):
        # k:72,0,144=4 makes losing that colour cost 4 times as much
        cc, ww = a_[2:].split('=')
        KEEP[tuple(map(int, cc.split(',')))] = float(ww)
        continue
    if a_.startswith('t:'):
        # t:011=3 puts tile $011 (and the object piece it is part of) in line 3
        tt, ll = a_[2:].split('=')
        FORCE[int(tt, 16)] = int(ll)
        continue
    li, col = a_.split('=')
    l_, i_ = map(int, li.split(':'))
    L[l_][i_] = tuple(map(int, col.split(',')))
    FREE.remove((l_, i_))
sheet_tiles = [t for t in tiles if t not in anim_tiles and t < ntiles]
hists = {t: hist([t]) for t in sheet_tiles}
grp_lines = {}
def apply(cols):
    for (l, i), c in zip(FREE, cols): L[l][i] = c
def total(cols):
    apply(cols)
    return sum(min(cost(hists[t], L[l]) for l in (1, 2, 3)) for t in sheet_tiles)
cand = list(dict.fromkeys(c for c, n in cnt.most_common() if c != MAG))
def search(start):
    cur = total(start); pick = start[:]; better = True
    while better:
        better = False
        for i in range(len(pick)):
            for c in cand:
                if c in pick: continue
                tr = pick[:i] + [c] + pick[i + 1:]
                v = total(tr)
                if v < cur - 1e-9: cur, pick, better = v, tr, True
    return cur, pick
old = [L[l][i] for l, i in FREE]
# seed: colours of tiles that mix line 1 with line 2/3 (and fit no line)
mix = Counter()
for t in sheet_tiles:
    h = hists[t]
    if not any(set(h) <= set(L[l][1:]) for l in (1, 2, 3)):
        for c in h: mix[c] += h[c]
seed = [c for c, n in mix.most_common() if c not in (L[3][2], L[3][4], L[3][5], L[3][6], L[3][7])][:10]
seed += [c for c in old[len(seed):10] if c not in seed][:10 - len(seed)]
seed += old[10:]
res = min(search(old), search(seed))
print('pixels off (weighted):', round(res[0]))
apply(res[1])
def rgb2c(r, g, b): return ((b // 36) << 9) | ((g // 36) << 5) | ((r // 36) << 1)
pfo = bytearray(pf)
for l in (2, 3):
    for i, c in enumerate(L[l]): pfo[(l - 1) * 32 + i * 2:(l - 1) * 32 + i * 2 + 2] = rgb2c(*c).to_bytes(2, 'big')
open('palette/Marble Zone.bin', 'wb').write(pfo)
print('line 2:', L[2]); print('line 3:', L[3])

# --- objects that draw level tiles (bricks, grassy platforms: line 2, or 3
#     with piece palette 1): tiles of one piece share a line ----------------
PIECE = re.compile(r'(spritePiece\s+[^,]+,\s*[^,]+,\s*(\d+),\s*(\d+),\s*(\$?[0-9A-Fa-f]+),\s*\d+,\s*\d+,\s*)(\d+)')
OBJMAPS = ['_maps/MZ Bricks.asm', '_maps/MZ Large Grassy Platforms.asm']
def num(s): return int(s[1:], 16) if s.startswith('$') else int(s)
par = {}
def find(t):
    while par[t] != t: t = par[t]
    return t
for mf in OBJMAPS:
    for m in PIECE.finditer(open(mf).read()):
        w, h, t0 = int(m.group(2)), int(m.group(3)), num(m.group(4))
        ts = [t0 + k for k in range(w * h)]
        for t in ts: par.setdefault(t, t)
        for t in ts[1:]: par[find(t)] = find(ts[0])
groups = {}
for t in par: groups.setdefault(find(t), []).append(t)
# Tiles that aren't on the sheet (the background, and object-only tiles)
# keep their old colours: they are re-indexed into whichever line now holds
# those colours best.
offsheet = set()
for t in set(w & 0x7FF for w in blocks) | set(par):
    if t in newt or t in anim_tiles or t >= ntiles: continue
    ol = orig_line[t].most_common(1)[0][0] if t in orig_line else 2
    if ol == 0: continue
    newt[t] = [MAG if p == 0 else OLDL[ol][p] for p in tpix(art[t])]
    offsheet.add(t)
line_of = {}
for g, ts in groups.items():
    on = [t for t in ts if t in newt]
    l = best(on, (2, 3)) if on else 2
    l = next((FORCE[t] for t in ts if t in FORCE), l)
    for t in ts: line_of[t] = l
for t in list(tiles) + sorted(offsheet):
    if t in line_of or t in anim_tiles or t >= ntiles or t not in newt: continue
    line_of[t] = FORCE.get(t) or best([t], (1, 2, 3))

changed = Counter()
def to_index(c, l):
    if c == MAG: return 0
    if c in L[l][1:]: return L[l].index(c, 1)
    r = min(L[l][1:], key=lambda x: d2(c, x)); changed[(c, r, l)] += 1
    return L[l].index(r, 1)
for t in tiles:
    if t in anim_tiles or t >= ntiles: continue
    art[t] = tpack([to_index(c, line_of[t]) for c in newt[t]])
sheet_changed = changed; changed = Counter()
for t in offsheet:
    art[t] = tpack([to_index(c, line_of[t]) for c in newt[t]])
print('background/object-only tiles re-indexed: %d, pixels moved to a near colour: %d' % (len(offsheet), sum(changed.values())))
changed = sheet_changed
open(NEM, 'wb').write(nem_encode(b''.join(bytes(art[k]) for k in range(ntiles))))

blocks = [(w & ~0x6000) | (line_of[w & 0x7FF] << 13) if (w & 0x7FF) in newt and (w & 0x7FF) in line_of else w for w in blocks]
open('map16/MZ.eni', 'wb').write(eni_encode(blocks))
for mf in OBJMAPS:
    src = open(mf).read()
    open(mf, 'w').write(PIECE.sub(lambda m: m.group(1) + str(line_of[num(m.group(4))] - 2), src))

print('lines used:', Counter(line_of[t] for t in tiles if t in line_of))
print('object piece lines:', Counter(line_of[g] for g in groups))
if os.environ.get('MZ_REPORT'):
    with open(os.environ['MZ_REPORT'], 'w') as rf:
        for i, t in enumerate(tiles):
            if t in anim_tiles or t >= ntiles: continue
            l = line_of[t]; ch = Counter()
            for c in newt[t]:
                if c != MAG and c not in L[l][1:]: ch[(c, min(L[l][1:], key=lambda x: d2(c, x)))] += 1
            if ch: rf.write('%d %d %03X line%d %s\n' % (i // 16, i % 16, t, l, dict(ch)))
print('pixels changed to the nearest colour in their line:')
for (c, r, l), n in changed.most_common(): print('  %s -> %s (line %d): %d' % (c, r, l, n))
