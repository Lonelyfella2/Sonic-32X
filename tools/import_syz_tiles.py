"""Put a recoloured Spring Yard Zone foreground tile sheet into the game.

usage: python3 import_syz_tiles.py <SYZ_fg_tiles.png> <SYZ_fg_tiles.txt>
                                   [2:I=R,G,B ...] [t:HEX=LINE ...]

<SYZ_fg_tiles.png> is the sheet from 32X/tile-grids, coloured (magenta
255,0,255 = transparent) and <SYZ_fg_tiles.txt> its tile numbers (the
original sheet, 32X/tile-grids/SYZ_fg_tiles.png, must still be there: it
says what each pixel was before).

Palette (palette/Spring Yard Zone.bin holds lines 1-3):
  * line 1 is shared with the objects and stays as it is;
  * line 3's colours 7-11 and 13 are the blinking lights (PalCycle_SYZ
    overwrites them), so they stay too, and a light pixel the sheet leaves
    as it was keeps its blinking colour;
  * the other colours of lines 2 and 3 (24 of them) are picked to fit the
    sheet, with the fewest pixels changed. 2:I=R,G,B or 3:I=R,G,B pins a
    colour into a slot.
Each tile goes in the line that holds its colours best (t:HEX=LINE forces
one); colours a line lacks become the nearest it has (listed at the end).

Objects that draw level tiles (SYZ platforms, floating blocks, Robotnik's
blocks, the spinning lamps) get each sprite piece's palette set to the line
its tiles went to.

Rewrites, in the repository root (run from there):
  palette/Spring Yard Zone.bin (lines 2-3), artnem/8x8 - SYZ.nem,
  map16/SYZ.eni (palette line of each block tile), and the piece palettes in
  _maps/Platforms (SYZ).asm, _maps/Floating Blocks and Doors.asm (SYZ
  frames only), _maps/SYZ Boss Blocks.asm and _maps/Light.asm.
Set SYZ_REPORT=<file> to list each tile's colour changes.
"""
import sys, os, re
from collections import Counter
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode, eni_decode, eni_encode

MAG = (-1, -1, -1)
def q(c):
    if tuple(c[:3]) in ((255, 0, 255), (252, 0, 252)): return MAG
    return tuple(min(252, round(v / 36) * 36) for v in c[:3])
