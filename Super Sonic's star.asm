; ===========================================================================
; ---------------------------------------------------------------------------
; Sprite mappings - Super Sonic's stars (from Sonic 2's Obj7E)
; ---------------------------------------------------------------------------

Map_SuperSonicStar_internal:	mappingsTable
	mappingsTableEntry.w Map_SuperSonicStar_0
	mappingsTableEntry.w Map_SuperSonicStar_1
	mappingsTableEntry.w Map_SuperSonicStar_2
	mappingsTableEntry.w Map_SuperSonicStar_1
	mappingsTableEntry.w Map_SuperSonicStar_0
	mappingsTableEntry.w Map_SuperSonicStar_5

Map_SuperSonicStar_0:	spriteHeader
	spritePiece -8, -8, 1, 1, 0, 0, 0, 0, 0
	spritePiece 0, -8, 1, 1, 0, 1, 0, 0, 0
	spritePiece -8, 0, 1, 1, 0, 0, 1, 0, 0
	spritePiece 0, 0, 1, 1, 0, 1, 1, 0, 0
Map_SuperSonicStar_0_End

Map_SuperSonicStar_1:	spriteHeader
	spritePiece -16, -16, 2, 2, 1, 0, 0, 0, 0
	spritePiece 0, -16, 2, 2, 1, 1, 0, 0, 0
	spritePiece -16, 0, 2, 2, 1, 0, 1, 0, 0
	spritePiece 0, 0, 2, 2, 1, 1, 1, 0, 0
Map_SuperSonicStar_1_End

Map_SuperSonicStar_2:	spriteHeader
	spritePiece -24, -24, 3, 3, 5, 0, 0, 0, 0
	spritePiece 0, -24, 3, 3, 5, 1, 0, 0, 0
	spritePiece -24, 0, 3, 3, 5, 0, 1, 0, 0
	spritePiece 0, 0, 3, 3, 5, 1, 1, 0, 0
Map_SuperSonicStar_2_End

Map_SuperSonicStar_5:	spriteHeader
Map_SuperSonicStar_5_End

	even
