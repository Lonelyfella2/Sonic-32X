#!/usr/bin/env python3
"""Repaint an object's existing sprite tiles from a sprite sheet.

The object's mappings (piece layout, which tiles each frame uses, which
pieces overlap) stay as they are; only the pixels of its tiles change, so
VRAM use and the object code are untouched. For every frame, the sheet's
sprite is lined up with the old frame (best overlap of the two silhouettes,
or a fixed offset), and each pixel of the frame votes for the colour of the
tile pixel that shows there (the top-most piece with a pixel there; where
the new sprite has a pixel and the old one none, the top-most piece that
covers that spot). Tiles that several frames share get the colour most
frames want. A few rounds settle overlapping pieces (Eggman's faces over
his head, for instance).

Colours: each piece group (pieces that share tiles) is drawn with one
palette line: the line the old mappings gave it, or (with lines=0,1) the
one of those that fits the new pixels best; the piece palette bits in the
mappings are rewritten to match. Within a line only the colours listed in
STABLE are used (the ones that are the same in every zone).

Used by 32X/tools/import_eggman.py, which holds the frame list.
"""
import re, os, sys
from collections import Counter, defaultdict
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_decode, nem_encode

def c2rgb(c): return ((c & 0xE) * 18, ((c >> 4) & 0xE) * 18, ((c >> 8) & 0xE) * 18)

def d2(a, b):
    dr, dg, db = (x - y for x, y in zip(a, b))
    dy = 0.299 * dr + 0.587 * dg + 0.114 * db
    return dy * dy + 3 * ((dr - dy) ** 2 + (dg - dy) ** 2 + (db - dy) ** 2)

def num(s):
    s = s.strip(); neg = s.startswith('-'); s = s.lstrip('-')
    v = int(s[1:], 16) if s.startswith('$') else int(s)
    return -v if neg else v

PIECE = re.compile(r'^(\s*spritePiece\s+)([^;\n]*?)(\s*(;.*)?)$', re.M)

def parse_maps(path):
    """-> (order of frame labels, {label: [piece fields...]}, source text)"""
    src = open(path).read()
    order = re.findall(r'mappingsTableEntry\.\w\s+(\.?\w+)', src)
    frames, cur = {}, None
    for line in src.splitlines():
        m = re.match(r'^(\.?\w+):\s*spriteHeader', line)
        if m: cur = m.group(1); frames[cur] = []; continue
        m = re.match(r'\s*spritePiece\s+([^;]*)', line)
        if m and cur is not None:
            frames[cur].append([num(x) for x in m.group(1).split(',')])
    return order, frames, src

def frame_pixels(pieces, tile_line=None):
    """Every (X, Y) a frame's pieces cover -> [(piece index, tile, pixel)],
    top-most piece first (the first piece of a frame is drawn on top)."""
    cov = defaultdict(list)
    for pi, (x, y, w, h, t, xf, yf, pl, pri) in enumerate(pieces):
        for cx in range(w):
            for cy in range(h):
                k = t + cx * h + cy
                for py in range(8):
                    for px in range(8):
                        dx = (w - 1 - cx if xf else cx) * 8 + (7 - px if xf else px)
                        dy = (h - 1 - cy if yf else cy) * 8 + (7 - py if yf else py)
                        cov[(x + dx, y + dy)].append((pi, k, py * 8 + px))
    return cov

