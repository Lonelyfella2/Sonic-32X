#!/usr/bin/env python3
"""Banded 32X backgrounds: Spring Yard, Scrap Brain, Star Light, Final Zone.

usage: python3 mars_bg_gen.py <art dir> <output dir> <zone>
       zone = syz | sbz | slz | sbz3 | fz     (writes <zone>_bg.bin)

Every one of these backgrounds is a picture (or two, one above the other)
split into horizontal bands, each scrolling at its own fraction of the
camera's X. The SH-2 draws them all with render_gen() in main.c, which reads
the band table from the file itself, so a new background of this kind needs
only an entry in ZONES below.

The picture is cut into 8x8 tiles (one byte per pixel, duplicates shared),
the tiles into 16x16 blocks, and each picture becomes a map of block numbers.
Colours are reduced to 256 (the closest, least used ones are merged), or to
128 for a zone with water: there, colours 128-255 are a blue-green copy of
0-127 and the SH-2 draws the lines under the water with them.

Vertical position: the 68000 sends a row number (the original's background
Y, v_bgscreenposy). VMAP maps it section by section onto this picture's rows
(so each part of the picture shows where the original's did), or with WRAP
the picture simply repeats every <height> rows.

<zone>_bg.bin (big-endian): 256 colours (32X format), then the data, which
the SH-2 copies to bg_segs:
  header (padded to a whole number of 64-byte tiles; tile numbers in the
  blocks count from the start of the data, so the header's "tiles" are
  never used):
    +0  u16 bands, u16 vmap points, u16 flags (1 = wrap vertically,
        2 = water), u16 pictures (1 or 2)
    +8  2 x (u16 width, u16 height, u32 map offset)
    +24 u32 block table offset
    +28 u16 palette cycles, u16 tile animations
    +32 bands x (u16 last row + 1, u16 0, u32 speed: camera X * n >> 16)
        vmap x (s16 from, s16 to)
        cycles x (u8 palette entry, u8 steps n, u8 first step, u8 VBlanks
                  per step, n x u16 colours [, n x u16 underwater colours])
        animations x (u16 first tile, u16 tiles, u32 frame data offset,
                  u16 steps, u16 VBlanks in all, steps x (u8 frame, u8
                  VBlanks), padded to 4 bytes)
  tiles (64 bytes each), blocks (4 x u16 tile numbers each), maps (u16 block
  numbers, a row of width/16 per 16 rows).
"""
import struct
import sys
from PIL import Image


def syz(art):
    top = Image.open(art + '/syz_bg_top.png').convert('RGB')
    bush = Image.open(art + '/syz_bg_bush.png').convert('RGB')
    # REV01 Deform_SYZ and 32X/art/source/SYZ parallax reference.png:
    # 7 cloud bands of 24 rows from 1/2 the camera's speed down by 7/128
    # each, mountains 1/8, city 1/4, then the bush strips from 1/2 at the
    # top to about the camera's speed at the bottom
    CLOUD, MOUNTAIN = 24, 92
    bands = [(CLOUD, (64 - 7 * k) / 128) for k in range(7)]
    bands.append((MOUNTAIN, 1 / 8))
    bands.append((top.size[1] - 7 * CLOUD - MOUNTAIN, 1 / 4))
    strips = [16] * 6 + [8] * 14
    assert sum(strips) == bush.size[1], 'bush strips changed: update mars_bg_gen.py'
    for j in range(6):
        bands.append((16, 0.5 + j / 28))
    for i in range(14):
        bands.append((8, 0.5 + (6 + i * 7 / 13) / 28))
    # the original's sections (8 cloud, 5 mountain, 6 city, then bush
    # blocks of 16 rows) and where they start in this picture
    vmap = list(zip([0, 128, 208, 304, 512],
                    [0, 7 * CLOUD, 7 * CLOUD + MOUNTAIN, top.size[1], top.size[1] + bush.size[1]]))
    return [top, bush], bands, vmap, 0


