"""Seven Chaos Emeralds, from Philip's Sonic 3 sheet
(32X/art/source/Chaos emeralds (S3).png).

Emerald numbers are Sonic 1's: 0 blue, 1 yellow, 2 pink, 3 green, 4 red,
5 grey, 6 cyan (the new seventh one).

Writes:
  32X/sh2/emerald_ss.bin        special stage frames (14 sizes, shade 1-5),
                                read by the SH-2 at Mars_SSEmeralds_Off
  32X/sh2/emerald_ss_pal.h      each emerald's 5 shades for ss.c
  artnem/Special Result Emeralds.nem + _maps/SS Result Chaos Emeralds.asm
  palette/Special Stage Results.bin (lines 1-3: the tally emeralds' colours)
  artnem/Ending - Emeralds.nem       good ending (cutscene emeralds)
  artnem/Ending - Emeralds (Try Again).nem   bad ending (juggled emeralds)
  _maps/Ending Sequence Emeralds.asm
"""
import os, sys, struct
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, '32X', 'tools'))
import segacomp

SHEET = os.path.join(ROOT, '32X/art/source/Chaos emeralds (S3).png')
im = np.array(Image.open(SHEET).convert('RGB')).astype(int)
BOX = (84, 109, 142)

def crop(y, x, w, h):
    return im[y:y+h, x:x+w]

def md(c):            # MD BGR word -> rgb (as the sheet writes it)
    return ((c >> 1) & 7) * 36, ((c >> 5) & 7) * 36, ((c >> 9) & 7) * 36
