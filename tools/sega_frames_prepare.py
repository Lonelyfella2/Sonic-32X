"""Cut the SEGA intro frames sheet (art/source/SEGA intro frames.png: 320x224
frames in a 3-wide grid with 2-pixel borders) into one tall strip,
art/sega_frames.png (320 x 224*N), frame k at rows 224k.., for
32X/sh2/mars_bg_gen.py (zone 'sega'). Empty (border-only) cells are skipped.
usage: python3 sega_frames_prepare.py <art dir>
"""
import sys
from PIL import Image
art = sys.argv[1]
im = Image.open(art + '/source/SEGA intro frames.png').convert('RGB')
border = im.getpixel((0, 0))
frames = []
for r in range((im.size[1] - 2) // 226):
    for c in range((im.size[0] - 2) // 322):
        x0, y0 = 2 + 322 * c, 2 + 226 * r
        f = im.crop((x0, y0, x0 + 320, y0 + 224))
        if f.getcolors(4) == [(320 * 224, border)]: continue
        frames.append(f)
out = Image.new('RGB', (320, 224 * len(frames)))
for k, f in enumerate(frames): out.paste(f, (0, 224 * k))
out.save(art + '/sega_frames.png')
print(len(frames), 'frames')
