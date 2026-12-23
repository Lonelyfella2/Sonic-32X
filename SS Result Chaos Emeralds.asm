; ---------------------------------------------------------------------------
; Sprite mappings - chaos emeralds from the special stage results screen
; (Sonic 3 tally emeralds; 32X/tools/import_emeralds.py)
; ---------------------------------------------------------------------------
Map_SSRC_internal:	mappingsTable
	mappingsTableEntry.w	M_SSRC_0
	mappingsTableEntry.w	M_SSRC_1
	mappingsTableEntry.w	M_SSRC_2
	mappingsTableEntry.w	M_SSRC_3
	mappingsTableEntry.w	M_SSRC_4
	mappingsTableEntry.w	M_SSRC_5
	mappingsTableEntry.w	M_SSRC_6
	mappingsTableEntry.w	M_SSRC_7

M_SSRC_0:	spriteHeader
	spritePiece	-8, -8, 2, 2, $0, 0, 0, 1, 0
M_SSRC_0_End

M_SSRC_1:	spriteHeader
	spritePiece	-8, -8, 2, 2, $4, 0, 0, 1, 0
M_SSRC_1_End

M_SSRC_2:	spriteHeader
	spritePiece	-8, -8, 2, 2, $8, 0, 0, 1, 0
M_SSRC_2_End

M_SSRC_3:	spriteHeader
	spritePiece	-8, -8, 2, 2, $C, 0, 0, 1, 0
M_SSRC_3_End

M_SSRC_4:	spriteHeader
	spritePiece	-8, -8, 2, 2, $10, 0, 0, 2, 0
M_SSRC_4_End

M_SSRC_5:	spriteHeader
	spritePiece	-8, -8, 2, 2, $14, 0, 0, 2, 0
M_SSRC_5_End

M_SSRC_6:	spriteHeader
	spritePiece	-8, -8, 2, 2, $18, 0, 0, 2, 0
M_SSRC_6_End

M_SSRC_7:	spriteHeader	; blank frame
M_SSRC_7_End

	even