class Art:
    """Tiles from one or more Nemesis files, by mappings tile number."""
    def __init__(self, parts):          # [(first tile number, path)]
        self.parts = []
        for first, path in parts:
            a = nem_decode(open(path, 'rb').read())
            tiles = [[(a[k * 32 + i // 2] >> (4 if i % 2 == 0 else 0)) & 15 for i in range(64)] for k in range(len(a) // 32)]
            self.parts.append([first, path, tiles])
    def get(self, k):
        for first, path, tiles in self.parts:
            if first <= k < first + len(tiles): return tiles[k - first]
        return None
    def set(self, k, pix):
        for p in self.parts:
            if p[0] <= k < p[0] + len(p[2]): p[2][k - p[0]] = pix; return
    def save(self):
        for first, path, tiles in self.parts:
            out = bytearray()
            for t in tiles:
                b = bytearray(32)
                for i, v in enumerate(t): b[i // 2] |= v << (4 if i % 2 == 0 else 0)
                out += b
            open(path, 'wb').write(nem_encode(bytes(out)))

def mask_of(img, bg):
    w, h = img.size; px = img.load()
    return {(x, y) for y in range(h) for x in range(w) if px[x, y] not in bg}

def align(cell_mask, old_mask, guess, r=10):
    """offset (ox, oy) of the cell's top-left in frame coordinates that best
    overlaps the old frame's silhouette"""
    best = None
    for oy in range(guess[1] - r, guess[1] + r + 1):
        for ox in range(guess[0] - r, guess[0] + r + 1):
            s = {(x + ox, y + oy) for x, y in cell_mask}
            v = len(s & old_mask) / max(1, len(s | old_mask))
            if best is None or v > best[0]: best = (v, ox, oy)
    return best

def repaint(maps_path, art, palettes, base_line, jobs, bg, stable, lines_choice=None, rounds=4, log=print):
    """jobs: {frame label: (cell image RGB, (ox, oy) or None[, clip])};
    with clip, only the spots inside the cell's box change (the rest of the
    old frame stays, for cells that show only part of a frame).
    palettes: {line: [16 RGB]}. stable: {line: [usable indices]}.
    lines_choice: None (keep the mappings' lines) or a tuple of lines a piece
    group may use. Rewrites the mappings' piece palettes and the art."""
    order, frames, src = parse_maps(maps_path)
    covs = {f: frame_pixels(frames[f]) for f in frames}
    # line of each piece group (pieces sharing tiles)
    par = {}
    def find(a):
        while par.setdefault(a, a) != a: a = par[a]
        return a
    for f, ps in frames.items():
        for pi, (x, y, w, h, t, xf, yf, pl, pri) in enumerate(ps):
            ks = [t + i for i in range(w * h)]
            for k in ks[1:]: par[find(k)] = find(ks[0])
            find(ks[0])
    tile_line = {}
    for f, ps in frames.items():
        for (x, y, w, h, t, xf, yf, pl, pri) in ps:
            for i in range(w * h): tile_line.setdefault(find(t + i), Counter())[(base_line + pl) & 3] += 1
    group_line = {g: c.most_common(1)[0][0] for g, c in tile_line.items()}

    # line up each frame's cell with the old frame
    targets = {}; boxes = {}
    for f, job in jobs.items():
        cell, off = job[0], job[1]
        cm = mask_of(cell, bg)
        old = {p for p, layers in covs[f].items() if any(art.get(k) and art.get(k)[i] for _, k, i in layers)}
        if off is None:
            cx0 = min(x for x, y in cm); cy0 = min(y for x, y in cm)
            ox0 = min(x for x, y in old) - cx0; oy0 = min(y for x, y in old) - cy0
            cx1 = max(x for x, y in cm); ox1 = max(x for x, y in old) - cx1
            score, ox, oy = align(cm, old, ((ox0 + ox1) // 2, oy0))
            log('  %-14s overlap %.2f at %d,%d' % (f, score, ox, oy))
        else:
            ox, oy = off
        px = cell.load()
        targets[f] = {(x + ox, y + oy): px[x, y] for x, y in cm}
        if len(job) > 2 and job[2]: boxes[f] = (ox, oy, ox + cell.size[0], oy + cell.size[1])

    # choose lines per piece group (by the new pixels the group shows)
    def nearest(c, line):
        return min(stable[line], key=lambda i: d2(c, palettes[line][i]))
    if lines_choice:
        err = defaultdict(lambda: Counter())
        for f, tg in targets.items():
            for p, c in tg.items():
                layers = covs[f].get(p)
                if not layers: continue
                g = find(layers[0][1])
                for l in lines_choice:
                    err[g][l] += d2(c, palettes[l][nearest(c, l)])
        for g, e in err.items():
            group_line[g] = min(lines_choice, key=lambda l: (e[l], l != group_line[g]))
    qcache = {}
    def q(c, line):
        if (c, line) not in qcache: qcache[(c, line)] = nearest(c, line)
        return qcache[(c, line)]

    cur = {}
    def get(k):
        if k not in cur:
            t = art.get(k); cur[k] = list(t) if t else None
        return cur[k]
    lost = Counter()
    for rnd in range(rounds):
        votes = defaultdict(Counter)
        lost = Counter()
        for f, tg in targets.items():
            cov = covs[f]
            bx = boxes.get(f)
            for p in set(cov) | set(tg):
                if bx and not (bx[0] <= p[0] < bx[2] and bx[1] <= p[1] < bx[3]): continue
                layers = [(pi, k, i) for pi, k, i in cov.get(p, []) if get(k) is not None]
                c = tg.get(p)
                if not layers:
                    if c is not None: lost[f] += 1
                    continue
                if c is None:
                    for pi, k, i in layers: votes[(k, i)][0] += 1
                    continue
                vis = next((n for n, (pi, k, i) in enumerate(layers) if get(k)[i]), None)
                if vis is None: vis = 0
                for n, (pi, k, i) in enumerate(layers):
                    if n < vis: votes[(k, i)][0] += 1
                    elif n == vis:
                        votes[(k, i)][q(c, group_line[find(k)])] += 2
        changed = 0
        for (k, i), v in votes.items():
            nv = v.most_common(1)[0][0]
            if get(k)[i] != nv: cur[k][i] = nv; changed += 1
        log('  round %d: %d tile pixels changed' % (rnd + 1, changed))
        if not changed: break
    for k, t in cur.items():
        if t is not None: art.set(k, t)
    # rewrite piece palette bits
    def fix(m):
        a = [x.strip() for x in m.group(2).split(',')]
        t = num(a[4])
        l = group_line.get(find(t))
        if l is not None: a[7] = str((l - base_line) & 3)
        return m.group(1) + ', '.join(a) + m.group(3)
    new_src = PIECE.sub(fix, src)
    open(maps_path, 'w').write(new_src)
    for f in jobs:
        if lost[f]: log('  %-14s %d new pixels fall outside the old pieces (not drawn)' % (f, lost[f]))
    return lost
