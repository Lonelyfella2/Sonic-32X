# Sega 32X port

This tree builds **Sonic 1 Purish Engine** as a Sega 32X cartridge
(`s1purish.32x`, plus `s1purish.debug.32x`).

## How it works

The engine keeps running on the Mega Drive's 68000 and drawing with the
Mega Drive VDP, the same way most 32X titles keep a 68000 side. What changed
is everything a 32X cartridge needs around it:

| Area | File | What it does |
| --- | --- | --- |
| Cartridge header | `32X/Header.asm` | `SEGA 32X` system ID, 68000 vectors that all enter the 32X boot code at `$3F0`, the 68000 exception jump table at `$200`, the MARS user header at `$3C0`, and Sega's standard 32X security/boot block at `$3F0`-`$7FF` (`32X/secblock.inc`). |
| 68000 entry | `32X/Header.asm` (`Mars_HotStart`) | Runs at `$880800` after the 32X is initialised, selects ROM bank 0, clears RV, does the `M_OK`/`S_OK` release handshake with both SH-2s, then jumps into the engine's `EntryPoint`. |
| SH-2 program | `32X/sh2/` | C and startup code built with sh-elf-gcc into `sh2.bin`, which `Header.asm` includes. The 32X boot ROM copies it to SDRAM at `$06000000`. Both SH-2s wait for the 68000 to release them, then draw the Green Hill background (see below). |
| Address map | `sonic.asm` (`phase ROM_Base`), `32X/Equates.asm` | With the adapter on, the 68000 only sees the cartridge at `$880000` (first 512KB) and `$900000` (1MB bank). The engine is 570KB+, so the whole ROM is assembled to run from `$900000`. |
| ROM DMA | `_inc/DMA-Queue.asm` (`Use128kbSafeDMA` is on) | The VDP can only DMA from cartridge ROM while RV=1, and while RV=1 the 68000 can't run from ROM. `QueueDMATransfer` turns ROM addresses into ROM offsets, and `ProcessDMAQueue` starts each transfer from a 20-byte stub copied to RAM (`v_mars_rvdma_stub`) that sets RV around the DMA. Sonic's dynamic art (DPLCs) goes through this path. |
| SBZ palette cycle | `_inc/SBZ Palette Scripts.asm`, `_inc/PaletteCycle.asm` | The script stored palette pointers as 16-bit words, which only worked while that data sat in the first 32KB of ROM. They are 32-bit now. |
| Build | `build.lua`, `build_and_run.bat` | Same build as before; the outputs are renamed to `.32x`. |

## Green Hill background on the 32X layer

In Green Hill Zone (acts 1-3 and the demo) and on the title screen, the
background is a 1792x296, 42-colour image (`32X/art/ghz_bg.png`) shown on the
32X layer, behind the Mega Drive's foreground plane and sprites.

* **Mega Drive side** (`32X/MarsBG.asm`): `Mars_ClearGHZBackground` empties the
  Green Hill background layout when a level loads, so plane B is transparent.
  `Mars_SendBG` runs at the end of `Deform_GHZ` and in every VBlank. It posts
  the scroll positions Deform_GHZ worked out (3 cloud layers, distant
  mountains, hills and waterfalls, camera X, background Y) in the COMM
  registers, along with a brightness value taken from palette lines 2-3, so
  the 32X layer follows every fade. Anywhere else it turns the layer off.
* **SH-2 side** (`32X/sh2/main.c`): the image is stored in SDRAM as 3,866
  unique 8-pixel strips plus a per-row map (160KB in all). Every time the
  scroll changes, the master SH-2 draws screen lines 0-111 and the slave
  draws 112-223 into the back framebuffer, then they flip. Each section uses
  its own scroll position. Each framebuffer remembers which image row and
  column every line holds, and only lines whose scroll changed are redrawn. The water scrolls a little faster on each line,
  from the hills' speed at the shore to the camera's speed at the bottom,
  as in the original.
* The waterfalls shimmer: their four colours rotate in step with Sonic 1's
  `PalCycle_GHZ` (the 68000 sends the cycle step with the background Y).
