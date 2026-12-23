; ---------------------------------------------------------------------------
; Object 4B - giant ring for entry to special stage
; ---------------------------------------------------------------------------

GiantRing:
		moveq	#0,d0
		move.b	obRoutine(a0),d0
		move.w	GRing_Index(pc,d0.w),d1
		jmp	GRing_Index(pc,d1.w)
; ===========================================================================
GRing_Index:	dc.w GRing_Main-GRing_Index
		dc.w GRing_Animate-GRing_Index
		dc.w GRing_Collect-GRing_Index
		dc.w GRing_Delete-GRing_Index
; ===========================================================================

GRing_Main:	; Routine 0
		move.l	#Map_GRing,obMap(a0)
		move.w	#make_art_tile(ArtTile_Giant_Ring,1,0),obGfx(a0)
		ori.b	#4,obRender(a0)
		move.b	#$40,obActWid(a0)
		tst.b	obRender(a0)
		bpl.s	GRing_Animate
		cmpi.b	#7,(v_emeralds).w ; do you have all 7 emeralds?
		beq.w	GRing_Delete	; if yes, branch
		cmpi.w	#50,(v_rings).w	; do you have at least 50 rings?
		bhs.s	GRing_Okay	; if yes, branch
		rts	
; ===========================================================================

GRing_Okay:
		addq.b	#2,obRoutine(a0)
		move.b	#2,obPriority(a0)
		move.b	#$52,obColType(a0)
		move.b	#1,(v_gfxbigring).w	; start loading the giant ring's frames (LoadRingFrame)
		st.b	(v_ani2_prev).w		; load the current frame now

GRing_Animate:	; Routine 2
		out_of_range.w	.offscreen
		bra.w	DisplaySprite
.offscreen:
		cmpi.b	#1,(v_gfxbigring).w	; (leave the flash alone)
		bne.s	.delete
		clr.b	(v_gfxbigring).w	; stop loading its frames
.delete:
		bra.w	DeleteObject
; ===========================================================================

GRing_Collect:	; Routine 4
		subq.b	#2,obRoutine(a0)
		move.b	#0,obColType(a0)
		; hide Sonic the moment he touches the ring, and stop him there
		move.b	#1,(f_bigring).w	; (also stops Sonic getting bonuses)
		move.b	#$81,(f_playerctrl).w	; no control, no physics, no touching objects
		moveq	#0,d0
		move.w	d0,(v_player+obVelX).w
		move.w	d0,(v_player+obVelY).w
		move.w	d0,(v_player+obInertia).w
		bsr.w	FindFreeObj
		bne.w	GRing_PlaySnd
		_move.b	#id_RingFlash,obID(a1) ; load giant ring flash object
		move.w	obX(a0),obX(a1)
		move.w	obY(a0),obY(a1)
		move.l	a0,objoff_3C(a1)
		move.w	(v_player+obX).w,d0
		cmp.w	obX(a0),d0	; has Sonic come from the left?
		blo.s	GRing_PlaySnd	; if yes, branch
		bset	#0,obRender(a1)	; reverse flash	object

GRing_PlaySnd:
		move.w	#sfx_GiantRing,d0
		jsr	(PlaySound_Special).l	; play giant ring sound
		bra.w	GRing_Animate
; ===========================================================================

GRing_Delete:	; Routine 6
		bra.w	DeleteObject
