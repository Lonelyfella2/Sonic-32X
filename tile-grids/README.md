# 8x8 foreground tile grids for every zone

Only the tiles the foreground uses are here: every tile in a block that appears in a foreground chunk of any act's layout. Background tiles are left out.
LZ includes Scrap Brain act 3, which uses LZ's art. SBZ covers acts 1 and 2. Final Zone uses SBZ's art.

For each zone:

- `<zone>_fg_tiles.png`: the foreground tiles, 16 to a row, in tile-number order. This is the one to colour.
  It's an indexed PNG with the zone's 64-colour palette as the game shows it: line 0 is Sonic, lines 1-3 are the level.
  Colour 0 of each line is transparent, and is shown as magenta.
- `<zone>_fg_tiles_grid.png`: the same tiles at 4x, with a grid line and the tile's number (hex) under each one, for reference.
- `<zone>_fg_tiles.txt`: the tile numbers in the same order. This is how the art finds its way back into the game.
- `<zone>_fg_blocks_reference.png`: the foreground 16x16 blocks, so you can see where each tile goes.

Rules so the art can go back into the game:
1. Keep every tile in its place in the sheet.
2. Each 8x8 tile can only use the colours of one 16-colour palette line, and colour 0 of a line is transparent.
3. You can change the colours of lines 1-3.
4. Many tiles are reused flipped or in several blocks, so a change to one tile shows up everywhere it is used.