def sbz(art):
    # Acts 1 and 2. REV01 Deform_SBZ (act 1) and 32X/art/source/SBZ
    # parallax reference.png: 4 cloud strips from 1/4 of the camera's speed
    # at the top, 1/64 slower each; the distant brown city 1/4, the upper
    # black buildings 3/8, the lower ones 1/2. This picture's cloud strips
    # are 24 rows (the original's 16) and its lower buildings 192 (176).
    pic = Image.open(art + '/sbz_bg.png').convert('RGB')
    bands = [(24, (16 - k) / 64) for k in range(4)] + [(160, 1 / 4), (112, 3 / 8), (192, 1 / 2)]
    vmap = list(zip([0, 64, 224, 336, 512], [0, 96, 256, 368, 560]))
    # Factory smoke (AniArt_SBZ): two puffs, each 16x48 and drawn in several
    # places at once (the slate rectangles in the picture, where the
    # original's background has the puff tiles). Frames: sbz_bg_smoke.png,
    # 8 frames side by side, frame 0 = no smoke. Each puff runs frames 1-7
    # for 8 VBlanks each, then waits (3 s for the first, 2 s for the second).
    smoke = Image.open(art + '/sbz_bg_smoke.png').convert('RGB')
    frames = [smoke.crop((16 * k, 0, 16 * k + 16, 48)) for k in range(8)]
    seq = lambda gap: [(k, 8) for k in range(1, 8)] + [(0, 8 + gap)]
    anims = [{'rects': [(240, 112), (528, 128), (960, 112), (1248, 112)], 'frames': frames, 'seq': seq(180)},
             {'rects': [(176, 96), (560, 96), (1104, 96)], 'frames': frames, 'seq': seq(120)}]
    return [pic], bands, vmap, 0, anims


def slz(art):
    # Deform_SLZ: the star rows from the camera's speed at the top to 5/32
    # at the bottom (2.5D), then the far city 1/8, the near city 1/4 and the
    # buildings 1/2. The original's rows start at background Y $C0: 28 star
    # rows of 16, 5 + 5 rows of city, 30 rows of buildings. Here the sky is
    # 392 rows, the two city strips 88 each and the buildings 480.
    pic = Image.open(art + '/slz_bg.png').convert('RGB')
    if pic.size[1] % 16:    # 1048 rows: repeat the last 8 to make whole blocks
        w, h = pic.size
        p2 = Image.new('RGB', (w, h + 8)); p2.paste(pic, (0, 0)); p2.paste(pic.crop((0, h - 8, w, h)), (0, h))
        pic = p2
    SKY, CITY1, CITY2 = 392, 88, 88
    # the far city's tallest tops reach row 390, so the star bands stop at
    # 384 (rows 384-389 are plain sky, which looks the same at any speed)
    SKYB = 384
    n = SKYB // 16
    bands = []
    for k in range(n):
        bands.append((16, 1 - (27 / 32) * k / (n - 1)))
    bands += [(CITY1 + SKY - SKYB, 1 / 8), (CITY2, 1 / 4), (pic.size[1] - SKY - CITY1 - CITY2, 1 / 2)]
    o = 0xC0
    vmap = list(zip([o, o + 448, o + 528, o + 608, o + 1088],
                    [0, SKY, SKY + CITY1, SKY + CITY1 + CITY2, pic.size[1]]))
    return [pic], bands, vmap, 0


def pipes(name, water):
    # Deform_SBZ2 (act 2's plain background, used by the Final Zone too):
    # 1/4 of the camera's speed; the picture repeats both ways
    def f(art):
        pic = Image.open(art + '/' + name).convert('RGB')
        return [pic], [(pic.size[1], 1 / 4)], [(0, 0), (1, 1)], 1 | (2 if water else 0)
    return f


def sega(art):
    # SEGA intro (32X/tools/sega_frames_prepare.py): the frames one under the
    # other; the 68000 picks one with the background Y (frame * 224)
    pic = Image.open(art + '/sega_frames.png').convert('RGB')
    return [pic], [(pic.size[1], 0)], [(0, 0), (1, 1)], 1


