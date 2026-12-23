"""Recolour fixed palette line 2 entries of palette/Marble Zone.bin before
import_mz_tiles.py runs (that script keeps line 2's entries 1-12 and 15 as
they are, because objects use them too).

usage: python3 mz_line2_recolour.py index=R,G,B [index=R,G,B ...]

2026-12-21: Philip's saturated brick sheet replaced the brick purples one for
one, so the same change is made to line 2:
  3: 72,36,108 -> 72,0,144   4: 108,72,144 -> 180,0,216   5: 144,108,180 -> 252,0,252
"""
import sys
f = 'palette/Marble Zone.bin'
pf = bytearray(open(f, 'rb').read())
for a in sys.argv[1:]:
    i, rgb = a.split('=')
    r, g, b = (int(v) for v in rgb.split(','))
    c = ((b // 36) << 9) | ((g // 36) << 5) | ((r // 36) << 1)
    pf[32 + int(i) * 2:32 + int(i) * 2 + 2] = c.to_bytes(2, 'big')
open(f, 'wb').write(pf)
