; ---------------------------------------------------------------------------
; Object 05 - spindash dust (from the Sonic 1 Spindash disassembly)
; Lives in v_spindust; shown while Sonic charges a spindash on the ground.
; Its art is DMA'd per frame to ArtTile_SpinDust (9 tiles).
; ---------------------------------------------------------------------------

SpinDust:
		tst.b	obRoutine(a0)			; set up yet?
		bne.s	SpinDust_Main
		addq.b	#2,obRoutine(a0)
		move.l	#Map_SpinDust,obMap(a0)
		ori.b	#4,obRender(a0)
		move.b	#1,obPriority(a0)		; in front of Sonic
		move.b	#32/2,obActWid(a0)
		move.w	#make_art_tile(ArtTile_SpinDust,0,0),obGfx(a0)
		st.b	objoff_30(a0)			; no frame loaded yet

SpinDust_Main:
		lea	(v_player).w,a2
		tst.b	spindash_flag(a2)		; charging a spindash?
		beq.s	.hide
		btst	#1,obStatus(a2)			; in the air?
		bne.s	.hide
		cmpi.b	#4,obRoutine(a2)		; hurt or dying?
		bhs.s	.hide
		move.w	obX(a2),obX(a0)
		move.w	obY(a2),obY(a0)
		moveq	#%00000111,d0			; Sonic's flip bits and coordinate mode
		and.b	obRender(a2),d0
		move.b	d0,obRender(a0)
		btst	#0,(v_framebyte).w		; animate every other frame
		bne.s	.load
		move.b	obFrame(a0),d0
		addq.b	#1,d0
		cmpi.b	#7,d0
		blo.s	.ok
		moveq	#0,d0
.ok:
		move.b	d0,obFrame(a0)
.load:
		move.b	obFrame(a0),d0
		cmp.b	objoff_30(a0),d0		; frame's tiles already loaded?
		beq.s	.display
		move.b	d0,objoff_30(a0)
		lea	(DustDynPLC).l,a2
		move.w	#ArtTile_SpinDust*tile_size,d4
		move.l	#Art_SpinDust,d6
		jsr	(LoadDynPLC).l
.display:
		jmp	(DisplaySprite).l
.hide:
		st.b	objoff_30(a0)			; reload the frame next time
		rts