ZONES = {'sega': sega, 'syz': syz, 'sbz': sbz, 'slz': slz,
         'sbz3': pipes('sbz3_bg.png', True), 'fz': pipes('fz_bg.png', False)}

art, out, zone = sys.argv[1], sys.argv[2], sys.argv[3]
res = ZONES[zone](art)
pics, bands, vmap, flags = res[:4]
anims = res[4] if len(res) > 4 else []
# palette cycles (32X/tools/sbz_slz_bg_prepare.py writes <zone>_bg_cycles.json):
# every colour of a cycle that the picture uses gets a palette entry that
# steps through the cycle, starting from its own place in it
import json, os
cyc_file = '%s/%s_bg_cycles.json' % (art, zone)
cycles = json.load(open(cyc_file))['cycles'] if os.path.exists(cyc_file) else []
# the animated places start as frame 0
for an in anims:
    for (x, y) in an['rects']:
        pics[0].paste(an['frames'][0], (x, y))
assert sum(r for r, _ in bands) == sum(p.size[1] for p in pics), 'bands do not cover the picture'
water = flags & 2
MAXC = 128 if water else 256


def q(c):  # 32X colour
    r, g, b = c
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)


def rgb(k): return (k & 31, (k >> 5) & 31, (k >> 10) & 31)


count = {}
for img in pics:
    for c in (img.get_flattened_data() if hasattr(img, 'get_flattened_data') else img.getdata()):
        k = q(c); count[k] = count.get(k, 0) + 1
remap = {k: k for k in count}
live = dict(count)


def d2(a, b):
    a, b = rgb(a), rgb(b)
    return 2 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 3 * (a[2] - b[2]) ** 2


while len(live) > MAXC:
    ks = list(live)
    best = None
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            v = d2(a, b) * min(live[a], live[b])
            if best is None or v < best[0]: best = (v, a, b)
    _, a, b = best
    keep, drop = (a, b) if live[a] >= live[b] else (b, a)
    live[keep] += live.pop(drop)
    for k, v in remap.items():
        if v == drop: remap[k] = keep
merged = sum(1 for k, v in remap.items() if k != v)

colours = {}


def index(c):
    k = remap[q(c)]
    if k not in colours:
        colours[k] = len(colours)
    return colours[k]


nb = len(bands)
nv = len(vmap)
used = set(remap[q(c)] for img in pics for c in (img.get_flattened_data() if hasattr(img, 'get_flattened_data') else img.getdata()))
cyc_entries = []      # (colour key, phase, cycle)
for cy in cycles:
    for ph, c in enumerate(cy['colours']):
        k = remap.get(q(tuple(c)))
        if k is not None and k in used and all(k != e[0] for e in cyc_entries):
            cyc_entries.append((k, ph, cy))
cyc_len = sum(4 + 2 * len(cy['colours']) * (2 if water else 1) for _, _, cy in cyc_entries)
anim_len = sum(12 + ((2 * len(an['seq']) + 3) & ~3) for an in anims)
hdr_len = 32 + nb * 8 + nv * 4 + cyc_len + anim_len
HT = (hdr_len + 63) // 64          # tiles the header takes
tiles, tile_id = [], {}


anim_base = []        # first reserved tile of each animation
for an in anims:
    w, h = an['frames'][0].size
    anim_base.append(None)
    an['size'] = (w, h)


