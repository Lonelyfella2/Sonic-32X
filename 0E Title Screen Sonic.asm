; ---------------------------------------------------------------------------
; Object 0E - Sonic on the title screen
; ---------------------------------------------------------------------------

TitleSonic:
		moveq	#0,d0
		move.b	obRoutine(a0),d0
		move.w	TSon_Index(pc,d0.w),d1
		jmp	TSon_Index(pc,d1.w)
; ===========================================================================
tson_prevframe:	equ objoff_2E			; last title Sonic frame copied to VRAM

TSon_Index:	dc.w TSon_Main-TSon_Index
		dc.w TSon_Delay-TSon_Index
		dc.w TSon_Move-TSon_Index
		dc.w TSon_Animate-TSon_Index
; ===========================================================================

; Title Sonic art is Kosinski+ moduled. It is unpacked once into chunk RAM,
; and each frame only the tiles of the current pose go to VRAM (DPLC).
; Ported from mildannerofc/s1secretrings-disasm. On the 32X build the title's
; Mega Drive background layout is empty (the 32X draws it), so no chunk
; mappings are read while the title runs and the buffer is free.
TitleSonic_KosBuffer:	equ v_256x256&$FFFFFF
TitleSonic_ArtSize:	equ $41A0

TSon_Main:	; Routine 0
		addq.b	#2,obRoutine(a0)
		move.l	a0,-(sp)		; keep the object pointer
		lea	(KosPM_TitleSonic).l,a0
		lea	(TitleSonic_KosBuffer).l,a1
		move.w	(a0)+,d2		; moduled header: work out the module count
		move.w	d2,d3
		andi.w	#$F000,d2
		rol.w	#4,d2
		andi.w	#$0FFF,d3
		seq.b	d3
		add.b	d3,d2
		addq.b	#1,d2
		moveq	#0,d3
		move.b	d2,d3
.decompressModule:
		jsr	(KosPlusDec).l
		subq.w	#1,d3
		bne.s	.decompressModule
		movea.l	(sp)+,a0
		move.w	#$F0+TitleLogoShift,obX(a0)
		move.w	#$DE,obScreenY(a0) ; position is fixed to screen
		move.l	#Map_TSon,obMap(a0)
		move.w	#make_art_tile(ArtTile_Title_Sonic,1,0),obGfx(a0)
		move.b	#1,obPriority(a0)
		move.b	#$FF,tson_prevframe(a0) ; force the first tile upload
		move.b	#29,obDelayAni(a0) ; set time delay to 0.5 seconds
		lea	(Ani_TSon).l,a1
		bsr.w	AnimateSprite
		bsr.w	TSon_LoadGfx

TSon_Delay:	;Routine 2
		subq.b	#1,obDelayAni(a0) ; subtract 1 from time delay
		bpl.s	.wait		; if time remains, branch
		addq.b	#2,obRoutine(a0) ; go to next routine
		bra.w	DisplaySprite

.wait:
		rts	
; ===========================================================================

TSon_Move:	; Routine 4
		subq.w	#8,obScreenY(a0) ; move Sonic up
		cmpi.w	#$96,obScreenY(a0) ; has Sonic reached final position?
		bne.s	.display	; if not, branch
		addq.b	#2,obRoutine(a0)

.display:
		bra.w	DisplaySprite

		rts	
; ===========================================================================

TSon_Animate:	; Routine 6
		lea	(Ani_TSon).l,a1
		bsr.w	AnimateSprite
		bsr.w	TSon_LoadGfx
		bra.w	DisplaySprite

; ---------------------------------------------------------------------------
; Queue the tiles of the current frame for VRAM, if the frame changed.
; ---------------------------------------------------------------------------

TSon_LoadGfx:
		moveq	#0,d0
		move.b	obFrame(a0),d0
		cmp.b	tson_prevframe(a0),d0
		beq.s	.return
		move.b	d0,tson_prevframe(a0)
		lea	(DPLC_TSon).l,a2
		move.w	#ArtTile_Title_Sonic*tile_size,d4
		move.l	#TitleSonic_KosBuffer,d6
		move.w	sr,-(sp)
		disable_ints			; keep the DMA queue entries whole
		jsr	(LoadDynPLC).l
		move.w	(sp)+,sr
.return:
		rts
	