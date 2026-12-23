"""Give the waterfalls in a Green Hill background their own palette entries.

usage: python3 ghz_bg_waterfalls.py <in.png> <out.png>

The 32X cycles 4 palette entries to make the waterfalls shimmer. In a new
background the waterfall colours may also be used by the sky or the water,
which must not cycle, so every pixel inside art/ghz_bg_waterfall_mask.png is
moved to 4 new palette entries (64-67) holding the same colours. The 4
colours are the ones the waterfall area uses most, darkest first; older
purple waterfall pixels are mapped to the blue of the same rank.
"""
import sys, os
from collections import Counter
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
mask = Image.open(os.path.join(here, '..', 'art', 'ghz_bg_waterfall_mask.png')).convert('1')
im = Image.open(src)
assert im.mode == 'P' and im.size == mask.size
pal = im.getpalette()[:768]; pal += [0] * (768 - len(pal))
px = im.load(); mk = mask.load(); W, H = im.size
cnt = Counter(px[x, y] for y in range(H) for x in range(W) if mk[x, y])
lum = lambda i: sum(pal[i * 3:i * 3 + 3])
blues = sorted([i for i, _ in cnt.most_common(4)], key=lum)
others = sorted([i for i in cnt if i not in blues], key=lum)
used = max(max(im.getdata()), 63)
new = list(range(64, 68))
for k, i in enumerate(blues): pal[new[k] * 3:new[k] * 3 + 3] = pal[i * 3:i * 3 + 3]
# remaining colours in the waterfall area go to the blue of the nearest brightness rank
rank = {i: new[k] for k, i in enumerate(blues)}
for i in others:
    k = min(range(4), key=lambda k: abs(lum(i) - lum(blues[k])))
    rank[i] = new[k]
for y in range(H):
    for x in range(W):
        if mk[x, y]: px[x, y] = rank[px[x, y]]
im.putpalette(pal)
im.save(dst)
print('waterfall colours (darkest first):', [tuple(pal[i * 3:i * 3 + 3]) for i in blues],
      '-> entries', new, '; other colours folded in:', {i: rank[i] for i in others})
