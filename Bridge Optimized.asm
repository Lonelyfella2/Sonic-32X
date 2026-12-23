; ---------------------------------------------------------------------------
; Sprite mappings - Optimized GHZ bridge (12 logs, one sprite per log)
; Each frame is one bend of the whole bridge: _Left/_Right for Sonic standing
; on the left/right half, 6 bend steps each.
; ---------------------------------------------------------------------------

Map_OptiBridge_Idle:	mappingsTable
	mappingsTableEntry.w	BriOpti_Idle

BriOpti_Idle:	spriteHeader
	spritePiece	-96, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -8, 2, 2, 0, 0, 0, 0, 0
BriOpti_Idle_End

	even

Map_OptiBridge_Right:	mappingsTable
	mappingsTableEntry.w	BriOpti_R1
	mappingsTableEntry.w	BriOpti_R2
	mappingsTableEntry.w	BriOpti_R3
	mappingsTableEntry.w	BriOpti_R4
	mappingsTableEntry.w	BriOpti_R5
	mappingsTableEntry.w	BriOpti_R6

BriOpti_R1:	spriteHeader
	spritePiece	-96, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_R1_End

BriOpti_R2:	spriteHeader
	spritePiece	-96, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_R2_End

BriOpti_R3:	spriteHeader
	spritePiece	-96, -8, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_R3_End

BriOpti_R4:	spriteHeader
	spritePiece	-96, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -5, 2, 2, 0, 0, 0, 0, 0
BriOpti_R4_End

BriOpti_R5:	spriteHeader
	spritePiece	-96, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_R5_End

BriOpti_R6:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, 3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, 4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, 3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_R6_End

	even

Map_OptiBridge_Left:	mappingsTable
	mappingsTableEntry.w	BriOpti_L1
	mappingsTableEntry.w	BriOpti_L2
	mappingsTableEntry.w	BriOpti_L3
	mappingsTableEntry.w	BriOpti_L4
	mappingsTableEntry.w	BriOpti_L5
	mappingsTableEntry.w	BriOpti_L6

BriOpti_L1:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -7, 2, 2, 0, 0, 0, 0, 0
BriOpti_L1_End

BriOpti_L2:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -8, 2, 2, 0, 0, 0, 0, 0
BriOpti_L2_End

BriOpti_L3:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -7, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -8, 2, 2, 0, 0, 0, 0, 0
BriOpti_L3_End

BriOpti_L4:	spriteHeader
	spritePiece	-96, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, -2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -7, 2, 2, 0, 0, 0, 0, 0
BriOpti_L4_End

BriOpti_L5:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -5, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -7, 2, 2, 0, 0, 0, 0, 0
BriOpti_L5_End

BriOpti_L6:	spriteHeader
	spritePiece	-96, -6, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-80, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-64, 0, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-48, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-32, 3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	-16, 4, 2, 2, 0, 0, 0, 0, 0
	spritePiece	0, 3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	16, 2, 2, 2, 0, 0, 0, 0, 0
	spritePiece	32, 1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	48, -1, 2, 2, 0, 0, 0, 0, 0
	spritePiece	64, -3, 2, 2, 0, 0, 0, 0, 0
	spritePiece	80, -6, 2, 2, 0, 0, 0, 0, 0
BriOpti_L6_End

	even