* The section boundaries (image rows 32, 56, 80, 144 and 184) are set in
  `32X/sh2/mars_bg.py`.

* The Mega Drive backdrop colour is black on the title screen and in Green
  Hill, so emulators that show the overscan (such as Ares) don't draw a blue
  border around the picture.

## Labyrinth Zone background on the 32X layer

In Labyrinth Zone (and SBZ act 3, which reuses it) the 32X layer shows
`32X/art/lz_bg.png`, a 384x247 cave with waterfalls, instead of the Mega Drive
background.

* It is cut into the 7 slices marked in `32X/art/lz_bg_parallax_ref.png`
  (rows 48, 73, 81, 165, 173 and 198). The outer big rocks move at 1/2 of the
  camera's speed, the small rocks at 3/8, the thin ledges at 5/16 and the
  waterfall cave at 1/4.
* It moves vertically by its 23 spare rows over the whole height of the level.
* Below the water line (sent by the 68000 every frame) the SH-2s draw it with
  a blue-green copy of its colours (palette entries 128 and up), like the
  original's underwater palette.
* There isn't room in SDRAM for both backgrounds. `lz_bg.bin` stays in the
  68000 ROM (`Mars_LZBackground` in `_inc/ChaotixSS.asm`), and the master
  SH-2 copies it over the Green Hill data when Labyrinth Zone starts. It puts
  Green Hill's data back from the SH-2 program's image in ROM when Green Hill
  or the title comes up again. The screen is blank for that moment, during
  the zone's fade-in.
* The 68000 marks Labyrinth Zone frames with bit 7 of the brightness byte
  (see the top of `32X/MarsBG.asm`).
* The game data ends near `$9DD30C`, about 140KB below the 1MB that the
  68000 can see at once on the 32X. The rest of the file past `EndOfRom` is
  the debug symbol table, which only the crash screen uses.

## Spring Yard Zone background on the 32X layer

In Spring Yard Zone the 32X layer shows `32X/art/syz_bg_top.png` (sky,
mountains and city, 2560x368) above `32X/art/syz_bg_bush.png` (the bush and
tree strips, 512x208), cut from `32X/art/source/SYZ 32X background.png` by
`32X/tools/syz_bg_prepare.py`.

* `32X/sh2/mars_bg_gen.py` (zone `syz`) builds `syz_bg.bin` (tiles, 16x16
  blocks, two maps, 256 colours: the closest little-used colours are merged,
  and a header with the bands). Speeds follow REV01 Deform_SYZ and the strips
  on `32X/art/source/SYZ parallax reference.png`: seven 24-row cloud bands
  from 1/2 of the camera's speed down by 7/128 each, mountains 1/8, city 1/4,
  and the 20 bush strips from 1/2 to nearly the camera's speed.
* The 68000 sends the camera X and Deform_SYZ's background Y; the SH-2 maps
  that Y section by section onto the new picture (the vmap in the header).
* The data is too big for the part of the ROM the 68000 sees, so
  `build.lua` appends it to the ROM file at `$180000`
  (`Mars_SYZBackground_Off` in `32X/Equates.asm`), which only the SH-2 reads.

## Spring Yard Zone foreground