def anim_at(img, x, y):
    if img is not pics[0]:
        return None
    for k, an in enumerate(anims):
        w, h = an['size']
        for (ax, ay) in an['rects']:
            if ax <= x < ax + w and ay <= y < ay + h:
                if anim_base[k] is None:   # its frame tiles, in order, get their own numbers
                    anim_base[k] = HT + len(tiles)
                    f0 = an['frames'][0].load()
                    for ty in range(0, h, 8):
                        for tx in range(0, w, 8):
                            tiles.append(bytes(index(f0[tx + i % 8, ty + i // 8]) for i in range(64)))
                return anim_base[k] + ((y - ay) // 8) * (w // 8) + (x - ax) // 8
    return None


def tile(img, x, y):
    a = anim_at(img, x, y)
    if a is not None:
        return a
    px = img.load()
    t = bytes(index(px[x + i % 8, y + i // 8]) for i in range(64))
    if t not in tile_id:
        tile_id[t] = HT + len(tiles)
        tiles.append(t)
    return tile_id[t]


blocks, block_id = [], {}


def build_map(img):
    w, h = img.size
    assert w % 16 == 0 and h % 16 == 0, 'picture size must be a multiple of 16'
    m = []
    for by in range(h // 16):
        for bx in range(w // 16):
            b = tuple(tile(img, bx * 16 + (i % 2) * 8, by * 16 + (i // 2) * 8) for i in range(4))
            if b not in block_id:
                block_id[b] = len(blocks)
                blocks.append(b)
            m.append(block_id[b])
    return m


maps = [build_map(p) for p in pics]
assert len(colours) <= MAXC
assert HT + len(tiles) < 0x8000

pal = sorted(colours, key=colours.get) + [0] * (256 - len(colours))
if water:
    for i in range(128):
        r, g, b = rgb(pal[i])
        r, g, b = r * 8, g * 8, b * 8
        pal[128 + i] = q((r // 2, min(255, g + 36), min(255, b * 2 // 3 + 20)))

body = b''.join(tiles)
anim_frames_off = []
for an in anims:
    anim_frames_off.append(HT * 64 + len(body))
    w, h = an['size']
    for fr in an['frames']:
        f = fr.load()
        for ty in range(0, h, 8):
            for tx in range(0, w, 8):
                body += bytes(index(f[tx + i % 8, ty + i // 8]) for i in range(64))
assert len(colours) <= MAXC, 'animation frames added colours: too many'
off_blocks = HT * 64 + len(body)
body += b''.join(struct.pack('>4H', *b) for b in blocks)
offs = []
for m in maps:
    offs.append(HT * 64 + len(body))
    body += b''.join(struct.pack('>H', v) for v in m)
hdr = struct.pack('>4H', nb, nv, flags, len(pics))
for k in range(2):
    if k < len(pics):
        hdr += struct.pack('>2HI', pics[k].size[0], pics[k].size[1], offs[k])
    else:
        hdr += struct.pack('>2HI', 0, 0, 0)
hdr += struct.pack('>I', off_blocks)
hdr += struct.pack('>2H', len(cyc_entries), len(anims))
end = 0
for rows, sp in bands:
    end += rows
    hdr += struct.pack('>2HI', end, 0, round(sp * 65536))
for a, b in vmap:
    hdr += struct.pack('>2h', a, b)


def tint(k):
    r, g, b = rgb(k)
    r, g, b = r * 8, g * 8, b * 8
    return q((r // 2, min(255, g + 36), min(255, b * 2 // 3 + 20)))


for k, ph, cy in cyc_entries:
    cols = [remap.get(q(tuple(c)), q(tuple(c))) for c in cy['colours']]
    hdr += struct.pack('>4B', colours[k], len(cols), ph, cy['frames'])
    hdr += b''.join(struct.pack('>H', c) for c in cols)
    if water:
        hdr += b''.join(struct.pack('>H', tint(c)) for c in cols)
for an, base, fo in zip(anims, anim_base, anim_frames_off):
    w, h = an['size']
    seq = an['seq']
    hdr += struct.pack('>2HI2H', base, (w // 8) * (h // 8), fo, len(seq), sum(d for _, d in seq))
    sq = b''.join(struct.pack('>2B', f, d) for f, d in seq)
    hdr += sq + bytes(-len(sq) % 4)
assert len(hdr) == hdr_len
data = hdr + bytes(HT * 64 - len(hdr)) + body
data += bytes(-len(data) % 4)
with open('%s/%s_bg.bin' % (out, zone), 'wb') as f:
    f.write(b''.join(struct.pack('>H', c) for c in pal))
    f.write(data)
print('%s: %d colours (%d merged), %d tiles, %d blocks, %d bytes, %d cycling colours, %d animations' % (zone, len(colours), merged, len(tiles), len(blocks), len(data), len(cyc_entries), len(anims)))
