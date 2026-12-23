"""Put the HUD sheet (32X/hud/Hud.png) into the game.

usage: python3 32X/tools/import_hud.py [32X/hud/Hud.png]   (run from the repo root)

The sheet is a mock-up of the HUD: SCORE / TIME / RINGS, a red RINGS, the
digits 0-9 and the ' and " time separators, on a green background (both
greens are transparent). Each letter row is cut into 8x16 cells from the
first letter; digits and separators are one cell each.

Colours become palette indices that look right in two palette lines:
line 1 (every zone has white, black, the grey/lilac shades and the ring
yellow/orange/brown/red there) is the normal HUD, and line 0 (Sonic's line:
the same indices are white, black, greys and three reds) is the red flash.
  white -> 6, black and near-black -> 1, grey -> 8,
  yellow -> 12, the oranges -> 13, red-orange -> 14
The sheet's own red RINGS has the same shape as the yellow one; the flash
uses the yellow RINGS tiles drawn with line 0.

Writes:
  artnem/HUD.nem                        tiles 0-7 SCORE (first 4 columns),
                                        8-$F RINGS (first 4), $10-$17 TIME
  artunc/HUD Numbers.bin                digits 0-9, char $14 kept, char $16 =
                                        SCORE's 5th column (Hud_Base puts it
                                        at HUD tile $18)
  artunc/HUD Numbers Separators.bin     ' and " (top tiles); their bottom
                                        tiles carry RINGS' 5th column, which
                                        Hud_Base puts at HUD tile $2B and the
                                        centiseconds tile HUD-5
  artunc/HUD Pause.bin                  PAUSE, 5 columns x 2 tiles (shown
                                        while paused, _inc/PauseGame.asm)
"""
import sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from segacomp import nem_encode

sheet = sys.argv[1] if len(sys.argv) > 1 else '32X/hud/Hud.png'
im = Image.open(sheet).convert('RGB'); px = im.load()
BG = {(64, 112, 0), (24, 64, 0)}
IDX = {(224, 224, 224): 6, (0, 0, 0): 1, (32, 32, 32): 1, (128, 128, 160): 8,
       (224, 224, 0): 12, (224, 160, 0): 13, (224, 128, 0): 13, (192, 64, 0): 14,
       (224, 0, 0): 12, (128, 0, 0): 13, (64, 0, 0): 14}

def cell(x0, y0, w=8):
    """8x16 cell -> two tiles (top, bottom), 4bpp."""
    out = []
    for ty in (0, 8):
        t = bytearray(32)
        for y in range(8):
            for x in range(8):
                c = px[x0 + x, y0 + ty + y] if x < w else None
                v = 0 if c is None or c in BG else IDX[c]
                t[y * 4 + x // 2] |= v << (4 if x % 2 == 0 else 0)
        out.append(bytes(t))
    return out

def strip(x0, y0, n):
    tiles = []
    for i in range(n): tiles += cell(x0 + 8 * i, y0)
    return tiles                      # column-major, as sprite pieces want

score = strip(6, 4, 5)                # SCORE
time_ = strip(10, 20, 4)              # TIME
rings = strip(4, 36, 5)               # RINGS (from x=4, so R-I-N-G fill the first 4 columns: the results screens use them for "RING BONUS")
digits = [cell(92 + 8 * i, 59) for i in range(10)]
pause = strip(47, 59, 5)              # PAUSE
quote1 = cell(62, 20)                 # '
quote2 = cell(85, 20)                 # " (one pixel to the right of the sheet)

hud = score[:8] + rings[:8] + time_[:8]
open('artnem/HUD.nem', 'wb').write(nem_encode(b''.join(hud)))

old = open('artunc/HUD Numbers.bin', 'rb').read()
nums = b''.join(t for d in digits for t in d) + old[20 * 32:22 * 32] + score[8] + score[9]
assert len(nums) == 24 * 32
open('artunc/HUD Numbers.bin', 'wb').write(nums)

sep = quote1[0] + rings[8] + quote2[0] + rings[9]
open('artunc/HUD Numbers Separators.bin', 'wb').write(sep)
open('artunc/HUD Pause.bin', 'wb').write(b''.join(pause))
print('HUD: %d letter tiles, 10 digits, 2 separators' % len(hud))
