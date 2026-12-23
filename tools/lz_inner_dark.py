"""Darker inner walls for Labyrinth Zone (and Scrap Brain act 3).

Run after import_lz_tiles.py, on its output:
    python3 32X/tools/lz_inner_dark.py [depth] [mode]

A block counts as "inner" when every block within `depth` blocks of it
(default 2) is a wall (any non-empty block). Positions inside a 256x256
chunk are darkened only when they are inner everywhere that chunk is used
in LZ 1-3 and SBZ 3, so no new chunks are needed.

The dark blocks are copies of the originals whose palette line 2 yellow
pixels move one step darker along the zone's own yellow ramp, so no new
colours are needed and the underwater and SBZ 3 palettes darken with them.
mode "rank" (default) moves each yellow one step down the brightness order;
mode "hue" keeps the golden/olive families apart.

The new tiles go into tiles only the old Mega Drive background used (that
background is now on the 32X layer). New blocks are appended to the block
list, with the same collision as the block they copy.

Rewrites artnem/8x8 - LZ.nem, map16/LZ.eni, map256/LZ.kos and
collide/LZ.bin. Not idempotent: check those out first, then run
import_lz_tiles.py, then this.
"""
import sys
from collections import Counter
sys.path.insert(0, '32X/tools')
from segacomp import nem_decode, nem_encode, eni_decode, eni_encode
from kosinski import kos_decode, kos_encode

DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 2
MODE = sys.argv[2] if len(sys.argv) > 2 else 'rank'
NEM, ENI, KOS, COL = 'artnem/8x8 - LZ.nem', 'map16/LZ.eni', 'map256/LZ.kos', 'collide/LZ.bin'
LEVELS = ['levels/lz1.bin', 'levels/lz2.bin', 'levels/lz3.bin', 'levels/sbz3.bin']
FGLIST = '32X/tile-grids/LZ_fg_tiles.txt'


def c2rgb(w):
    return (((w >> 1) & 7) * 36, ((w >> 5) & 7) * 36, ((w >> 9) & 7) * 36)


pal = open('palette/Labyrinth Zone.bin', 'rb').read()   # starts at line 1
line2 = [c2rgb(pal[32 + i * 2] << 8 | pal[32 + i * 2 + 1]) for i in range(16)]


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def is_yellow(c):
    r, g, b = c
    return r >= 108 and b < r * 0.6 and g >= r * 0.3


CYC = {11, 12, 13, 14}
yel = sorted([p for p in range(1, 16) if p not in CYC and is_yellow(line2[p])], key=lambda p: luma(line2[p]))
SHIFT = {}
if MODE == 'rank':
    for k, p in enumerate(yel):
        SHIFT[p] = yel[max(0, k - 1)]
else:
    # golden family (r clearly above g) and olive family (r ~ g), each one step
    gold = [p for p in yel if line2[p][1] < line2[p][0] * 0.85]
    olive = [p for p in yel if p not in gold]
    for fam in (gold, olive):
        for k, p in enumerate(fam):
            SHIFT[p] = fam[max(0, k - 1)]
    darkest = yel[0]
    for fam in (gold, olive):
        if fam and fam[0] != darkest:
            SHIFT[fam[0]] = darkest
print('yellow ramp (dark to light):', [(p, line2[p]) for p in yel])
print('darker:', {p: SHIFT[p] for p in yel})

# --- data
chunks_raw = bytearray(kos_decode(open(KOS, 'rb').read()))
nchunks = len(chunks_raw) // 0x200


def cw(c, k):
    o = c * 0x200 + k * 2
    return chunks_raw[o] << 8 | chunks_raw[o + 1]