def c2rgb(c): return ((c & 0xE) * 18, ((c >> 4) & 0xE) * 18, ((c >> 8) & 0xE) * 18)
def rgb2c(r, g, b): return ((b // 36) << 9) | ((g // 36) << 5) | ((r // 36) << 1)
def d2(a, b):
    dr, dg, db = (x - y for x, y in zip(a[:3], b[:3]))
    dy = 0.299 * dr + 0.587 * dg + 0.114 * db
    return dy * dy + 3 * ((dr - dy) ** 2 + (dg - dy) ** 2 + (db - dy) ** 2)
def tpix(tile): return [(tile[y * 4 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for y in range(8) for x in range(8)]
def tpack(p):
    out = bytearray(32)
    for i, v in enumerate(p): out[i // 2] |= v << (4 if i % 2 == 0 else 0)
    return out

PAL = 'palette/Spring Yard Zone.bin'
NEM = 'artnem/8x8 - SYZ.nem'
ENI = 'map16/SYZ.eni'
CYC = [7, 8, 9, 10, 11, 13]         # line 3 colours PalCycle_SYZ overwrites

sheet, listf = sys.argv[1], sys.argv[2]
pf = open(PAL, 'rb').read()
L = {1 + l: [c2rgb(pf[(l * 16 + i) * 2] << 8 | pf[(l * 16 + i) * 2 + 1]) for i in range(16)] for l in range(3)}
OLDL = {l: c[:] for l, c in L.items()}
FREE = [(2, i) for i in range(1, 16)] + [(3, i) for i in range(1, 16) if i not in CYC]
FORCE = {}
for a_ in sys.argv[3:]:
    if a_.startswith('t:'):
        tt, ll = a_[2:].split('='); FORCE[int(tt, 16)] = int(ll); continue
    li, col = a_.split('=')
    l_, i_ = map(int, li.split(':'))
    L[l_][i_] = tuple(map(int, col.split(','))); FREE.remove((l_, i_))

tiles = [int(l, 16) for l in open(listf) if l.strip() and not l.startswith('#')]
im = Image.open(sheet).convert('RGB'); px = im.load()
oim = Image.open(os.path.join(os.path.dirname(listf), 'SYZ_fg_tiles.png')).convert('RGB'); opx = oim.load()
tiles = tiles[:(im.size[1] // 8) * 16]
newt, oldt = {}, {}
for i, t in enumerate(tiles):
    ox, oy = (i % 16) * 8, (i // 16) * 8
    newt[t] = [q(px[ox + x, oy + y]) for y in range(8) for x in range(8)]
    oldt[t] = [q(opx[ox + x, oy + y]) for y in range(8) for x in range(8)]

# stray colours (a few pixels): nearest common colour
cnt = Counter(c for t in newt.values() for c in t if c != MAG)
have = set(c for l in L.values() for c in l[1:])
common = [c for c, n in cnt.items() if n >= 16 or c in have]
stray = {c: min(common, key=lambda r: d2(c, r)) for c, n in cnt.items() if n < 16 and c not in have}
for c, r in stray.items(): print('stray colour %s (%d pixels) becomes %s' % (c, cnt[c], r))
for t in newt: newt[t] = [stray.get(c, c) for c in newt[t]]

a = nem_decode(open(NEM, 'rb').read()); ntiles = len(a) // 32
art = {k: bytearray(a[k * 32:k * 32 + 32]) for k in range(ntiles)}
blocks = eni_decode(open(ENI, 'rb').read())
orig_line = {}
for w in blocks: orig_line.setdefault(w & 0x7FF, Counter())[(w >> 13) & 3] += 1

# blinking light pixels: line 3 tiles whose pixel was a cycled colour and
# that the sheet leaves unchanged keep that index (and the tile stays in line 3)
cyc_pix = {}
for t in tiles:
    if t >= ntiles or t not in orig_line or orig_line[t].most_common(1)[0][0] != 3: continue
    p = tpix(art[t])
    pins = {k: p[k] for k in range(64) if p[k] in CYC and newt[t][k] == oldt[t][k]}
    if pins: cyc_pix[t] = pins; FORCE.setdefault(t, 3)
print('tiles with blinking light pixels:', len(cyc_pix))
# tiles drawn with line 0 (Sonic's: the blue lamp tiles) can't be recoloured
# here; they keep their art and line
LINE0 = {t for t in tiles if t < ntiles and t in orig_line and orig_line[t].most_common(1)[0][0] == 0}
for t in LINE0: FORCE[t] = 0
print('line 0 tiles left as they are:', len(LINE0))

# --- objects that draw level tiles: (mappings, palette line of obGfx, which
#     frames) ------------------------------------------------------------------
PIECE = re.compile(r'(spritePiece\s+[^,]+,\s*[^,]+,\s*(\d+),\s*(\d+),\s*(\$?[0-9A-Fa-f]+),\s*\d+,\s*\d+,\s*)(\d+)')
OBJMAPS = [('_maps/Platforms (SYZ).asm', 2, None), ('_maps/Floating Blocks and Doors.asm', 2, '.syz'),
           ('_maps/SYZ Boss Blocks.asm', 2, None), ('_maps/Light.asm', 0, None)]
def num(s): return int(s[1:], 16) if s.startswith('$') else int(s)
def sections(src, only):
    # (start, end) spans of the frames whose label starts with `only`
    if only is None: return [(0, len(src))]
    labs = [(m.start(), m.group(1)) for m in re.finditer(r'^(\.\w+):', src, re.M)]
    spans = []
    for k, (st, name) in enumerate(labs):
        if name.startswith(only) and not name.endswith('_End'):
            spans.append((st, labs[k + 1][0] if k + 1 < len(labs) else len(src)))
    return spans
par, obj_base = {}, {}
def find(t):
    while par[t] != t: t = par[t]
    return t
for mf, base, only in OBJMAPS:
    src = open(mf).read()
    for st, en in sections(src, only):
        for m in PIECE.finditer(src, st, en):
            w, h, t0 = int(m.group(2)), int(m.group(3)), num(m.group(4))
            ts = [t0 + k for k in range(w * h)]
            for t in ts: par.setdefault(t, t); obj_base[t] = base
            for t in ts[1:]: par[find(t)] = find(ts[0])
groups = {}
for t in par: groups.setdefault(find(t), []).append(t)

# tiles not on the sheet (object-only tiles) keep their old colours
offsheet = set()
for t in set(w & 0x7FF for w in blocks) | set(par):
    if t in newt or t >= ntiles: continue
    ol = orig_line[t].most_common(1)[0][0] if t in orig_line else 2
    if t in obj_base and t not in orig_line:
        ol = obj_base[t] + 0        # piece palette 0 (as all of them are now)
    if ol == 0: continue
    newt[t] = [MAG if p == 0 else OLDL[ol][p] for p in tpix(art[t])]
    offsheet.add(t)

# colours a tile pixel can use in each line (not the blinking ones)
SLOTS = {l: [i for i in range(1, 16) if not (l == 3 and i in CYC)] for l in (1, 2, 3)}
def usable(l): return [L[l][i] for i in SLOTS[l]]
_dc = {}
def near(c, cols):
    k = (c, cols)
    if k not in _dc: _dc[k] = min(d2(c, x) for x in cols) ** 0.5
    return _dc[k]
def cost(h, l):
    cols = tuple(usable(l))
    return sum(n * (0 if c in cols else 8 + near(c, cols)) for c, n in h.items())
def hist(t):
    pins = cyc_pix.get(t, {})
    return Counter(c for k, c in enumerate(newt[t]) if c != MAG and k not in pins)
def best(ts, choices):
    h = Counter()
    for t in ts: h.update(hist(t))
    ol = Counter(l for t in ts for l in orig_line.get(t, Counter()).elements())
    return min(choices, key=lambda l: (cost(h, l), -ol[l]))

# --- free palette slots: fewest pixels changed (local search) ---------------
sheet_tiles = [t for t in tiles if t < ntiles and t not in LINE0]
hists = {t: hist(t) for t in sheet_tiles}
def apply(cols):
    for (l, i), c in zip(FREE, cols): L[l][i] = c
def total(cols):
    apply(cols)
    return sum(cost(hists[t], FORCE[t]) if t in FORCE else min(cost(hists[t], l) for l in (1, 2, 3)) for t in sheet_tiles)
cand = list(dict.fromkeys(c for c, n in cnt.most_common() if c != MAG and c not in stray))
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
need = [c for c in cand if c not in L[1][1:]]
seed = (need + [c for c in old if c not in need])[:len(FREE)]
res = min(search(old), search(seed))
print('pixels off (weighted):', round(res[0]))
apply(res[1])
pfo = bytearray(pf)
for l in (2, 3):
    for i, c in enumerate(L[l]): pfo[(l - 1) * 32 + i * 2:(l - 1) * 32 + i * 2 + 2] = rgb2c(*c).to_bytes(2, 'big')
open(PAL, 'wb').write(pfo)
print('line 2:', L[2]); print('line 3:', L[3])

line_of = {}
for g, ts in groups.items():
    on = [t for t in ts if t in newt]
    choices = (1, 2, 3) if obj_base[g] == 0 else (2, 3)
    l = best(on, choices) if on else obj_base[g]
    l = next((FORCE[t] for t in ts if t in FORCE), l)
    for t in ts: line_of[t] = l
for t in list(tiles) + sorted(offsheet):
    if t in line_of or t >= ntiles or t not in newt: continue
    line_of[t] = FORCE[t] if t in FORCE else best([t], (1, 2, 3))

changed = Counter(); per_tile = {}
def to_index(c, l, t):
    if c == MAG: return 0
    for i in SLOTS[l]:
        if L[l][i] == c: return i
    i = min(SLOTS[l], key=lambda i: d2(c, L[l][i])); r = L[l][i]
    changed[(c, r, l)] += 1
    per_tile.setdefault(t, Counter())[(c, r)] += 1
    return i
for t in tiles:
    if t >= ntiles or t in LINE0: continue
    pins = cyc_pix.get(t, {})
    art[t] = tpack([pins[k] if k in pins else to_index(c, line_of[t], t) for k, c in enumerate(newt[t])])
sheet_changed = changed; changed = Counter()
for t in offsheet:
    art[t] = tpack([to_index(c, line_of[t], t) for c in newt[t]])
print('object-only tiles re-indexed: %d, pixels moved to a near colour: %d' % (len(offsheet), sum(changed.values())))
changed = sheet_changed
open(NEM, 'wb').write(nem_encode(b''.join(bytes(art[k]) for k in range(ntiles))))

blocks = [(w & ~0x6000) | (line_of[w & 0x7FF] << 13) if (w & 0x7FF) in newt and (w & 0x7FF) in line_of else w for w in blocks]
open(ENI, 'wb').write(eni_encode(blocks))
for mf, base, only in OBJMAPS:
    src = open(mf).read()
    out, pos = [], 0
    for st, en in sections(src, only):
        out.append(src[pos:st])
        out.append(PIECE.sub(lambda m: m.group(1) + str(line_of.get(num(m.group(4)), base) - base), src[st:en]))
        pos = en
    out.append(src[pos:])
    open(mf, 'w').write(''.join(out))

print('lines used:', Counter(line_of[t] for t in tiles if t in line_of))
print('object piece lines:', Counter(line_of[g] for g in groups))
print('pixels changed to the nearest colour in their line:')
for (c, r, l), n in changed.most_common(): print('  %s -> %s (line %d): %d' % (c, r, l, n))
if os.environ.get('SYZ_REPORT'):
    with open(os.environ['SYZ_REPORT'], 'w') as rf:
        for i, t in enumerate(tiles):
            if t in per_tile: rf.write('%d %d %03X line%d %s\n' % (i // 16, i % 16, t, line_of[t], dict(per_tile[t])))
