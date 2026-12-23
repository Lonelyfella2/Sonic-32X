"""Super Sonic draws with palette line 1 (the ring/HUD line) so that the
badniks and animals that share Sonic's blues on line 0 keep their colours.

Line 1 is the same in every zone at slots 1, 6-9 and 12-15:
  1 000 black, 6-9 EEE EAA C66 824 (Sonic's whites), 12 0EE, 13 08C, 14 048
  (ring yellows), 15 00E (red).
This rewrites Sonic's art (line 0 indices) into those slots:
  hair 2-5 -> 14,13,12,12; skin 10,11 -> 13,14; shoes 12,13,14 -> 15,14,1.
Writes artunc/Sonic (line 1).bin and artunc/Super Sonic (line 1).bin, which
build.lua appends at Mars_SonicLine1Art_Off / Mars_SuperSonicLine1Art_Off.
Run it again after changing artunc/Sonic.bin or artunc/Super Sonic.bin.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAP = {2: 14, 3: 13, 4: 12, 5: 12, 10: 13, 11: 14, 12: 15, 13: 14, 14: 1, 15: 12}
LUT = bytes(((MAP.get(b >> 4, b >> 4)) << 4) | MAP.get(b & 15, b & 15) for b in range(256))
for src, dst in (('Sonic.bin', 'Sonic (line 1).bin'), ('Super Sonic.bin', 'Super Sonic (line 1).bin')):
    d = open(os.path.join(ROOT, 'artunc', src), 'rb').read()
    open(os.path.join(ROOT, 'artunc', dst), 'wb').write(d.translate(LUT))
    print(dst, len(d))