blocks = list(eni_decode(open(ENI, 'rb').read()))
nblocks = len(blocks) // 4
art = nem_decode(open(NEM, 'rb').read())
tiles = [bytes(art[t * 32:t * 32 + 32]) for t in range(len(art) // 32)]
col = bytearray(open(COL, 'rb').read())

# --- inner positions
stat = {}
for f in LEVELS:
    L = open(f, 'rb').read()
    W, H = L[0] + 1, L[1] + 1
    lay = [L[2 + r * W:2 + (r + 1) * W] for r in range(H)]
    BW, BH = W * 16, H * 16

    def word(bx, by):
        c = lay[by // 16][bx // 16] & 0x7F
        return 0 if c == 0 else cw(c - 1, (by % 16) * 16 + bx % 16)

    wall = [[(word(x, y) & 0x3FF) != 0 for x in range(BW)] for y in range(BH)]

    def w_(x, y):
        return True if x < 0 or y < 0 or x >= BW or y >= BH else wall[y][x]
    for by in range(BH):
        for bx in range(BW):
            c = lay[by // 16][bx // 16] & 0x7F
            if c == 0:
                continue
            k = (c - 1, (by % 16) * 16 + bx % 16)
            inner = wall[by][bx] and all(w_(bx + i, by + j) for i in range(-DEPTH, DEPTH + 1) for j in range(-DEPTH, DEPTH + 1))
            s = stat.setdefault(k, [0, 0]); s[0] += inner; s[1] += 1
sel = [k for k, (a, b) in stat.items() if a == b]
print('chunk positions darkened:', len(sel))

# --- free tiles: not on the foreground sheet and not used by any block in a
# chunk the foreground levels use (the background layouts are not drawn now)
fg = set(int(l, 16) for l in open(FGLIST) if l.strip() and not l.startswith('#'))
fg_chunks = set()
for f in LEVELS:
    L = open(f, 'rb').read()
    fg_chunks |= set((v & 0x7F) - 1 for v in L[2:] if v & 0x7F)
used_blocks = set(cw(c, k) & 0x3FF for c in fg_chunks for k in range(256))
used_tiles = set(blocks[b * 4 + i] & 0x7FF for b in used_blocks if b < nblocks for i in range(4))
free = [t for t in range(len(tiles)) if t not in fg and t not in used_tiles]
# and the unused VRAM between the end of the level art and the first LZ
# object art (ArtTile_LZ_Block_1 = $1E0)
free += list(range(len(tiles), 0x1E0))
print('free tiles:', len(free))


def tpix(t):
    return [(b >> 4, b & 15)[k] for b in t for k in (0, 1)]


def tpack(px):
    return bytes(px[i] << 4 | px[i + 1] for i in range(0, 64, 2))


dark_tile = {}   # original tile -> dark tile index
by_content = {t: i for i, t in enumerate(tiles)}


def darken_tile(t):
    if t in dark_tile:
        return dark_tile[t]
    px = tpix(tiles[t])
    npx = [SHIFT.get(p, p) for p in px]
    if npx == px:
        dark_tile[t] = t; return t
    data = tpack(npx)
    if data in by_content:
        dark_tile[t] = by_content[data]; return dark_tile[t]
    if not free:
        sys.exit('out of free tiles')
    i = free.pop(0)
    while len(tiles) <= i:
        tiles.append(bytes(32))
    tiles[i] = data; by_content[data] = i
    dark_tile[t] = i
    return i


dark_block = {}


def darken_block(b):
    if b in dark_block:
        return dark_block[b]
    words = blocks[b * 4:b * 4 + 4]
    nw = []
    for w in words:
        if (w >> 13) & 3 == 2:
            nw.append((w & ~0x7FF) | darken_tile(w & 0x7FF))
        else:
            nw.append(w)
    if nw == words:
        dark_block[b] = b; return b
    nb = len(blocks) // 4
    blocks.extend(nw)
    while len(col) <= nb:
        col.append(0)
    col[nb] = col[b] if b < len(col) else 0
    dark_block[b] = nb
    return nb


for c, k in sorted(sel):
    w = cw(c, k)
    b = w & 0x3FF
    nb = darken_block(b)
    if nb != b:
        w = (w & ~0x3FF) | nb
        o = c * 0x200 + k * 2
        chunks_raw[o], chunks_raw[o + 1] = w >> 8, w & 0xFF

newb = len(blocks) // 4 - nblocks
print('dark blocks:', newb, 'dark tiles:', len(set(v for k, v in dark_tile.items() if v != k)), 'free tiles left:', len(free))
if len(blocks) // 4 > 0x300:
    sys.exit('too many blocks')
open(NEM, 'wb').write(nem_encode(b''.join(tiles)))
open(ENI, 'wb').write(eni_encode(blocks))
open(KOS, 'wb').write(kos_encode(bytes(chunks_raw)))
open(COL, 'wb').write(bytes(col))
