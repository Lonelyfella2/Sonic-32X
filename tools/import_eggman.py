#!/usr/bin/env python3
"""Put the restyled Dr. Eggman sprite sheet (32X/art/source/Eggman sheet.png)
into the game's Eggman art, keeping every object's mappings layout.

Run from the repository root (after git checkout of the files it rewrites):
  python3 32X/tools/import_eggman.py

Cells are found on the sheet as blocks of its cell colours; the sheet faces
the other way from the game's art, so each cell is mirrored. Which cell goes
to which frame is listed below (cell numbers: top to bottom, left to right).
"""
import sys, os, json
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from import_sprite_sheet import Art, repaint, c2rgb, mask_of

SHEET = '32X/art/source/Eggman sheet.png'
BG = {(64, 192, 64), (191, 0, 255), (255, 99, 223), (0, 96, 0)}

def pal(path, line=0):
    d = open(path, 'rb').read()
    return [c2rgb(d[(line * 16 + i) * 2] << 8 | d[(line * 16 + i) * 2 + 1]) for i in range(16)]
PALS = {0: pal('palette/Sonic.bin'), 1: pal('palette/Green Hill Zone.bin')}
STABLE = {0: list(range(1, 16)), 1: [1, 6, 7, 8, 9, 12, 13, 14, 15]}

im = Image.open(SHEET).convert('RGB'); W, H = im.size; px = im.load()
def find_cells(y0=182):
    seen = set(); boxes = []
    for y in range(y0, H):
        for x in range(W):
            if (x, y) in seen or px[x, y] == (0, 96, 0): continue
            st = [(x, y)]; seen.add((x, y)); x0 = x1 = x; ya = yb = y
            while st:
                a, b = st.pop()
                x0 = min(x0, a); x1 = max(x1, a); ya = min(ya, b); yb = max(yb, b)
                for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if y0 <= q[1] < H and 0 <= q[0] < W and q not in seen and px[q] != (0, 96, 0):
                        seen.add(q); st.append(q)
            if (x1 - x0) * (yb - ya) > 20: boxes.append((x0, ya, x1 + 1, yb + 1))
    boxes.sort(key=lambda b: (b[1] // 20, b[0]))
    return boxes
CELLS = find_cells()
def cell(n, flip=True):
    c = im.crop(CELLS[n])
    return c.transpose(Image.FLIP_LEFT_RIGHT) if flip else c

def face_offset(ship_cell, ship_off, face_cell):
    """where a face cell sits on the ship cell: most equal non-background pixels"""
    sp = ship_cell.load(); fp = face_cell.load(); fm = mask_of(face_cell, BG)
    best = None
    for oy in range(-30, ship_cell.size[1]):
        for ox in range(-20, ship_cell.size[0]):
            v = 0
            for x, y in fm:
                X, Y = x + ox, y + oy
                if 0 <= X < ship_cell.size[0] and 0 <= Y < ship_cell.size[1] and sp[X, Y] == fp[x, y]: v += 1
            if best is None or v > best[0]: best = (v, ox, oy)
    return (ship_off[0] + best[1], ship_off[1] + best[2])

if __name__ == '__main__':
    print('Boss ship and faces (Map_Eggman, Boss - Main.nem, exhaust flame):')
    art = Art([(0, 'artnem/Boss - Main.nem'), (0x12A, 'artnem/Boss - Exhaust Flame.nem')])
    # the ship first, to know where it sits; the faces go where they match it
    from import_sprite_sheet import parse_maps, frame_pixels, align
    order, frames, _ = parse_maps('_maps/Eggman.asm')
    cov = frame_pixels(frames['.ship'])
    old = {p for p, ls in cov.items() if any(art.get(k)[i] for _, k, i in ls)}
    ship = cell(20); sm = mask_of(ship, BG)
    g = (min(x for x, y in old) - min(x for x, y in sm), min(y for x, y in old) - min(y for x, y in sm))
    sc, sx, sy = align(sm, old, g)
    print('  ship overlap %.2f at %d,%d' % (sc, sx, sy))
    jobs = {'.ship': (ship, (sx, sy))}
    for fr, n in (('.facenormal1', 22), ('.facenormal2', 27), ('.facelaugh1', 23), ('.facelaugh2', 28),
                  ('.facehit', 24), ('.facepanic', 26), ('.facedefeat', 25)):
        jobs[fr] = (cell(n), face_offset(ship, (sx, sy), cell(n)))
    jobs['.flame1'] = (cell(16), None)
    jobs['.flame2'] = (cell(17), None)
    repaint('_maps/Eggman.asm', art, PALS, 0, jobs, BG, STABLE, lines_choice=(0, 1))
    art.save()

    print('Eggman on foot (Map_SEgg, Boss - Eggman in SBZ2 & FZ.nem):')
    art = Art([(0, 'artnem/Boss - Eggman in SBZ2 & FZ.nem')])
    jobs = {fr: (cell(n), None) for fr, n in (('.stand', 0), ('.laugh1', 1), ('.laugh2', 2), ('.surprise', 3),
            ('.starjump', 4), ('.intube', 6), ('.running1', 7), ('.jump2', 8), ('.running2', 9), ('.jump1', 10),
            )}
    # the cell is the glass only: line it up with the old glass piece (the
    # frame's first) and leave the seat as it is
    order, frames, _ = parse_maps('_maps/Eggman - Scrap Brain 2.asm')
    cov = frame_pixels(frames['.cockpit'][:1])
    old = {p for p, ls in cov.items() if any(art.get(k)[i] for _, k, i in ls)}
    gl = cell(19); gm = mask_of(gl, BG)
    sc, gx, gy = align(gm, old, (min(x for x, y in old) - min(x for x, y in gm), max(y for x, y in old) - max(y for x, y in gm)))
    print('  .cockpit       glass overlap %.2f at %d,%d' % (sc, gx, gy))
    jobs['.cockpit'] = (gl, (gx, gy), True)
    repaint('_maps/Eggman - Scrap Brain 2.asm', art, PALS, 0, jobs, BG, STABLE, lines_choice=(0, 1))
    art.save()

    print('Boss items (Map_BossItems, Boss - Weapons.nem):')
    art = Art([(0, 'artnem/Boss - Weapons.nem')])
    jobs = {fr: (cell(n), None) for fr, n in (('.chainanchor1', 32), ('.chainanchor2', 33), ('.pipe', 34),
            ('.spike', 35), ('.widepipe', 36))}
    repaint('_maps/Boss Items.asm', art, PALS, 0, jobs, BG, STABLE, lines_choice=(0, 1))
    art.save()

    print('Eggman on the TRY AGAIN screen (Map_EEgg, Ending - Try Again.nem):')
    art = Art([(0, 'artnem/Ending - Try Again.nem')])
    jobs = {'M_EEgg_Try1': (cell(11, False), None), 'M_EEgg_Try2': (cell(12, False), None),
            'M_EEgg_Try3': (cell(11), None), 'M_EEgg_Try4': (cell(12), None)}
    repaint('_maps/Try Again & End Eggman.asm', art, {0: pal('palette/Ending.bin')}, 0, jobs, BG, STABLE)
    art.save()
