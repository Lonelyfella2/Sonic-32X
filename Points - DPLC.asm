; ---------------------------------------------------------------------------
; Dynamic pattern loading cues - points that appear when you destroy something
; (art: artunc/Points.unc; each frame loads only its own tiles)
; ---------------------------------------------------------------------------
PointsDynPLC:	mappingsTable
	mappingsTableEntry.w	DPLC_Poi_100
	mappingsTableEntry.w	DPLC_Poi_200
	mappingsTableEntry.w	DPLC_Poi_500
	mappingsTableEntry.w	DPLC_Poi_1000
	mappingsTableEntry.w	DPLC_Poi_10
	mappingsTableEntry.w	DPLC_Poi_1000
	mappingsTableEntry.w	DPLC_Poi_1000

DPLC_Poi_100:	dplcHeader
	dplcEntry	2, 0
DPLC_Poi_100_End

DPLC_Poi_200:	dplcHeader
	dplcEntry	2, 2
DPLC_Poi_200_End

DPLC_Poi_500:	dplcHeader
	dplcEntry	2, 4
DPLC_Poi_500_End

DPLC_Poi_1000:	dplcHeader
	dplcEntry	3, 6
DPLC_Poi_1000_End

DPLC_Poi_10:	dplcHeader
	dplcEntry	1, 6
DPLC_Poi_10_End

	even
