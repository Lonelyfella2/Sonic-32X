; ---------------------------------------------------------------------------
; Sprite mappings - rings
; Frame 0 shows whichever ring frame LoadRingFrame has put in VRAM (the ring
; art is DMA'd one frame at a time); the sparkles follow at ArtTile_Sparkles (+8).
; ---------------------------------------------------------------------------
Map_Ring_internal:	mappingsTable
	mappingsTableEntry.w	.ring
	mappingsTableEntry.w	.sparkle1
	mappingsTableEntry.w	.sparkle2
	mappingsTableEntry.w	.sparkle3
	mappingsTableEntry.w	.sparkle4
	mappingsTableEntry.w	.blank

.ring:	spriteHeader
	spritePiece	-8, -8, 2, 2, 0, 0, 0, 0, 0	; ring
.ring_End

.sparkle1:	spriteHeader
	spritePiece	-8, -8, 2, 2, 8, 0, 0, 0, 0	; sparkle
.sparkle1_End

.sparkle2:	spriteHeader
	spritePiece	-8, -8, 2, 2, 8, 1, 1, 0, 0	; sparkle
.sparkle2_End

.sparkle3:	spriteHeader
	spritePiece	-8, -8, 2, 2, 8, 1, 0, 0, 0	; sparkle
.sparkle3_End

.sparkle4:	spriteHeader
	spritePiece	-8, -8, 2, 2, 8, 0, 1, 0, 0	; sparkle
.sparkle4_End

.blank:	spriteHeader
.blank_End

	even
