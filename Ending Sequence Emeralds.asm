; ---------------------------------------------------------------------------
; Sprite mappings - chaos emeralds on the ending sequence and TRY AGAIN
; (Sonic 3 emeralds; 32X/tools/import_emeralds.py). Frame 1+n = emerald n.
; ---------------------------------------------------------------------------
Map_ECha_internal:	mappingsTable
	mappingsTableEntry.w	M_ECha_0
	mappingsTableEntry.w	M_ECha_1
	mappingsTableEntry.w	M_ECha_2
	mappingsTableEntry.w	M_ECha_3
	mappingsTableEntry.w	M_ECha_4
	mappingsTableEntry.w	M_ECha_5
	mappingsTableEntry.w	M_ECha_6
	mappingsTableEntry.w	M_ECha_7

M_ECha_0:	spriteHeader
	spritePiece	-8, -8, 2, 2, 0, 0, 0, 0, 0
M_ECha_0_End

M_ECha_1:	spriteHeader
	spritePiece	-4, -4, 1, 1, 4, 0, 0, 0, 0
M_ECha_1_End

M_ECha_2:	spriteHeader
	spritePiece	-4, -4, 1, 1, 5, 0, 0, 2, 0
M_ECha_2_End

M_ECha_3:	spriteHeader
	spritePiece	-4, -4, 1, 1, 6, 0, 0, 1, 0
M_ECha_3_End

M_ECha_4:	spriteHeader
	spritePiece	-4, -4, 1, 1, 7, 0, 0, 2, 0
M_ECha_4_End

M_ECha_5:	spriteHeader
	spritePiece	-4, -4, 1, 1, 8, 0, 0, 0, 0
M_ECha_5_End

M_ECha_6:	spriteHeader
	spritePiece	-4, -4, 1, 1, 9, 0, 0, 0, 0
M_ECha_6_End

M_ECha_7:	spriteHeader
	spritePiece	-4, -4, 1, 1, 10, 0, 0, 2, 0
M_ECha_7_End

	even
