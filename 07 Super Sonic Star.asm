; ---------------------------------------------------------------------------
; Object 07 - Super Sonic's star trail (Sonic 2's Obj7E, via DeltaW's guide)
; Shows an expanding star where Super Sonic is when he runs at $800 or more.
; ---------------------------------------------------------------------------

SuperSonicStar:
		moveq	#0,d0
		move.b	obRoutine(a0),d0
		move.w	SuperSonicStar_Index(pc,d0.w),d1
		jmp	SuperSonicStar_Index(pc,d1.w)
; ===========================================================================
SuperSonicStar_Index:
		dc.w	SuperSonicStar_Init-SuperSonicStar_Index
		dc.w	SuperSonicStar_Main-SuperSonicStar_Index
; ===========================================================================
sstar_active:	equ objoff_30
; ===========================================================================
SuperSonicStar_Init:	; Routine 0
		addq.b	#2,obRoutine(a0)
		move.l	#Map_SuperSonicStar,obMap(a0)
		move.b	#4,obRender(a0)
		move.b	#1,obPriority(a0)
		move.b	#$18,obActWid(a0)
		move.w	#make_art_tile(ArtTile_Invincibility,0,0),obGfx(a0)
		move.l	#Art_SuperSonicStar,d1			; source
		move.w	#ArtTile_Invincibility*tile_size,d2	; destination (the invincibility stars' VRAM)
		move.w	#(Art_SuperSonicStar_End-Art_SuperSonicStar)/2,d3 ; length in words
		jsr	(QueueDMATransfer).l

SuperSonicStar_Main:	; Routine 2
		tst.b	(v_supersonic).w			; is Sonic still Super?
		beq.s	.delete					; if not, delete
		tst.b	sstar_active(a0)			; is a star expanding?
		beq.s	.chkspeed				; if not, check Sonic's speed
		subq.b	#1,obTimeFrame(a0)
		bpl.s	.display
		move.b	#1,obTimeFrame(a0)
		addq.b	#1,obFrame(a0)				; next frame
		cmpi.b	#6,obFrame(a0)				; past the last one?
		blo.s	.display
		clr.b	obFrame(a0)
		clr.b	sstar_active(a0)			; star finished
		rts
; ===========================================================================
.chkspeed:
		btst	#0,(f_playerctrl).w			; is Sonic transforming / held?
		bne.s	.hide
		move.w	(v_player+obInertia).w,d0
		bpl.s	.positive
		neg.w	d0
.positive:
		cmpi.w	#$800,d0				; fast enough?
		blo.s	.hide
		clr.b	obFrame(a0)				; start a new star
		move.b	#1,sstar_active(a0)
		move.w	(v_player+obX).w,obX(a0)
		move.w	(v_player+obY).w,obY(a0)
.display:
		jmp	(DisplaySprite).l
.hide:
		rts
; ===========================================================================
.delete:
		tst.b	(f_timecount).w				; act over?
		beq.s	.gone					; then the art doesn't matter
		moveq	#plcid_Stars,d0
		jsr	(AddPLC).l				; put the invincibility stars' art back
.gone:
		jmp	(DeleteObject).l
