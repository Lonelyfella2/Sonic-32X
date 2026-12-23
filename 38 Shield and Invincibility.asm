; ---------------------------------------------------------------------------
; Object 38 - shield and invincibility stars
; ---------------------------------------------------------------------------

; Invincibility stars' own variables (see Shi_Stars)
obStarMap	= $2A	; 14 bytes: mapping offset word, piece count, two pieces
obStarF2	= $37	; offset of the second star's frame list
obStarFrames	= $38	; frame list (long)
obStarOfs	= $3C	; angle round the ring (index into Stars_Circle)
obStarLayer	= $3D	; 0 = round Sonic, 1-3 = trailing rings
obStarCnt	= $3E	; position in the frame list (word)

ShieldItem:
		moveq	#0,d0
		move.b	obRoutine(a0),d0
		move.w	Shi_Index(pc,d0.w),d1
		jmp	Shi_Index(pc,d1.w)
; ===========================================================================
Shi_Index:	dc.w Shi_Main-Shi_Index
		dc.w Shi_Shield-Shi_Index
		dc.w Shi_Stars-Shi_Index
; ===========================================================================

Shi_Main:	; Routine 0
		addq.b	#2,obRoutine(a0)
		move.l	#Map_Shield,obMap(a0)
		move.b	#4,obRender(a0)
		move.b	#1,obPriority(a0)
		move.b	#$10,obActWid(a0)
		tst.b	obAnim(a0)	; is object a shield?
		bne.s	.stars		; if not, branch
		move.w	#make_art_tile(ArtTile_Shield,0,0),obGfx(a0)	; shield specific code
		rts	
; ===========================================================================

.stars:
		addq.b	#2,obRoutine(a0) ; goto Shi_Stars next
		move.w	#make_art_tile(ArtTile_Invincibility,0,0),obGfx(a0)
		move.b	#$20,obActWid(a0) ; stars reach 16px out, and are up to 32px wide
		lea	obStarMap(a0),a1 ; mappings are built in the object's own RAM
		move.l	a1,obMap(a0)
		move.w	#2,(a1)		; frame 0 follows the offset word
		clr.b	obFrame(a0)
		clr.w	obStarCnt(a0)
		moveq	#0,d0
		move.b	obAnim(a0),d0	; 1 = the ring round Sonic, 2-4 = the trailing rings
		subq.w	#2,d0
		bpl.s	.trail
		move.b	#4,obStarOfs(a0)
		clr.b	obStarLayer(a0)
		rts
.trail:
		move.b	d0,obStarLayer(a0)
		addq.b	#1,obStarLayer(a0) ; 1-3: how far back along Sonic's path
		add.w	d0,d0
		move.w	d0,d1
		add.w	d0,d0
		add.w	d1,d0		; *6
		lea	Stars_Layers(pc,d0.w),a1
		move.l	(a1)+,obStarFrames(a0)
		move.b	(a1)+,obStarOfs(a0)
		move.b	(a1)+,obStarF2(a0)
		rts

; Trailing rings: frame list, start angle, offset of the second star's list
Stars_Layers:
		dc.l Stars_Layer1Frames1
		dc.b 0, Stars_Layer1Frames2-Stars_Layer1Frames1
		dc.l Stars_Layer2Frames1
		dc.b 22, Stars_Layer2Frames2-Stars_Layer2Frames1
		dc.l Stars_Layer3Frames1
		dc.b 44, Stars_Layer3Frames2-Stars_Layer3Frames1
; ===========================================================================

Shi_Shield:	; Routine 2
		tst.b	(v_invinc).w	; does Sonic have invincibility?
		bne.s	.remove		; if yes, branch
		tst.b	(v_shield).w	; does Sonic have shield?
		beq.s	.delete		; if not, branch
		move.w	(v_player+obX).w,obX(a0)
		move.w	(v_player+obY).w,obY(a0)
		move.b	(v_player+obStatus).w,obStatus(a0)
		lea	(Ani_Shield).l,a1
		jsr	(AnimateSprite).l
		jmp	(DisplaySprite).l

.remove:
		rts	

.delete:
		jmp	(DeleteObject).l
; ===========================================================================

;Shi_Stars:	; Routine 4
; Sonic 2's invincibility stars (Object 35 in Sonic 2): a ring of two
; stars spinning round Sonic and three more rings trailing along his path,
; 3, 6 and 9 frames behind. Sonic 2 draws each ring as one multi-sprite
; object; Sonic 1 can't, so each ring writes a two-piece mapping frame into
; its own object RAM (obStarMap) every frame.
Shi_Stars:	; Routine 4
		tst.b	(v_invinc).w	; does Sonic have invincibility?
		beq.w	Shi_Start_Delete ; if not, branch
		tst.b	obStarLayer(a0)
		bne.s	.trail
		move.w	(v_player+obX).w,obX(a0)
		move.w	(v_player+obY).w,obY(a0)
		lea	Stars_Layer0Frames(pc),a3
	.frame0:
		move.w	obStarCnt(a0),d2
		move.b	(a3,d2.w),d5
		bpl.s	.got0
		clr.w	obStarCnt(a0)
		bra.s	.frame0
	.got0:
		addq.w	#1,obStarCnt(a0)
		move.b	d5,d4		; both stars use the same frame
		bsr.w	Stars_Build
		moveq	#9*2,d0		; 9 steps round per frame
		bra.s	.turn