def to_md(rgb):
    r, g, b = [min(7, (v + 18) // 36) for v in rgb]
    return (b << 9) | (g << 5) | (r << 1)

def tiles_of(idx, w, h):
    """idx: h x w array of colour indices -> 4bpp tiles, column-major (VDP order)."""
    out = b''
    for tx in range(w // 8):
        for ty in range(h // 8):
            for y in range(8):
                row = idx[ty*8+y, tx*8:tx*8+8]
                out += bytes((int(row[i]) << 4) | int(row[i+1]) for i in range(0, 8, 2))
    return out

def quant(px, pal):
    """px: rgb block; pal: {index: rgb}; box colour -> 0."""
    h, w, _ = px.shape
    idx = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            c = tuple(px[y, x])
            if c == BOX or c == (149, 177, 200): continue
            best = min(pal, key=lambda k: sum((a - b) ** 2 for a, b in zip(pal[k], c)))
            idx[y, x] = best
    return idx

# ---------------------------------------------------------------- special stage
SS_ROW = {0: 661, 1: 533, 2: 597, 3: 469, 4: 789, 5: 725, 6: 853}   # sheet row of each emerald
SS_BOXES = [(0, 23, 32), (0, 63, 32), (4, 103, 24), (4, 135, 24), (4, 167, 24), (4, 199, 24),
            (40, 63, 16), (40, 87, 16), (40, 111, 16), (40, 135, 16),
            (44, 159, 8), (44, 175, 8), (44, 191, 8), (44, 207, 8)]
def ss_ramp(row):
    return [tuple(im[row + 6, 231 + i*8 + 3]) for i in range(5)]

def ss_frames():
    row = SS_ROW[3]                     # shapes from the green row
    ramp = ss_ramp(row)
    frames = []
    for dy, x, s in SS_BOXES:
        px = crop(row + dy, x, s, s)
        m = ~np.all(px == BOX, axis=2)
        ys, xs = np.nonzero(m)
        px = px[ys.min():ys.max()+1, xs.min():xs.max()+1]
        h, w, _ = px.shape
        idx = np.zeros((h, w), np.uint8)
        for yy in range(h):
            for xx in range(w):
                c = tuple(px[yy, xx])
                if c == BOX: continue
                idx[yy, xx] = 1 + min(range(5), key=lambda k: sum((a - b) ** 2 for a, b in zip(ramp[k], c)))
        frames.append(idx)
    frames.sort(key=lambda f: -f.shape[0])
    return frames

def write_ss():
    frames = ss_frames()
    hdr = struct.pack('>H', len(frames)); body = b''
    base = 2 + 6 * len(frames)
    for f in frames:
        hdr += struct.pack('>BBI', f.shape[1], f.shape[0], base + len(body))
        body += f.tobytes()
    open(os.path.join(ROOT, '32X/sh2/emerald_ss.bin'), 'wb').write(hdr + body)
    with open(os.path.join(ROOT, '32X/sh2/emerald_ss_pal.h'), 'w') as o:
        o.write('/* made by 32X/tools/import_emeralds.py: each emerald\'s 5 shades (white..darkest), 0-31 rgb */\n')
        o.write('static const uint8_t emerald_shades[7][5][3] = {\n')
        for e in range(7):
            o.write('    {' + ', '.join('{%d, %d, %d}' % tuple(min(31, v * 31 // 252) for v in c) for c in ss_ramp(SS_ROW[e])) + '},\n')
        o.write('};\n')
    print('special stage frames', [f.shape for f in frames])

# ---------------------------------------------------------------- results screen
TALLY = {0: (354, 39), 1: (378, 55), 2: (378, 87), 3: (354, 71), 4: (378, 23), 5: (354, 103), 6: (378, 119)}
TALLY_LINE = {0: 1, 1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2}

def write_results():
    palpath = os.path.join(ROOT, 'palette/Special Stage Results.bin')
    pal = bytearray(open(palpath, 'rb').read())
    lines = {1: [0x000, 0xEEE], 2: [0x000, 0xEEE], 3: [0x000] * 2}
    pieces = []; art = b''
    for e in range(7):
        y, x = TALLY[e]; px = crop(y, x, 16, 16); ln = TALLY_LINE[e]
        cols = sorted({tuple(c) for c in px.reshape(-1, 3)} - {BOX, (252, 252, 252)})
        cmap = {1: (252, 252, 252)}
        for c in cols:
            lines[ln].append(to_md(c)); cmap[len(lines[ln]) - 1] = c
        idx = quant(px, cmap)
        pieces.append((len(art) // 32, ln)); art += tiles_of(idx, 16, 16)
    for ln in (1, 2, 3):
        L = (lines[ln] + [0] * 16)[:16]
        assert len(lines[ln]) <= 16, lines[ln]
        for i, c in enumerate(L): struct.pack_into('>H', pal, ln * 32 + i * 2, c)
    open(palpath, 'wb').write(pal)
    open(os.path.join(ROOT, 'artnem/Special Result Emeralds.nem'), 'wb').write(segacomp.nem_encode(art))
    with open(os.path.join(ROOT, '_maps/SS Result Chaos Emeralds.asm'), 'w') as o:
        o.write('; ---------------------------------------------------------------------------\n'
                '; Sprite mappings - chaos emeralds from the special stage results screen\n'
                '; (Sonic 3 tally emeralds; 32X/tools/import_emeralds.py)\n'
                '; ---------------------------------------------------------------------------\n'
                'Map_SSRC_internal:\tmappingsTable\n')
        for e in range(8): o.write('\tmappingsTableEntry.w\tM_SSRC_%d\n' % e)
        o.write('\n')
        for e, (t, ln) in enumerate(pieces):
            o.write('M_SSRC_%d:\tspriteHeader\n\tspritePiece\t-8, -8, 2, 2, $%X, 0, 0, %d, 0\nM_SSRC_%d_End\n\n' % (e, t, ln, e))
        o.write('M_SSRC_7:\tspriteHeader\t; blank frame\nM_SSRC_7_End\n\n\teven\n')
    print('results', len(art) // 32, 'tiles')

# ---------------------------------------------------------------- endings
# Ending palette lines that hold each emerald's colours
END_PAL = os.path.join(ROOT, 'palette/Ending.bin')
END_LINE = {0: 0, 1: 2, 2: 1, 3: 2, 4: 0, 5: 0, 6: 2}
END_USE = {  # palette indices each emerald may use (on its line)
    0: [2, 3, 4, 5, 6, 1], 1: [3, 4, 5, 6, 7, 2], 2: [2, 3, 4, 5, 6, 1],
    3: [12, 13, 14, 15, 2, 1], 4: [12, 13, 14, 6, 1], 5: [6, 7, 8, 9, 1], 6: [8, 9, 10, 11, 2, 1]}
CUT = {0: (232, 23), 1: (210, 28), 2: (210, 68), 3: (200, 48), 4: (249, 37), 5: (232, 73), 6: (249, 59)}
BAD = {0: (309, 23), 1: (287, 28), 2: (287, 68), 3: (277, 48), 4: (326, 37), 5: (309, 73), 6: (326, 59)}

def write_endings():
    epal = open(END_PAL, 'rb').read()
    line = lambda ln: {i: md(struct.unpack_from('>H', epal, ln * 32 + i * 2)[0]) for i in range(16)}
    old = segacomp.nem_decode(open(os.path.join(ROOT, 'artnem/Ending - Emeralds.nem'), 'rb').read())
    for name, src in (('Ending - Emeralds.nem', CUT), ('Ending - Emeralds (Try Again).nem', BAD)):
        art = old[:4 * 32]              # frame 0 keeps Sonic 1's 2x2 (unused)
        for e in range(7):
            y, x = src[e]; L = line(END_LINE[e])
            idx = quant(crop(y, x, 8, 8), {i: L[i] for i in END_USE[e]})
            art += tiles_of(idx, 8, 8)
        open(os.path.join(ROOT, 'artnem', name), 'wb').write(segacomp.nem_encode(art))
    with open(os.path.join(ROOT, '_maps/Ending Sequence Emeralds.asm'), 'w') as o:
        o.write('; ---------------------------------------------------------------------------\n'
                '; Sprite mappings - chaos emeralds on the ending sequence and TRY AGAIN\n'
                '; (Sonic 3 emeralds; 32X/tools/import_emeralds.py). Frame 1+n = emerald n.\n'
                '; ---------------------------------------------------------------------------\n'
                'Map_ECha_internal:\tmappingsTable\n')
        for f in range(8): o.write('\tmappingsTableEntry.w\tM_ECha_%d\n' % f)
        o.write('\nM_ECha_0:\tspriteHeader\n\tspritePiece\t-8, -8, 2, 2, 0, 0, 0, 0, 0\nM_ECha_0_End\n\n')
        for e in range(7):
            o.write('M_ECha_%d:\tspriteHeader\n\tspritePiece\t-4, -4, 1, 1, %d, 0, 0, %d, 0\nM_ECha_%d_End\n\n' % (e + 1, 4 + e, END_LINE[e], e + 1))
        o.write('\teven\n')
    print('endings written')

def preview():
    """Contact sheet of what the game will show, for checking."""
    pass

if __name__ == '__main__':
    write_ss(); write_results(); write_endings()