`32X/tools/import_syz_tiles.py` puts a recoloured
`32X/tile-grids/SYZ_fg_tiles_painted.png` into `artnem/8x8 - SYZ.nem`,
`map16/SYZ.eni` and lines 2-3 of `palette/Spring Yard Zone.bin` (line 1 is
the objects'; line 3 colours 7-11 and 13 are the blinking lights). Run it
after `git checkout` of those files; see its docstring.

## Scrap Brain, Final Zone and Star Light backgrounds

The same renderer (`BG_GEN` in `32X/sh2/main.c`) draws four more pictures,
cut by `32X/tools/sbz_slz_bg_prepare.py` from `32X/art/source/`:

* Scrap Brain acts 1-2: the city (`sbz_bg.png`), with the factory smoke
  puffs animated over the chimneys (frames from the sheet's smoke strip).
* Scrap Brain act 3 (in the code, Labyrinth act 3): the brown pipe wall,
  tinted below the water line; Final Zone (Scrap Brain act 2 in the code):
  the grey pipe wall. Both repeat in both directions and cycle the light
  colours shown on the sheet.
* Star Light: sky with stars, two city layers and the buildings, speeds as
  in Deform_SLZ.
* The letter labels on the pipe walls get the legend tile drawn for each
  letter.

`mars_bg_gen.py <art> <out> <syz|sbz|slz|sbz3|fz>` writes each bin (bands,
vertical map, colour cycles, tile animations). `build.lua` appends them at
`$180000`, `$18C000`, `$1A8000`, `$1B4000` and `$1D4000`; the 68000 sends the
ROM offset, camera, frame counter and water line (`32X/MarsBG.asm`).

## Scrap Brain and Star Light foreground

`32X/tools/import_zone_tiles.py <sbz|slz> <sheet> <list>` uses the Spring
Yard method with each zone's palette files and cycled colours. A colour slot
whose old colour became one new colour on the sheet keeps its place, so
objects drawn with it (swinging platforms, doors) change with the ground.

## SEGA intro

The SEGA screen's shine and logo are frames on the 32X layer:
`32X/tools/sega_frames_prepare.py` cuts `32X/art/source/SEGA intro frames.png`
into one tall strip, `mars_bg_gen.py` (zone `sega`) makes `sega_bg.bin`
(appended at `$1F4000`), and `GM_Sega` steps through the frames
(`Sega_FrameTimes` in `sonic.asm`) by posting frame x 224 as the background Y.
The Mega Drive planes stay empty; the logo fades out with the title screen's
palette fade.

## Green Hill recolour

Green Hill (acts 1 to 3, and the ending, which reuses the same tiles and
blocks) uses the repainted foreground tiles in
`32X/tile-grids/GHZ_fg_tiles_painted.png`.

* `32X/tools/import_ghz_tiles.py` reads that sheet and rewrites
  `artnem/8x8 - GHZ1.nem`, `8x8 - GHZ2.nem`, `GHZ Flower Stalk.nem`,
  `artunc/GHZ Flower Small.bin`, `map16/GHZ.eni` (palette bits),
  line 3 of `palette/Green Hill Zone.bin` and line 3 of `palette/Ending.bin`.
  Run it from the repo root:
  `python3 32X/tools/import_ghz_tiles.py <sheet.png> 32X/tile-grids/GHZ_fg_tiles.txt <ref.vram>`.
  `32X/tools/segacomp.py` holds the Nemesis and Enigma coders it uses.
* Palette lines 1 (shared with objects) and 2 (holds the waterfall cycle) are
  kept. Line 3 is re-chosen to fit the sheet, keeping slots 6 to 11 (the
  purple rock object; its white top is moved from slot 5 to the white in 6)
  and 6 and 11 to 15 (the ending's flowers).
* The collapsing ledge and the floating platforms draw level tiles as
  objects. Each of their sprite pieces now names its own palette line (the
  script writes the line into `_maps/Collapsing Ledge.asm` and
  `_maps/Platforms (GHZ).asm`), so these tiles can use line 3 like the
  rest of the level. Most of their tiles are only used by the objects and are
  not on the sheet: a tile that is a copy of a sheet tile (any flip) takes
  that tile's new pixels, and the rest have their colours swapped the way
  the sheet swapped them. The edge walls and the breakable wall get the same
  treatment; the breakable wall draws with line 3 in GHZ (its
  mappings are shared with SLZ, so the palette is set in the object). Colours that don't fit are moved to the nearest available colour,
  and the script lists them.
* The ending keeps its Mega Drive background.

The Green Hill 32X background is the blue-waterfall version.
`32X/tools/ghz_bg_waterfalls.py` moves the pixels inside
`32X/art/ghz_bg_waterfall_mask.png` to palette entries 64 to 67, which are
the four colours `main.c` rotates, so only the waterfalls shimmer.

The bigger background left too little SDRAM for the special stage, so its
track, objects and render state now live in spare space at the end of the
background map buffer (`SCRATCH_OFF` in `32X/sh2/ss.c`), cleared when the
stage starts. Green Hill's map is put back afterwards.

## Drums and voice samples on PWM

The DAC samples (drums, the "SEGA" voice and the other `SampleTable.asm`
entries) play through the 32X's PWM sound instead of the YM2612 DAC (FM6).
Mega PCM is still loaded but receives no commands, so the Z80 never reads
sample data from the cartridge and FM6 is left free.

* **Mega Drive side** (`32X/MarsPCM.asm`): the sound driver
  (`s1.sounddriver.asm`) calls `Mars_PCMPlay`, `Mars_PCMStop`,
  `Mars_PCMPause`/`Unpause`, `Mars_PCMSetVol` and `Mars_PCMSetPan` where it
  used to write Mega PCM commands. They keep one status word in COMM14:
  bits 15-12 a play counter (changes on every "play"), 11-8 volume (0 loudest,
  15 quietest), 7-6 pan (left, right), bit 5 pause, 4-0 sample number.
* **SH-2 side** (`32X/sh2/main.c`): the slave SH-2 mixes 256-sample buffers
  at 22,050 Hz (with linear interpolation from each sample's own rate) and
  DMA channel 1 feeds them to the PWM FIFO, paced by the PWM's DMA request.
  The end-of-transfer interrupt starts the next buffer and mixes the one
  after it, so the slave still draws its half of the background in between.
* `32X/sh2/mars_pcm.py` reads `SampleTable.asm`, decodes the DPCM, WAV and
  raw PCM samples to signed 8-bit, and writes `pcm_data.bin`/`pcm_table.h`.
  After changing samples, run `make` in `32X/sh2` as below.

### Changing the background art

Replace `32X/art/ghz_bg.png` (up to 255 colours, width a multiple of 8, at
least 224 rows, loops left to right) or `32X/art/lz_bg.png` (the same, but
up to 128 colours and no more data than the Green Hill image), then in `32X/sh2` run `make`. That
needs Python 3 with Pillow and Chilly Willy's 32X devkit
(https://github.com/viciious/32XDK/releases). It regenerates `sh2.bin`. After
that, build the ROM as usual. The normal ROM build does not need the devkit,
because `sh2.bin` is checked in.

## Title screen

* The emblem, Sonic, "TM" and "PRESS START BUTTON" are moved 8 pixels right
  so the logo is centred (`CenterTitleLogo` in `Mods.asm`; 0 restores the
  original position).
* Title Sonic's art (`artkospm/Title Screen Sonic.kospm`, the original
  drawing) is Kosinski+ moduled. The object unpacks it into RAM once, and
  each frame only the tiles of the current pose are copied to VRAM through
  `_maps/Title Screen Sonic - DPLC.asm`, as in mildannerofc's Secret Rings
  disassembly. `32X/tools/title_sonic_dplc.py` regenerates the art, mappings
  and DPLC from a Nemesis sheet and the original mappings.

## Zone select menu and save game

Start on the title screen opens a Sonic 2-style zone select (`_inc/Menu.asm`,
switch `S2Menu` in `Mods.asm`). It uses Sonic 2's font, emblem, palette and
animated "SONIC / MILES" background (`menu/s2/`, from the Sonic 2
disassembly), Sonic 1's zones and acts, a picture of the highlighted zone,
and a sound test (left/right, A adds $10, B or C plays).

Progress is saved to battery SRAM (`_inc/SaveGame.asm`): every time an act
starts, the furthest act reached and the emeralds collected are written.
Acts not reached yet are greyed out with a red X and can't be started. The
level select cheat opens everything, including the Special Stage entry.
Starting an act from the menu gives back the saved emeralds.

On the 32X the 68000 can only see SRAM while RV is set, and the ROM windows
disappear while it is, so the SRAM copy loop runs from RAM with interrupts
masked. The header declares 8 KB of odd-byte SRAM at $200001.

The zone pictures are `menu/icons/*.png` (32x24 pixels, up to 15 colours
each). After editing them, run `python3 menu/menu_data.py`; it also lays out
the menu text (`menu/MenuLayout.bin`, `menu/MenuFields.asm`).

## 3D special stage (Chaotix style)

With `ChaotixSpecialStage = 1` in `Mods.asm`, the giant ring leads to a
3D tube run in the style of Knuckles' Chaotix instead of Sonic 1's rotating
maze (the demo playback still uses the original stage). Sonic runs into the
screen, seen from behind; left and right move him round the tube, A, B or C
jumps. Collect enough blue spheres before the end of the track and the
emerald waiting there is yours; a bomb knocks off 5 spheres. The sky behind
the open half-pipe sections is Sonic 1's special stage background (birds
and clouds).

* The 68000 side is `_inc/ChaotixSS.asm`: it shows the counter and messages
  on plane A, plays the music and sounds, awards the emerald, then goes to
  Sonic 1's own results screen and back to the level.
* The stage itself runs on the SH-2s (`32X/sh2/ss.c`): track and objects are
  generated per stage, and both SH-2s draw (the line where they split moves
  each frame so neither waits long). The game logic moves one step per
  VBlank (60 a second, 50 on PAL), however long a picture takes to draw.
* Steady frame rate: a new picture is shown every 1 to 4 VBlanks, always the
  same number, and each moves the stage on by that many steps, so the speed
  looks even on real hardware too, where drawing is slower than in
  emulators. The rate starts at every 2nd VBlank, drops to every 3rd or 4th
  if pictures keep missing their slot, and goes back up after about 3
  seconds with time to spare (`lock` in `ss_run`).
* Drawing cost: the sky is only drawn in the box around the open half-pipe
  segments and the far opening (the tube covers the rest), the tube's
  polygons are filled in one pass with 16/32-bit writes, and the spheres
  write two pixels at a time. Building with `-DSS_CHECKBG` fills the screen
  with magenta first, to check that no gaps are left uncovered.
* `32X/ss/ss_data.py` builds `ss_data.bin` from `ss_bg.png` (the sky) and
  `sonic_run0-7.png` / `sonic_ball0-1.png` (Sonic from behind and his jump
  ball, the CA22 versions; `ca22_frames.py` cuts them from
  `sonic_ca22_sheet.png`).
* The stage borrows the Green Hill background's SDRAM as scratch and copies
  it back from ROM when it ends.

Each emerald has its own stage: its own generated track and object layout,
tube colours (purple, gold, magenta, green, orange, teal) and stripe
pattern, and the sphere target rises from stage to stage. A third bomb hit,
or running off the open edge of a half-pipe, ends the run.

This is a prototype: there are no
rings or checkpoints, and no Chaotix stage data was used (Chaotix's SH-2
code is not disassembled).

## Sonic 2 invincibility stars

`artnem/Invincibility Stars.nem` is Sonic 2's star art (34 tiles, still at
`ArtTile_Invincibility`), and `Shi_Stars` in `_incObj/38 Shield and
Invincibility.asm` is Sonic 2's Object 35: two stars spinning round Sonic
plus three trailing rings 3, 6 and 9 frames behind him, with Sonic 2's frame
lists and circle table. Sonic 2 draws each ring as one multi-sprite object,
which Sonic 1's BuildSprites can't, so each ring object writes a two-piece
mapping frame into its own object RAM every frame (`obStarMap`).

## Dynamic camera

`DynamicCamera = 1` in `Mods.asm`: the camera from mildannerofc's Sonic 1
Secret Rings disassembly (Naoto's Sonic Clean Engine camera), in
`_inc/DeformLayers (JP1).asm`. Horizontally it leads ahead of Sonic by half
his speed (up to 48px), eased in at 1/16 a frame (`Dynamic_Camera`,
`v_dyncamera`); vertically it closes a quarter of the gap each frame plus
2px, at most 16px (`SV_DynamicScroll`). It is off during demos so they play
back as recorded. Camera moves to the left are now capped at 16px a frame
like moves to the right.

## Building

Same as the original disassembly: run `build.bat` on Windows, or
`lua build.lua` elsewhere. Output: `s1purish.32x` and `s1purish.debug.32x`.

The "using pre-assembled Z80 startup code" message is expected: the Z80 boot
stub is emitted from its pre-assembled bytes because the ROM now lives above
`$10000` in the 68000's address map. The bytes are identical.

`chkbitperfect` no longer applies, because the ROM is intentionally different
from the Mega Drive build.

## Tested

In PicoDrive (libretro core, built from source) with a headless harness:

* boots through the 32X boot ROM, SEGA screen with the "SEGA" voice sample
  (PWM playback, at the same level as the Mega Drive build's DAC), title screen;
* Green Hill music with drums on PWM, at the same overall level as the Mega
  Drive build;
* both SH-2s start (verified with a build that waits on their COMM markers);
* the new Green Hill background on the title screen and in acts 1-3, with
  per-section parallax, fading in and out with the Mega Drive palette, black
  behind the title card and off in the other zones, level select and Special Stage;
* Green Hill, Marble, Spring Yard, Labyrinth (with water), Star Light,
  Scrap Brain 1 and 3, Final Zone and the Special Stage load and play,
  with Sonic's dynamic art (ROM DMA) correct;
* the 3D special stage: running, steering, jumping, collecting spheres,
  bombs, the "TOO BAD" and "YOU GOT AN EMERALD" endings, the results screen
  with the new emerald, and the return to Green Hill with its background;
* the MD Debugger error screen still appears on a crash.

Not yet tested on real 32X hardware or other emulators (Ares included).

## New HUD

`32X/hud/Hud.png` is the HUD sheet; `python3 32X/tools/import_hud.py` (from
the repo root) turns it into `artnem/HUD.nem`, `artunc/HUD Numbers.bin` and
`artunc/HUD Numbers Separators.bin`, and `_maps/Centiseconds HUD.asm` places
the pieces to match the sheet's layout. The text and digits use palette line 1,
which has white, black, greys and the ring yellow/orange in every zone. The red
RINGS/TIME flash (no rings, or 9 minutes) draws the same tiles with line 0,
where those indices are Sonic's reds. Mega Drive palettes only hold one orange
next to the yellow there, so the sheet's two lower orange bands share it.
The sheet's 5-letter words need 4 more tiles than the old HUD had: SCORE's last
column goes where the old 'E' was, and RINGS' last column sits in the unused
bottom halves of the ' and " separators. The level's "got through" card and
the special stage results reuse the HUD letters, and the card draws them with
line 1 too.

PAUSE: the sheet's PAUSE (artunc/HUD Pause.bin) shows in the middle of the
screen while the game is paused, in levels and in the special stage
(_inc/PauseGame.asm). No VRAM is free in every zone, so it borrows the 10
score pop-up tiles while paused, saving them to RAM and putting them back on
unpause. In the special stage, palette line 1 lends it the HUD colours while
paused. The special stage also plays the jump sound when Sonic jumps: the
SH-2 counts jumps in COMM10 bits 12-15.

## Score pop-ups loaded per frame (DPLC)

The points that fly up from badniks, bumpers and MZ green blocks no longer
keep all 9 tiles in VRAM. `artunc/Points.unc` (the old `artnem/Points.nem`,
decompressed) is DMA'd per frame by `_maps/Points - DPLC.asm`; the largest
frame needs 3 tiles. Only one pop-up exists at a time, in the reserved slot
`v_points` (object slot 16). `ArtTile_Points` moved from $797 to $79D, so
$797-$79C are free for Sonic (his largest frame is $17 tiles today). It is $79D
and not $79E because the 1000/10000 frames need 3 tiles and the lamppost
starts at $7A0. The PAUSE text still borrows $797-$7A0 (`Pause_Tile`).

## Optimized GHZ bridge

12-log bridges (every bridge in the game) branch at the top of object 11 to
`BridgeOptimized` (`_incObj/11 Bridge Optimized.asm`): one object draws all
the logs from precomputed bend frames (`_maps/Bridge Optimized.asm`, made
from the guide's table with `spritePiece`) instead of 12 log objects plus
per-frame bend maths. Other lengths still use the original object. The
added code pushed a `bsr.w CalcSine` in `25 & 37 Rings.asm` out of range;
it is now `jsr (CalcSine).l`.

## Animation frame limits

Sonic's animate code, BuildSprites (word-sized frame index) and the DPLC
loader (long-sized art offset) already had the extended limits. The shared
`AnimateSprite` now also treats only $FA-$FF as script flags, so objects can
use frames up to $F9; Crabmeat, lava balls, MZ grass fire, boss fire and the
SBZ spinning/conveyor platforms keep the old flip-flag behaviour (frame & $1F,
bits 5/6 = X/Y flip).

## Sonic 2 HUD renderer

Object 21 is gone: `BuildHUD` (end of BuildSpr_Normal in sonic.asm) writes
the HUD straight into the sprite buffer at the start of BuildSprites while
`v_draw_hud` is set (set where the HUD object used to be loaded, cleared by
ClearScreen). It keeps this port's 1.5-second red/yellow RINGS/TIME flash.
Slot 1 (`v_hud`) is free; `id_Obj21` points to NullObject.

## BONUS text

`32X/hud/Bonus.png` (32x16, "BONU"; the S is the HUD's SCORE S) replaces
title-card tiles $66-$6D in `artnem/Title Cards.nem`, coloured with the HUD
indices (yellow 12, oranges 13, white 6, black 1). The level results card
draws it with palette line 1 like the rest of the HUD-style text.

## Layer off, boot reload, ending, lives text, sound test icon

- When the 32X layer is switched off (level select, special stage results,
  zones without a 32X background) the SH-2 now also empties both
  framebuffers and makes colour 0 see-through, besides DISP_BLANK, so the
  Mega Drive picture shows even where an emulator keeps the framebuffer up.
- At boot the master SH-2 reloads Green Hill's background data from ROM
  (header $3D4 gives the program image's offset) instead of trusting the
  boot ROM's copy of the end of the image.
- The ending sequence (zone 6, Green Hill) uses the 32X background like GHZ;
  its Mega Drive background rows are cleared (Mars_ClearGHZBackground).
- Level select: ENDING item (item 21, right column), open with the cheat or
  once Final Zone is reached; new sound test picture
  (menu/icons/9_sound_test.png, from 32X/hud/Sonic sound test.png).
- Lives counter: "SONIC x" from 32X/hud/Sonic lives.png
  (32X/tools/import_lives.py), palette line 1; digits now at tiles 10-11.

## Super Sonic on palette line 1

Super Sonic no longer recolours Sonic's four blues on palette line 0 (which the
badniks and animals share). Sonic_LoadGfx switches Sonic to palette line 1
(the ring line, identical in every zone at slots 1, 6-9 and 12-15) while
v_supersonic is set and DMAs recoloured copies of his art:
artunc/Sonic (line 1).bin at $124000 and artunc/Super Sonic (line 1).bin at
$130000, made by 32X/tools/make_super_line1.py (import_super_sonic.py runs it).
The SEGA intro frames moved to $168000 so the ROM stays under 2MB (SRAM is
mapped at $200000 on real carts).

## Seven Chaos Emeralds

There are now 7 emeralds (Sonic 1's six plus a cyan one, number 6) and 7
special stages. Every stage is 360 rings long and needs 45 blue spheres
(SPHERES_NEEDED in 32X/sh2/ss.c). The emerald art comes from Philip's Sonic 3
sheet (32X/art/source/Chaos emeralds (S3).png) through
32X/tools/import_emeralds.py: the special stage sprite (14 sizes, appended at
$13C000), the results screen tally emeralds (palette lines 1-3 of the results
palette), the good ending's emeralds and the TRY AGAIN screen's juggled ones
(Nem_EndEmTry). The save keeps 6 list bytes; the 7th emerald's number is in
bits 4-6 of byte 13, flagged by bit 7.

## Unroll

Press Up while rolling on the ground to stand up again (Sonic_Unroll in _incObj/Sonic Moves.asm, called from Sonic_MdRoll). Not on LZ slides, running discs, or while an object controls Sonic.
