
## Super Sonic

With all 6 Chaos Emeralds and 50 rings, press A or C again while jumping.
Super Sonic is invincible, has top speed $A00 (acceleration $30, deceleration
$100, halved underwater), jumps at $800, smashes GHZ/SLZ walls by touching
them, leaves a star trail when running at $800+, and loses a ring a second.
At 0 rings, when the act ends or if he dies he turns back. Code:
_incObj/Sonic Super.asm, _anim/Super Sonic.asm, _incObj/07 Super Sonic Star.asm,
PalCycle_SuperSonic in _inc/PaletteCycle.asm (palette/Cycle - Super Sonic.bin:
step 0 is Sonic's normal blues, 1-5 the fade, 6-15 the shimmer). Music $96
(sound/music/Mus16 - Super Sonic.asm) and the transformation sound in the old
unused slot $A2, both from mildannerofc's Sonic 1 Secret Rings disassembly.

Sprites: `python3 32X/tools/import_super_sonic.py` reads
32X/art/source/Super Sonic sheet.png (CA22 style), maps its colours to
Sonic's palette line 0 by role (hair yellows go in the blue slots 2-5), aligns
each cell to the matching normal Sonic frame, uses the sheet's flat and 45-degree walk
(36-41, 42-47) and run (64-65, 48-49) frames, turned 90 degrees for the
90/135-degree groups, and writes frames $58-$9B:
artunc/Super Sonic.bin (appended at ROM offset $150000, Mars_SuperSonicArt_Off,
past the 68000's 1MB; the VDP DMAs it with RV=1), _maps/Super Sonic - *.asm and
_anim/Super Sonic frames.asm. Every frame fits Sonic's 29 VRAM tiles.
Set PREVIEW=file.png to render all frames.

## Air drop and the S monitor (from the Sonic 1 Secret Rings disassembly)

Controls: A, B or C jumps. In the air, A or C is the Jump Dash (or the Super
transformation) and B is the air drop. The romhack's boost is not included.

- **Air drop** (`_incObj/Sonic Moves.asm`): press B while jumping. Once per
  jump Sonic, still curled up, drops at $340 or faster and loses 3/4 of his
  horizontal speed. He breaks badniks and monitors he lands on.
- **S monitor**: level select item "S MONITORS" (left/right/A/B/C toggles it,
  off by default, not saved). When on, every invincibility monitor becomes an
  S monitor: 50 rings (999 max) and Sonic turns Super, no emeralds needed.

## Smoother ring animation (DMA'd ring frames)

Follows the "rings with DMA" guide, as in the Sonic 1 Secret Rings disassembly.
Only the ring frame on screen is in VRAM: `LoadRingFrame` (called from
`SynchroAnimate`, initialised at `Level_SkipTtlCard`) DMAs it when the frame
changes. Stage rings use ArtTile_Ring, lost rings ArtTile_Ring_Loss (+4), and
the sparkles stay where Nem_Ring puts them (ArtTile_Sparkles, +$A). The rings
have 8 frames (`artunc/Rings.unc`, in-between frames from the 2013 remake),
4 game frames each. The giant ring and its flash (8 frames of 64 tiles,
`artunc/Giant Ring.unc` / `Giant Ring Flash.unc`) are appended past the
68000's 1MB at Mars_GiantRingArt_Off ($160000) and Mars_GiantRingFlash_Off
($164000); `v_gfxbigring` is 0 (none), 1 (giant ring) or 2 (flash). The old
special stage's ring code was left alone (Blue Spheres replaces it).
The giant ring's frames come from `32X/art/source/Giant ring.png` via
`32X/tools/import_giant_ring.py` (its 6 golds go to line 1's ring colours
6/C/D/E). Sonic is hidden and stopped the moment he touches the giant ring.

## Spindash: CA22 frames, rev sound and dust (from the Sonic 1 Spindash disassembly)

- Animation `id_SpinDash` uses Sonic's 9 CA22 spindash frames
  (`32X/art/source/Sonic spindash (CA22).webp`, cut to `Sonic spindash
  (CA22).png` and imported by `32X/tools/import_super_sonic.py`; Super Sonic
  uses them in his colours).
- Sound: Sonic 2's spindash rev in the unused slot $AB (`sfx_SpinDash`). Each
  rev within a second plays a semitone higher, up to 12
  (`v_spindash_sfx_*`, in `Sound_PlaySFX`).
- Dust: object $05 (`_incObj/05 Spin Dust.asm`, in `v_spindust`, slot 7),
  re-encoded by `32X/tools/import_spin_dust.py` to 9 tiles at
  ArtTile_SpinDust ($7AA, after the lamppost). To make room the ring frame
  moved to $7B3 and the sparkles have their own art (`artnem/Ring
  Sparkles.nem`, ArtTile_Ring+8).
- On release Sonic's velocity is set at once from his speed and angle.
