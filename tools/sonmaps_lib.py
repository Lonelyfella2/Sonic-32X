"""Read Sonic's mappings/DPLCs/art and render frames as palette-index arrays."""
import re
import numpy as np

def _num(s):
    s = s.strip(); neg = s.startswith('-'); s = s.lstrip('-')
    v = int(s[1:], 16) if s.startswith('$') else int(s)
    return -v if neg else v

def parse(path):
    order = []; frames = {}; cur = None
    for line in open(path):
        line = line.split(';')[0].rstrip()
        m = re.match(r'\s*mappingsTableEntry\.w\s+(\w+)', line)
        if m: order.append(m.group(1)); continue
        m = re.match(r'^(\w+):\s*(spriteHeader|dplcHeader)', line)
        if m: cur = m.group(1); frames[cur] = []; continue
        m = re.match(r'\s*(spritePiece|dplcEntry)\s+(.*)', line)
        if m and cur: frames[cur].append([_num(x) for x in m.group(2).split(',')])
    return order, frames

def load(root):
    mo, mf = parse(root + '/_maps/Sonic.asm')
    do, df = parse(root + '/_maps/Sonic - Dynamic Gfx Script.asm')
    mo = [m for m in mo if not m.startswith('MS_Super') and not m.startswith('MS_Transform')]
    art = open(root + '/artunc/Sonic.bin', 'rb').read()
    pal = open(root + '/palette/Sonic.bin', 'rb').read()
    P = []
    for i in range(16):
        w = pal[2*i] << 8 | pal[2*i+1]
        P.append(((w & 0xE)*255//14, (w >> 4 & 0xE)*255//14, (w >> 8 & 0xE)*255//14))
    return mo, mf, do, df, art, P

def tile(art, t):
    b = art[t*32:t*32+32]
    return np.array([[(b[y*4+x//2] >> (4 if x % 2 == 0 else 0)) & 15 for x in range(8)] for y in range(8)], np.uint8)

def render_index(i, mo, mf, do, df, art, size=128, dplc=None, maps=None):
    c = np.zeros((size, size), np.uint8)
    vram = []
    for cnt, start in (dplc if dplc is not None else df[do[i]]):
        vram += [start + k for k in range(cnt)]
    for x, y, w, h, t, xf, yf, pal, pri in reversed(maps if maps is not None else mf[mo[i]]):
        for cc in range(w):
            for r in range(h):
                if t + cc*h + r >= len(vram): continue
                T = tile(art, vram[t + cc*h + r])
                if xf: T = T[:, ::-1]
                if yf: T = T[::-1, :]
                X = x + ((w-1-cc) if xf else cc)*8 + size//2; Y = y + ((h-1-r) if yf else r)*8 + size//2
                if X < 0 or Y < 0 or X+8 > size or Y+8 > size: continue
                reg = c[Y:Y+8, X:X+8]; m = T > 0; reg[m] = T[m]
    return c
