#!/usr/bin/env python3
"""Import Super Sonic's sprites from the CA22-style sheet
(32X/art/source/Super Sonic sheet.png).

Writes:
  artunc/Super Sonic.bin              uncompressed tiles (appended to the ROM at
                                      Mars_SuperSonicArt_Off by build.lua, DMA'd per frame)
  _maps/Super Sonic - table.asm       mappingsTableEntry lines (included at the end of Map_Sonic's table)
  _maps/Super Sonic - frames.asm      the frames' sprite mappings
  _maps/Super Sonic - DPLC.asm        Super Sonic's DPLC table (tiles relative to the art above)
  _anim/Super Sonic frames.asm        fr_ constants for the new frames

Sheet colours are mapped to Sonic's palette line 0 by role: the hair yellows go
into the four blue slots (2-5), which PalCycle_SuperSonic turns yellow.
Sloped walk/run frames (45/90/135 degrees) are rotated from the flat ones.
"""
import json, os, sys
from collections import Counter
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, '32X', 'tools'))
SHEET = os.path.join(ROOT, '32X/art/source/Super Sonic sheet.png')
FIRST = 0x58
MAXTILES = 29          # VRAM $780-$79C

BG = {(64,192,64), (128,224,128), (32,128,32), (192,0,224), (0,96,0)}
ROLE = {
    (0,0,0): 1,
    (0,0,108): 2, (0,36,216): 3, (0,72,252): 4, (36,108,252): 5,          # blue (transformation)
    (180,72,0): 2, (252,144,0): 3, (252,216,0): 4, (252,252,72): 5,       # Super hair
    (252,252,252): 6, (180,180,252): 7, (144,144,216): 8, (72,72,144): 9,  # gloves/shoes whites
    (252,180,144): 10, (216,108,72): 11,                                   # skin
    (252,0,0): 12, (144,0,0): 13, (72,0,0): 14,                           # shoes
}

# (name, sheet cell, reference normal frame, grounded)
FRAMES = []
def add(name, cell, ref, grounded=True):
    FRAMES.append(dict(name=name, cell=cell, ref=ref, grounded=grounded))
for i, c in enumerate([1,2,3,4,5,6]): add('Transform%d' % (i+1), c, 'Duck' if i == 0 else 'Stand')
for i, c in enumerate([25,26,27,28]): add('SuperStand%d' % (i+1), c, 'Stand')
for i, c in enumerate([52,53,54,55,56,57]): add('SuperWait%d' % (i+1), c, 'Stand')
add('SuperLookUp', 33, 'LookUp')
add('SuperDuck', 34, 'Duck')
# The sheet has the flat walk (36-41) and its 45-degree version (42-47), and
# the flat Super run (64-65) and its 45-degree version (48-49). The 90-degree
# group is the flat frame turned 90 degrees, the 135-degree group the
# 45-degree frame turned 90 degrees.
WALK = [36,37,38,39,40,41]; WALK45 = [42,43,44,45,46,47]
RUN = [64,65]; RUN45 = [48,49]
for g in range(4):
    for i in range(6):
        add('SuperWalk%d%d' % (g+1, i+1), (WALK if g % 2 == 0 else WALK45)[i], 'Walk1%d' % (i+1), True)
for g in range(4):
    for i in range(2):
        add('SuperRun%d%d' % (g+1, i+1), (RUN if g % 2 == 0 else RUN45)[i], 'Run11', True)
for i, c in enumerate([68,69,70,71]): add('SuperPush%d' % (i+1), c, 'Push%d' % (i+1))
for i, c in enumerate([58,59,60,61,62,63]): add('SuperBalance%d' % (i+1), c, 'Stand')
add('SuperSpring', 66, 'Spring', False)
add('SuperStop1', 50, 'Stop1'); add('SuperStop2', 51, 'Stop2')
add('SuperHang1', 78, 'Hang1', False); add('SuperHang2', 79, 'Hang2', False)
add('SuperGetAir', 82, 'GetAir')
add('SuperInjury', 80, 'Injury', False); add('SuperWaterSlide', 81, 'WaterSlide', False)
# Air drop (B while jumping): Sonic's falling sprite from the Sonic 1 Secret
# Rings disassembly (32X/art/source/Sonic fall (s1secretrings).png, 96x96,
# origin at the centre) and Super Sonic's from the sheet (cell 48).
FALL_PNG = os.path.join(ROOT, '32X/art/source/Sonic fall (s1secretrings).png')
# Spindash: Sonic's 9 CA22 spindash frames (32X/art/source/Sonic spindash
# (CA22).webp from Philip, cut into Sonic spindash (CA22).png: 9 indexed 96x96
# cells in Sonic's palette, origin at each cell's centre, bottom on the ground
# at Sonic's standing height). Super Sonic uses them too, in his colours.
SPINDASH_PNG = os.path.join(ROOT, '32X/art/source/Sonic spindash (CA22).png')
for i in range(9): add('SpinDash%d' % (i+1), None, None)

