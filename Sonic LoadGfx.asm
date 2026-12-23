; ---------------------------------------------------------------------------
; Sonic DPLC loading subroutine
; ---------------------------------------------------------------------------

; LoadSonicDynPLC:
Sonic_LoadGfx:
		; Super Sonic draws with palette line 1 (ring yellows), so badniks and
		; animals that share Sonic's blues on line 0 keep their colours.
		move.w	obGfx(a0),d1
		andi.w	#$9FFF,d1				; keep priority + tile, clear palette line
		tst.b	(v_supersonic).w
		beq.s	.setpal
		ori.w	#$2000,d1				; Super: palette line 1
.setpal:
		cmp.w	obGfx(a0),d1				; palette line changed?
		beq.s	.palsame
		move.w	d1,obGfx(a0)
		st	(v_sonframenum).w			; reload the art in the matching colours
.palsame:
		move.b	obFrame(a0),d0				; get Sonic's current frame
		cmp.b	(v_sonframenum).w,d0			; has the frame changed?
		beq.s	.end					; if not, nothing to do
		move.b	d0,(v_sonframenum).w			; update cached frame number
		move.w	#ArtTile_Sonic*tile_size,d4		; starting VRAM tile
		cmpi.b	#fr_SuperFirst,d0			; a Super Sonic frame?
		bhs.s	.super					; if yes, branch
		lea	(SonicDynPLC).l,a2			; load Sonic DPLC table
		move.l	#Art_Sonic,d6				; base Sonic art pointer
		tst.b	(v_supersonic).w
		beq.s	.load
		move.l	#Mars_SonicLine1Art_Off,d6		; recoloured for line 1 (32X/tools/make_super_line1.py)
.load:
		jmp	(LoadDynPLC).l				; load DPLC
.super:
		subi.b	#fr_SuperFirst,d0
		lea	(SuperSonicDynPLC).l,a2			; Super Sonic DPLC table
		move.l	#Mars_SuperSonicArt_Off,d6		; Super Sonic's art: ROM offset past the 68000's 1MB
		tst.b	(v_supersonic).w
		beq.s	.superload
		move.l	#Mars_SuperSonicLine1Art_Off,d6		; recoloured for line 1
.superload:
		jmp	(LoadDynPLC).l				; (the VDP DMAs it with RV=1)
.end:
		rts						; return
; End of function Sonic_LoadGfx