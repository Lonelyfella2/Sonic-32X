; ---------------------------------------------------------------------------
; Sprite mappings - SCORE, TIME, RINGS (new HUD, with centiseconds)
;
; Art: 32X/tools/import_hud.py from 32X/hud/Hud.png. HUD tiles: 0-7 SCORE,
; 8-$F RINGS, $10-$17 TIME, $18 SCORE's last column, $1A-$27 score digits,
; $28 minutes, $2A ', $2B RINGS' last column (top), $2C seconds, $30 rings;
; MapOff_HUDCentis: ", RINGS' last column (bottom), centiseconds.
; Text and digits use palette line 1 (ring yellows in every zone); the red
; flash draws the same text tiles with line 0 (Sonic's reds). Lives: $10A
; head (line 0), $10E/$112 "SONIC x" (line 1, 32X/tools/import_lives.py),
; $114 the two digits (line 0).
; ---------------------------------------------------------------------------
Map_HUD_internal:	mappingsTable
	mappingsTableEntry.w	.allyellow
	mappingsTableEntry.w	.ringred
	mappingsTableEntry.w	.timered
	mappingsTableEntry.w	.allred

.allyellow:	spriteHeader
	spritePiece	0, -$80, 4, 2, 0, 0, 0, 1, 1
	spritePiece	$20, -$80, 1, 2, $18, 0, 0, 1, 1
	spritePiece	$30, -$80, 4, 2, $1A, 0, 0, 1, 1
	spritePiece	$50, -$80, 3, 2, $22, 0, 0, 1, 1
	spritePiece	4, -$70, 4, 2, $10, 0, 0, 1, 1
	spritePiece	$30, -$70, 1, 2, $28, 0, 0, 1, 1
	spritePiece	$38, -$70, 1, 1, $2A, 0, 0, 1, 1
	spritePiece	$40, -$70, 2, 2, $2C, 0, 0, 1, 1
	spritePiece	$50, -$70, 1, 1, MapOff_HUDCentis, 0, 0, 1, 1
	spritePiece	$58, -$70, 2, 2, MapOff_HUDCentis+2, 0, 0, 1, 1
	spritePiece	-2, -$60, 4, 2, 8, 0, 0, 1, 1
	spritePiece	$1E, -$60, 1, 1, $2B, 0, 0, 1, 1
	spritePiece	$1E, -$58, 1, 1, MapOff_HUDCentis+1, 0, 0, 1, 1
	spritePiece	$38, -$60, 3, 2, $30, 0, 0, 1, 1
	spritePiece	0, $40, 2, 2, $10A, 0, 0, 0, 1
	spritePiece	$10, $40, 2, 2, $10E, 0, 0, 1, 1
	spritePiece	$20, $40, 2, 1, $112, 0, 0, 1, 1
	spritePiece	$20, $48, 2, 1, $114, 0, 0, 0, 1
.allyellow_End
	even

.ringred:	spriteHeader
	spritePiece	0, -$80, 4, 2, 0, 0, 0, 1, 1
	spritePiece	$20, -$80, 1, 2, $18, 0, 0, 1, 1
	spritePiece	$30, -$80, 4, 2, $1A, 0, 0, 1, 1
	spritePiece	$50, -$80, 3, 2, $22, 0, 0, 1, 1
	spritePiece	4, -$70, 4, 2, $10, 0, 0, 1, 1
	spritePiece	$30, -$70, 1, 2, $28, 0, 0, 1, 1
	spritePiece	$38, -$70, 1, 1, $2A, 0, 0, 1, 1
	spritePiece	$40, -$70, 2, 2, $2C, 0, 0, 1, 1
	spritePiece	$50, -$70, 1, 1, MapOff_HUDCentis, 0, 0, 1, 1
	spritePiece	$58, -$70, 2, 2, MapOff_HUDCentis+2, 0, 0, 1, 1
	if HUDBlinking=0
	spritePiece	-2, -$60, 4, 2, 8, 0, 0, 0, 1
	spritePiece	$1E, -$60, 1, 1, $2B, 0, 0, 0, 1
	spritePiece	$1E, -$58, 1, 1, MapOff_HUDCentis+1, 0, 0, 0, 1
	endif
	spritePiece	$38, -$60, 3, 2, $30, 0, 0, 1, 1
	spritePiece	0, $40, 2, 2, $10A, 0, 0, 0, 1
	spritePiece	$10, $40, 2, 2, $10E, 0, 0, 1, 1
	spritePiece	$20, $40, 2, 1, $112, 0, 0, 1, 1
	spritePiece	$20, $48, 2, 1, $114, 0, 0, 0, 1
.ringred_End
	even

.timered:	spriteHeader
	spritePiece	0, -$80, 4, 2, 0, 0, 0, 1, 1
	spritePiece	$20, -$80, 1, 2, $18, 0, 0, 1, 1
	spritePiece	$30, -$80, 4, 2, $1A, 0, 0, 1, 1
	spritePiece	$50, -$80, 3, 2, $22, 0, 0, 1, 1
	if HUDBlinking=0
	spritePiece	4, -$70, 4, 2, $10, 0, 0, 0, 1
	endif
	spritePiece	$30, -$70, 1, 2, $28, 0, 0, 1, 1
	spritePiece	$38, -$70, 1, 1, $2A, 0, 0, 1, 1
	spritePiece	$40, -$70, 2, 2, $2C, 0, 0, 1, 1
	spritePiece	$50, -$70, 1, 1, MapOff_HUDCentis, 0, 0, 1, 1
	spritePiece	$58, -$70, 2, 2, MapOff_HUDCentis+2, 0, 0, 1, 1
	spritePiece	-2, -$60, 4, 2, 8, 0, 0, 1, 1
	spritePiece	$1E, -$60, 1, 1, $2B, 0, 0, 1, 1
	spritePiece	$1E, -$58, 1, 1, MapOff_HUDCentis+1, 0, 0, 1, 1
	spritePiece	$38, -$60, 3, 2, $30, 0, 0, 1, 1
	spritePiece	0, $40, 2, 2, $10A, 0, 0, 0, 1
	spritePiece	$10, $40, 2, 2, $10E, 0, 0, 1, 1
	spritePiece	$20, $40, 2, 1, $112, 0, 0, 1, 1
	spritePiece	$20, $48, 2, 1, $114, 0, 0, 0, 1
.timered_End
	even

.allred:	spriteHeader
	spritePiece	0, -$80, 4, 2, 0, 0, 0, 1, 1
	spritePiece	$20, -$80, 1, 2, $18, 0, 0, 1, 1
	spritePiece	$30, -$80, 4, 2, $1A, 0, 0, 1, 1
	spritePiece	$50, -$80, 3, 2, $22, 0, 0, 1, 1
	if HUDBlinking=0
	spritePiece	4, -$70, 4, 2, $10, 0, 0, 0, 1
	endif
	spritePiece	$30, -$70, 1, 2, $28, 0, 0, 1, 1
	spritePiece	$38, -$70, 1, 1, $2A, 0, 0, 1, 1
	spritePiece	$40, -$70, 2, 2, $2C, 0, 0, 1, 1
	spritePiece	$50, -$70, 1, 1, MapOff_HUDCentis, 0, 0, 1, 1
	spritePiece	$58, -$70, 2, 2, MapOff_HUDCentis+2, 0, 0, 1, 1
	if HUDBlinking=0
	spritePiece	-2, -$60, 4, 2, 8, 0, 0, 0, 1
	spritePiece	$1E, -$60, 1, 1, $2B, 0, 0, 0, 1
	spritePiece	$1E, -$58, 1, 1, MapOff_HUDCentis+1, 0, 0, 0, 1
	endif
	spritePiece	$38, -$60, 3, 2, $30, 0, 0, 1, 1
	spritePiece	0, $40, 2, 2, $10A, 0, 0, 0, 1
	spritePiece	$10, $40, 2, 2, $10E, 0, 0, 1, 1
	spritePiece	$20, $40, 2, 1, $112, 0, 0, 1, 1
	spritePiece	$20, $48, 2, 1, $114, 0, 0, 0, 1
.allred_End
	even