S = 128  # working canvas, origin at (S/2, S/2)

def cells():
    im = Image.open(SHEET).convert('RGB'); W, H = im.size; px = im.load()
    seen = np.zeros((H, W), bool); out = []
    for y in range(242, H):
        for x in range(W):
            if seen[y, x] or px[x, y] == (0,96,0): continue
            st = [(x, y)]; seen[y, x] = True; x0 = x1 = x; y0 = y1 = y
            while st:
                a, b = st.pop(); x0 = min(x0, a); x1 = max(x1, a); y0 = min(y0, b); y1 = max(y1, b)
                for c, d in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if 0 <= c < W and 242 <= d < H and not seen[d, c] and px[c, d] != (0,96,0):
                        seen[d, c] = True; st.append((c, d))
            if (x1-x0)*(y1-y0) > 100: out.append((x0, y0, x1, y1))
    out.sort(key=lambda c: (c[1]//20, c[0]))
    return im, out

def cell_index(im, box):
    x0, y0, x1, y1 = box; px = im.load()
    a = np.zeros((y1-y0+1, x1-x0+1), np.uint8)
    for y in range(y0, y1+1):
        for x in range(x0, x1+1):
            c = px[x, y]
            if c in BG: continue
            if c not in ROLE: raise SystemExit('unknown colour %s at %d,%d' % (c, x, y))
            a[y-y0, x-x0] = ROLE[c]
    return a

def normal_frames():
    from sonmaps_lib import load, render_index
    return load(ROOT), render_index

def place(a, dx, dy):
    """Put cell array a on the canvas with its top-left at origin+(dx,dy)."""
    c = np.zeros((S, S), np.uint8); h, w = a.shape
    c[S//2+dy:S//2+dy+h, S//2+dx:S//2+dx+w] = a
    return c

def align(a, ref, grounded):
    rm = ref > 0; h, w = a.shape
    ys, xs = np.nonzero(rm); rb = ys.max() - S//2
    am = a > 0; ab = np.nonzero(am)[0].max()
    best = None
    dys = [rb - ab] if grounded else range(-S//2+4, S//2-h-4)
    for dy in dys:
        for dx in range(-w-8, 8):
            if not (-S//2 <= dx and dx+w <= S//2 and -S//2 <= dy and dy+h <= S//2): continue
            m = np.zeros((S, S), bool); m[S//2+dy:S//2+dy+h, S//2+dx:S//2+dx+w] = am
            inter = (m & rm).sum(); uni = (m | rm).sum()
            sc = inter / uni
            if best is None or sc > best[0]: best = (sc, dx, dy)
    return best

def align_upper(a, ref):
    rm = ref > 0; h, w = a.shape; best = None
    for dy in range(-40, -4):
        for dx in range(-w-8, 8):
            if not (-S//2 <= dx and dx+w <= S//2 and -S//2 <= dy and dy+h <= S//2): continue
            m = np.zeros((S, S), bool); m[S//2+dy:S//2+dy+h, S//2+dx:S//2+dx+w] = a > 0
            m[S//2+2:, :] = False
            sc = (m & rm).sum() / max((m | rm).sum(), 1)
            if best is None or sc > best[0]: best = (sc, dx, dy)
    return best

# ---- RotSprite-style rotation ----
def scale2x(a):
    h, w = a.shape
    p = np.pad(a, 1, mode='edge')
    P = p[1:-1, 1:-1]; A = p[:-2, 1:-1]; B = p[1:-1, 2:]; C = p[1:-1, :-2]; D = p[2:, 1:-1]
    o = np.zeros((h*2, w*2), a.dtype)
    o[0::2, 0::2] = np.where((C == A) & (C != D) & (A != B), A, P)
    o[0::2, 1::2] = np.where((A == B) & (A != C) & (B != D), B, P)
    o[1::2, 0::2] = np.where((D == C) & (D != B) & (C != A), C, P)
    o[1::2, 1::2] = np.where((B == D) & (B != A) & (D != C), D, P)
    return o

def rotate(c, deg):
    """Rotate canvas c (origin at centre) by deg degrees counter-clockwise."""
    if deg % 90 == 0:
        return np.rot90(c, deg // 90).copy()
    big = scale2x(scale2x(scale2x(c)))
    im = Image.fromarray(big, 'L').rotate(deg, resample=Image.NEAREST, center=(S*4, S*4))
    big = np.array(im)
    return big[4::8, 4::8].copy()

# ---- tile/piece encoding ----
def encode(c):
    """Return (tiles list of 8x8 arrays, pieces [(x,y,w,h,tileidx)]) for canvas c."""
    ys, xs = np.nonzero(c)
    if len(ys) == 0: return [], []
    best = None
    for oy in range(8):
        for ox in range(8):
            y0 = ys.min() - oy; x0 = xs.min() - ox
            gh = (ys.max() - y0) // 8 + 1; gw = (xs.max() - x0) // 8 + 1
            occ = np.zeros((gh, gw), bool)
            for ty in range(gh):
                for tx in range(gw):
                    blk = c[max(y0+ty*8,0):y0+ty*8+8, max(x0+tx*8,0):x0+tx*8+8]
                    occ[ty, tx] = blk.any()
            n = occ.sum()
            if best is None or n < best[0]: best = (n, x0, y0, occ)
    n, x0, y0, occ = best
    occ = occ.copy(); pieces = []
    gh, gw = occ.shape
    while occ.any():
        bestr = None
        for ty in range(gh):
            for tx in range(gw):
                if not occ[ty, tx]: continue
                for h in range(1, 5):
                    for w in range(1, 5):
                        if ty+h > gh or tx+w > gw: continue
                        if not occ[ty:ty+h, tx:tx+w].all(): continue
                        if bestr is None or w*h > bestr[0]: bestr = (w*h, tx, ty, w, h)
        _, tx, ty, w, h = bestr
        occ[ty:ty+h, tx:tx+w] = False
        pieces.append((tx, ty, w, h))
    pieces.sort(key=lambda p: (p[1], p[0]))
    tiles = []; out = []
    for tx, ty, w, h in pieces:
        out.append((x0 + tx*8 - S//2, y0 + ty*8 - S//2, w, h, len(tiles)))
        for cx in range(w):          # column-major inside a piece
            for cy in range(h):
                Y = y0 + (ty+cy)*8; X = x0 + (tx+cx)*8
                t = np.zeros((8, 8), np.uint8)
                src = c[max(Y,0):Y+8, max(X,0):X+8]
                t[max(-Y,0):max(-Y,0)+src.shape[0], max(-X,0):max(-X,0)+src.shape[1]] = src
                tiles.append(t)
    return tiles, out

def tilebytes(t):
    return bytes((int(t[y, x]) << 4) | int(t[y, x+1]) for y in range(8) for x in range(0, 8, 2))

def hx(v):
    return ('-$%X' % -v) if v < 0 else ('$%X' % v)

def main():
    im, cs = cells()
    (mo, mf, do, df, art, P), render_index = normal_frames()
    names = {n[3:]: i for i, n in enumerate(mo)}
    canv = {}; report = []
    flat = {}
    for f in FRAMES:
        if f['cell'] is None:	# ready-made canvas
            if f['name'].startswith('SpinDash'):
                k = int(f['name'][8:]) - 1
                a = np.array(Image.open(SPINDASH_PNG))[:, k*96:(k+1)*96]
            else:
                a = np.array(Image.open(FALL_PNG))
            c = np.zeros((S, S), np.uint8)
            c[S//2-48:S//2+48, S//2-48:S//2+48] = a
            canv[f['name']] = c; report.append((f['name'], 0, '-', 1.0, 0, 0)); continue
        a = cell_index(im, cs[f['cell']])
        ref = render_index(names[f['ref']], mo, mf, do, df, art, S)
        key = (f['cell'], f['ref'])
        if f['name'] == 'SuperFall':	# line up with normal Sonic's falling sprite
            sc, dx, dy = align(a, canv['Fall'], False)
            flat[key] = (place(a, dx, dy), sc, dx, dy)
        if key not in flat and (f['cell'] in WALK45 or f['cell'] in RUN45):
            # 45-degree frames: match the flat frame turned 45 degrees
            base = (WALK[WALK45.index(f['cell'])] if f['cell'] in WALK45 else RUN[RUN45.index(f['cell'])])
            r45 = rotate(flat[(base, f['ref'])][0], 45)
            sc, dx, dy = align(a, r45, False)
            flat[key] = (place(a, dx, dy), sc, dx, dy)
        if key not in flat:
            sc, dx, dy = align(a, ref, f['grounded'])
            flat[key] = (place(a, dx, dy), sc, dx, dy)
        c, sc, dx, dy = flat[key]
        g = int(f['name'][9]) - 1 if f['name'].startswith('SuperWalk') else 0
        if f['name'].startswith('SuperRun'): g = int(f['name'][8]) - 1
        if g >= 2: c = rotate(c, 90)	# groups 3 and 4: groups 1 and 2 turned 90 degrees
        canv[f['name']] = c
        report.append((f['name'], f['cell'], f['ref'], round(sc, 2), dx, dy))
    artb = bytearray(); maps = []; dplc = []; tot = 0
    for f in FRAMES:
        tiles, pieces = encode(canv[f['name']])
        if len(tiles) > MAXTILES:
            print('WARNING: %s uses %d tiles (max %d)' % (f['name'], len(tiles), MAXTILES))
        start = len(artb) // 32
        for t in tiles: artb += tilebytes(t)
        maps.append(pieces)
        ent = []; n = len(tiles); s = start
        while n > 0:
            k = min(16, n); ent.append((k, s)); s += k; n -= k
        dplc.append(ent)
        f['ntiles'] = len(tiles); f['npieces'] = len(pieces)
    open(os.path.join(ROOT, 'artunc/Super Sonic.bin'), 'wb').write(artb)
    with open(os.path.join(ROOT, '_maps/Super Sonic - table.asm'), 'w') as o:
        o.write('; Super Sonic frames ($%X up), generated by 32X/tools/import_super_sonic.py\n' % FIRST)
        for f in FRAMES: o.write('\tmappingsTableEntry.w MS_%s\n' % f['name'])
    with open(os.path.join(ROOT, '_maps/Super Sonic - frames.asm'), 'w') as o:
        o.write('; Super Sonic sprite mappings, generated by 32X/tools/import_super_sonic.py\n\n')
        for f, pieces in zip(FRAMES, maps):
            o.write('MS_%s:\tspriteHeader\n' % f['name'])
            for x, y, w, h, t in pieces:
                o.write('\tspritePiece\t%s, %s, %d, %d, %s, 0, 0, 0, 0\n' % (hx(x), hx(y), w, h, hx(t)))
            o.write('MS_%s_End\n\n' % f['name'])
        o.write('\teven\n')
    with open(os.path.join(ROOT, '_maps/Super Sonic - DPLC.asm'), 'w') as o:
        o.write('; Super Sonic DPLCs (tiles in artunc/Super Sonic.bin), generated by 32X/tools/import_super_sonic.py\n')
        o.write('SuperSonicDynPLC_internal:\tmappingsTable\n')
        for f in FRAMES: o.write('\tmappingsTableEntry.w\tSSonPLC_%s\n' % f['name'])
        o.write('\n')
        for f, ent in zip(FRAMES, dplc):
            o.write('SSonPLC_%s:\tdplcHeader\n' % f['name'])
            for k, s in ent: o.write('\tdplcEntry\t%s, %s\n' % (hx(k), hx(s)))
            o.write('SSonPLC_%s_End\n\n' % f['name'])
        o.write('\teven\n')
    with open(os.path.join(ROOT, '_anim/Super Sonic frames.asm'), 'w') as o:
        o.write('; Super Sonic frame IDs, generated by 32X/tools/import_super_sonic.py\n')
        o.write('fr_SuperFirst:\tequ $%X\n' % FIRST)
        for i, f in enumerate(FRAMES): o.write('fr_%s:\tequ $%X\n' % (f['name'], FIRST + i))
    for r, f in zip(report, FRAMES):
        print('%-16s cell %2d ref %-10s iou %.2f off %4d,%4d  tiles %2d pieces %d' % (r + (f['ntiles'], f['npieces'])))
    print('frames %d, art %d bytes, last frame $%X' % (len(FRAMES), len(artb), FIRST + len(FRAMES) - 1))
    if os.environ.get('PREVIEW'):
        preview(canv, P, os.environ['PREVIEW'])

def preview(canv, P, path, cols=12):
    from PIL import ImageDraw
    pal = np.array([(0,0,0)] + list(P[1:]), np.uint8)
    # Super palette for slots 2-5
    sup = np.array(pal); sup[2] = (182,72,0); sup[3] = (255,145,0); sup[4] = (255,218,0); sup[5] = (255,255,72)
    names = list(canv); n = len(names); Z = 80
    out = Image.new('RGB', (cols*Z, ((n+cols-1)//cols)*(Z+10)), (40,140,40)); d = ImageDraw.Draw(out)
    for i, nm in enumerate(names):
        c = canv[nm][S//2-Z//2:S//2+Z//2, S//2-Z//2:S//2+Z//2]
        p = sup if not nm.startswith('Transform') else pal
        rgb = p[c]; m = c > 0
        tile = np.full((Z, Z, 3), (40,140,40), np.uint8); tile[m] = rgb[m]
        tile[Z//2, :, :] = np.where(m[Z//2, :, None], tile[Z//2], (20,90,20))
        tile[:, Z//2, :] = np.where(m[:, Z//2, None], tile[:, Z//2], (20,90,20))
        X = (i % cols)*Z; Y = (i//cols)*(Z+10)
        out.paste(Image.fromarray(tile), (X, Y+10)); d.text((X+1, Y), nm[5:] if nm.startswith('Super') else nm, fill=(255,255,255))
    out.resize((out.size[0]*2, out.size[1]*2), Image.NEAREST).save(path)

if __name__ == '__main__':
    main()
    # Super Sonic draws with palette line 1: refresh the recoloured copies
    import subprocess
    subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_super_line1.py')], check=True)