; ===========================================================================

	.trail:
		moveq	#0,d1
		move.b	obStarLayer(a0),d1
		lsl.w	#2,d1
		move.w	d1,d2
		add.w	d1,d1
		add.w	d2,d1		; layer * 12 bytes = 3 positions per layer
		move.w	(v_trackpos).w,d0
		sub.b	d1,d0
		lea	(v_tracksonic).w,a1
		move.w	(a1,d0.w),obX(a0)
		move.w	2(a1,d0.w),obY(a0)
		movea.l	obStarFrames(a0),a3
	.frame:
		move.w	obStarCnt(a0),d2
		move.b	(a3,d2.w),d4	; frame of the star half way round
		bpl.s	.got
		clr.w	obStarCnt(a0)
		bra.s	.frame
	.got:
		add.b	obStarF2(a0),d2
		move.b	(a3,d2.w),d5	; frame of the first star
		addq.w	#1,obStarCnt(a0)
		bsr.w	Stars_Build
		moveq	#1*2,d0		; 1 step round per frame

	.turn:
		btst	#0,(v_player+obStatus).w ; Sonic facing left: turn the other way
		beq.s	.right
		neg.w	d0
	.right:
		add.b	d0,obStarOfs(a0)
		jmp	(DisplaySprite).l

; Write the two stars into the mapping frame: d5 = first star's frame (at
; angle obStarOfs), d4 = the other's (half way round). Frame 0 is empty.
Stars_Build:
		movea.l	obMap(a0),a2
		addq.w	#2,a2
		movea.l	a2,a4		; piece count
		clr.b	(a2)+
		lea	Stars_Circle(pc),a6
		moveq	#0,d6
		move.b	obStarOfs(a0),d6
		move.b	d5,d0
		bsr.s	.piece
		addi.w	#16*2,d6	; half way round
		move.b	d4,d0
	.piece:
		andi.w	#$3E,d6
		andi.w	#$FF,d0
		beq.s	.none
		lea	Stars_Pieces-4(pc),a1
		add.w	d0,d0
		add.w	d0,d0
		adda.w	d0,a1
		move.b	1(a6,d6.w),d1
		add.b	1(a1),d1
		move.b	d1,(a2)+	; y
		move.b	2(a1),(a2)+	; size
		clr.b	(a2)+
		move.b	3(a1),(a2)+	; tile
		move.b	(a6,d6.w),d1
		add.b	(a1),d1
		move.b	d1,(a2)+	; x
		addq.b	#1,(a4)
	.none:
		rts

; Star frames 1-8 (Sonic 2's Map_obj35): x, y, size, first tile
Stars_Pieces:
		dc.b -4, -8, $01, $00
		dc.b -4, -8, $01, $02
		dc.b -4, -8, $01, $04
		dc.b -4, -8, $01, $06
		dc.b -4, -8, $01, $08
		dc.b -8, -8, $05, $0A
		dc.b -8, -8, $05, $0E
		dc.b -$10, -$10, $0F, $12

; 32 points round a circle: x, y
Stars_Circle:
		dc.b 15, 0, 15, 3, 14, 6, 13, 8, 11, 11, 8, 13, 6, 14, 3, 15
		dc.b 0, 16, -4, 15, -7, 14, -9, 13, -12, 11, -14, 8, -15, 6, -16, 3
		dc.b -16, 0, -16, -4, -15, -7, -14, -9, -12, -12, -9, -14, -7, -15, -4, -16
		dc.b -1, -16, 3, -16, 6, -15, 8, -14, 11, -12, 13, -9, 14, -7, 15, -4

Stars_Layer0Frames:	dc.b 8, 5, 7, 6, 6, 7, 5, 8, 6, 7, 7, 6, $FF
Stars_Layer1Frames1:	dc.b 8, 7, 6, 5, 4, 3, 4, 5, 6, 7, $FF
Stars_Layer1Frames2:	dc.b 3, 4, 5, 6, 7, 8, 7, 6, 5, 4
Stars_Layer2Frames1:	dc.b 8, 7, 6, 5, 4, 3, 2, 3, 4, 5, 6, 7, $FF
Stars_Layer2Frames2:	dc.b 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3
Stars_Layer3Frames1:	dc.b 7, 6, 5, 4, 3, 2, 1, 2, 3, 4, 5, 6, $FF
Stars_Layer3Frames2:	dc.b 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2
		even
; ===========================================================================

Shi_Start_Delete:	
		jmp	(DeleteObject).l
