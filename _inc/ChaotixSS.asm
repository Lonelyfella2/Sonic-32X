; ===========================================================================
; ---------------------------------------------------------------------------
; 3D special stage (Knuckles' Chaotix style) - 68000 side
;
; The stage itself (tube, spheres, bombs, Sonic, the sky) is drawn and run
; by the master SH-2 (32X/sh2/ss.c). The 68000 sets it up, sends the pad
; and the fade level every VBlank (Mars_SendBG), keeps the sphere counter on
; plane A, plays the sounds, and at the end awards the emerald and shows
; Sonic 1's special stage results.
;
; The original Sonic 1 stage still runs for the attract-mode demo.
; ---------------------------------------------------------------------------

CSS_TextTile:	equ make_art_tile(ArtTile_Level_Select_Font,3,1)

ChaotixSS:
		tst.w	(f_demo).w
		beq.s	.play
		jmp	(ChaotixSS_Original).l	; the attract demo plays the old stage
.play:
		move.w	#sfx_EnterSS,d0
		jsr	(PlaySound_Special).l
		jsr	(PaletteWhiteOut).l
		disable_ints
		lea	(vdp_control_port).l,a6
		move.w	#$8004,(a6)		; H-int off
		move.w	#$8B00,(a6)		; full-screen scrolling
		move.w	#$8200+(vram_fg>>10),(a6)
		move.w	#$8400+(vram_bg>>13),(a6)
		move.w	#$9001,(a6)		; 64x32 planes
		move.w	#$8700,(a6)		; backdrop colour 0
		disable_display
		jsr	(ClearScreen).l
		clearRAM v_objspace,v_objspace_end

		locVRAM	0			; tile 0 blank (spaces)
		moveq	#8-1,d0
.blank:
		move.l	#0,(vdp_data_port).l
		dbf	d0,.blank
		lea	(vdp_data_port).l,a6
		locVRAM	ArtTile_Level_Select_Font*tile_size,4(a6)
		lea	(Art_Text).l,a5
		move.w	#(Art_Text_End-Art_Text)/2-1,d1
.font:
		move.w	(a5)+,(a6)
		dbf	d1,.font

		moveq	#palid_LevelSel,d0
		jsr	(PalLoad_Fade).l
		move.w	#cBlack,(v_palette_fading).w	; backdrop

		; which emerald: the same choice as Sonic 1's SS_Load
		jsr	(ChaotixSS_PickStage).l
		move.b	d0,(v_mars_ssstage).w

		; ROM offsets of the stage data and of the SH-2 program, then go
		lea	(mars_comm0).l,a1
		move.l	#ChaotixSS_Data-ROM_Base,4(a1)
		move.l	#SH2_Program-StartOfRom,8(a1)	; the header part is not phased
		move.w	#64,(v_mars_ssbri).w	; white, like the screen it fades in from
		st	(f_mars_bgoff).w
		st	(f_mars_ss).w		; Mars_SendBG starts the stage

		lea	(ChaotixSS_Text_Get).l,a1
		move.l	#$40000003+(($C*$80+8*2)<<16),d4
		bsr.w	ChaotixSS_DrawText

		move.b	#bgm_SS,d0
		jsr	(PlaySound_Special).l
		enable_ints
		enable_display

		; wait for the SH-2 to unpack the stage (at most 2 seconds)
		move.w	#120,d5
.wait:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		cmpi.w	#1,(mars_comm0+8).l
		beq.s	.ready
		dbf	d5,.wait
.ready:
		bsr.w	ChaotixSS_DrawCounter	; the counts are only valid from now on
		; fade in from white: the 32X layer through v_mars_ssbri, plane A
		; through the Mega Drive palette
		; The Mega Drive palette isn't faded: Sonic 1's fades step red, green
		; and blue one after another, which flashes the border (the backdrop)
		; pink and green. The backdrop stays black and the text appears once
		; the 32X layer has faded in.
		move.w	#64,(v_mars_ssbri).w
		lea	(v_palette).w,a0
		moveq	#$40-1,d0
.black:
		move.w	#cBlack,(a0)+
		dbf	d0,.black
		moveq	#32-1,d5
.fadein:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		subq.w	#1,(v_mars_ssbri).w
		dbf	d5,.fadein
		move.w	#32,(v_mars_ssbri).w
		lea	(v_palette_fading).w,a0
		lea	(v_palette).w,a1
		moveq	#$40/2-1,d0
.palcopy:
		move.l	(a0)+,(a1)+
		dbf	d0,.palcopy

		clr.w	(v_mars_ssevents).w
		move.w	#180,(v_mars_sstext).w	; "GET nn BLUE SPHERES" stays 3 seconds

; ---------------------------------------------------------------------------
ChaotixSS_Loop:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		btst	#bitStart,(v_jpadpress1).w	; Start pauses
		beq.s	.nopause
		bsr.w	ChaotixSS_Pause
.nopause:
		bsr.w	ChaotixSS_DrawCounter
		bsr.w	ChaotixSS_Sounds
		tst.w	(v_mars_sstext).w
		beq.s	.text_gone
		subq.w	#1,(v_mars_sstext).w
		bne.s	.text_gone
		lea	(ChaotixSS_Text_Blank).l,a1
		move.l	#$40000003+(($C*$80+8*2)<<16),d4
		bsr.w	ChaotixSS_DrawText
.text_gone:
		move.w	(mars_comm0+8).l,d0
		cmpi.w	#2,d0
		beq.s	ChaotixSS_Cleared
		cmpi.w	#3,d0
		beq.s	ChaotixSS_Failed
		bra.s	ChaotixSS_Loop

ChaotixSS_Cleared:
		cmpi.b	#7,(v_emeralds).w
		beq.s	.have
		moveq	#0,d0
		move.b	(v_emeralds).w,d0
		lea	(v_emldlist).w,a2
		move.b	(v_mars_ssstage).w,(a2,d0.w)
		addq.b	#1,(v_emeralds).w
.have:
		move.w	#bgm_Emerald,d0
		jsr	(PlaySound_Special).l
		lea	(ChaotixSS_Text_Got).l,a1
		bra.s	ChaotixSS_End

ChaotixSS_Failed:
		lea	(ChaotixSS_Text_Bad).l,a1

ChaotixSS_End:
		move.l	#$40000003+(($C*$80+8*2)<<16),d4
		bsr.w	ChaotixSS_DrawText
		move.w	#150,d5
.hold:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		bsr.w	ChaotixSS_DrawCounter
		dbf	d5,.hold

		; fade to white: the 32X layer only; the text turns white with it
		; and the backdrop (border) stays black
		lea	(v_palette+2).w,a0
		moveq	#$40-2,d0
.white:
		move.w	#cWhite,(a0)+
		dbf	d0,.white
		moveq	#32-1,d5
.fadeout:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		addq.w	#1,(v_mars_ssbri).w
		dbf	d5,.fadeout

		; stop the stage, and wait until the SH-2 has put the Green Hill
		; data back (at most 2 seconds)
		move.w	(mars_comm0+4).l,d0
		move.w	d0,(v_rings).w		; spheres count as rings for the bonus
		move.b	#1,(v_mars_ssbri).w	; tells Mars_SendBG to end the stage
		move.w	#120,d5
.restore:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		cmpi.w	#4,(mars_comm0+8).l
		beq.s	.restored
		dbf	d5,.restore
.restored:
		sf	(f_mars_ss).w
		clr.w	(v_mars_ssbri).w
		move.b	#id_Level,(v_gamemode).w
		cmpi.w	#(id_SBZ<<8)+3,(v_zone).w
		blo.s	.zoneok
		clr.w	(v_zone).w
.zoneok:
		jmp	(SS_ShowResults).l

; ---------------------------------------------------------------------------
; Pause until Start is pressed again. Mars_SendBG stops the stage clock while
; f_pause is set, so the SH-2 holds the picture still; the music pauses too.
; ---------------------------------------------------------------------------
ChaotixSS_Pause:
		move.w	#1,(f_pause).w
		move.b	#1,(v_snddriver_ram.f_pausemusic).w
		; PAUSE uses palette line 1's white, black, grey and ring colours,
		; which the special stage's palette doesn't have there: lend them
		lea	(v_palette+$20).w,a0
		movem.l	(a0),d0-d7
		movem.l	d0-d7,-(sp)
		move.w	#cBlack,1*2(a0)
		move.w	#$EEE,6*2(a0)
		move.w	#$C66,8*2(a0)
		move.w	#$0EE,12*2(a0)
		move.w	#$08C,13*2(a0)
		move.w	#$048,14*2(a0)
		jsr	(Pause_ShowText).l
.loop:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		btst	#bitStart,(v_jpadpress1).w
		beq.s	.loop
		move.b	#$80,(v_snddriver_ram.f_pausemusic).w
		clr.w	(f_pause).w
		movem.l	(sp)+,d0-d7
		movem.l	d0-d7,(v_palette+$20).w
		jmp	(Pause_HideText).l

; ---------------------------------------------------------------------------
; d0 = emerald for the next stage (Sonic 1's choice), v_lastspecial moves on
; ---------------------------------------------------------------------------
ChaotixSS_PickStage:
.again:
		moveq	#0,d0
		move.b	(v_lastspecial).w,d0
		addq.b	#1,(v_lastspecial).w
		cmpi.b	#7,(v_lastspecial).w	; seven stages, one per emerald
		blo.s	.chk
		move.b	#0,(v_lastspecial).w
.chk:
		cmpi.b	#7,(v_emeralds).w
		beq.s	.done
		moveq	#0,d1
		move.b	(v_emeralds).w,d1
		subq.b	#1,d1
		blo.s	.done
		lea	(v_emldlist).w,a3
.loop:
		cmp.b	(a3,d1.w),d0
		beq.s	.again			; already have this one
		dbf	d1,.loop
.done:
		rts

; ---------------------------------------------------------------------------
; Sphere counter "nn / nn" at the top of plane A
; ---------------------------------------------------------------------------
ChaotixSS_DrawCounter:
		lea	(vdp_data_port).l,a6
		move.l	#$40000003+((1*$80+2*2)<<16),4(a6)	; row 1, column 2
		move.w	#CSS_TextTile+('B'-$33),(a6)
		move.w	#CSS_TextTile+('L'-$33),(a6)
		move.w	#CSS_TextTile+('U'-$33),(a6)
		move.w	#CSS_TextTile+('E'-$33),(a6)
		move.w	#0,(a6)
		move.w	(mars_comm0+4).l,d0
		move.w	d0,(v_rings).w		; spheres also count as rings (results bonus)
		bsr.s	.num3
		move.w	#0,(a6)
		move.w	#CSS_TextTile+('O'-$33),(a6)
		move.w	#CSS_TextTile+('F'-$33),(a6)
		move.w	#0,(a6)
		move.w	(mars_comm0+6).l,d0
.num3:
		andi.l	#$FFFF,d0
		divu.w	#100,d0
		bsr.s	.digit
		clr.w	d0
		swap	d0
		divu.w	#10,d0
		bsr.s	.digit
		swap	d0
.digit:
		move.w	d0,d1
		andi.w	#$F,d1
		addi.w	#CSS_TextTile,d1
		move.w	d1,(a6)
		rts

; a1 = text (ends with 0), d4 = VDP write command for the start
ChaotixSS_DrawText:
		lea	(vdp_data_port).l,a6
		move.l	d4,4(a6)
.loop:
		moveq	#0,d0
		move.b	(a1)+,d0
		beq.s	.ret
		cmpi.b	#' ',d0
		bne.s	.char
		move.w	#0,(a6)
		bra.s	.loop
.char:
		cmpi.w	#$40,d0
		blo.s	.num
		subq.w	#3,d0
.num:
		subi.w	#$30,d0
		addi.w	#CSS_TextTile,d0
		move.w	d0,(a6)
		bra.s	.loop
.ret:
		rts

ChaotixSS_Text_Get:	dc.b "COLLECT THE BLUE SPHERES",0
ChaotixSS_Text_Blank:	dc.b "                        ",0
ChaotixSS_Text_Got:	dc.b "   YOU GOT AN EMERALD   ",0
ChaotixSS_Text_Bad:	dc.b "        TOO BAD         ",0
		even

; Sounds for what the SH-2 reports (COMM10: low byte spheres, bits 8-11 bombs, 12-15 jumps)
ChaotixSS_Sounds:
		move.w	(mars_comm0+10).l,d1
		move.w	(v_mars_ssevents).w,d2
		move.w	d1,(v_mars_ssevents).w
		cmp.b	d1,d2
		beq.s	.nosphere
		move.w	d1,-(sp)
		move.w	d2,-(sp)
		move.b	#sfx_Ring,d0
		jsr	(PlaySound_Special).l
		move.w	(sp)+,d2
		move.w	(sp)+,d1
.nosphere:
		lsr.w	#8,d1
		lsr.w	#8,d2
		move.b	d1,d3
		move.b	d2,d4
		andi.b	#$F,d1			; bits 8-11: bomb hits
		andi.b	#$F,d2
		cmp.b	d1,d2
		beq.s	.nobomb
		move.b	#sfx_Bomb,d0
		jsr	(PlaySound_Special).l
.nobomb:
		andi.b	#$F0,d3			; bits 12-15: jumps
		andi.b	#$F0,d4
		cmp.b	d3,d4
		beq.s	.nojump
		move.b	#sfx_Jump,d0
		jsr	(PlaySound_Special).l
.nojump:
		rts

ChaotixSS_Data:	binclude "32X/ss/ss_data.bin"
		even

; ---------------------------------------------------------------------------
; Labyrinth Zone background for the 32X layer (32X/sh2/mars_bg.py): palette,
; strips and map. The SH-2 copies it into SDRAM when the zone starts.
; (Kept here with the other big 32X data; used by 32X/MarsBG.asm.)
; ---------------------------------------------------------------------------
		align	4
Mars_LZBackground:
		binclude	"32X/sh2/lz_bg.bin"
		even

; ---------------------------------------------------------------------------
; Marble Zone background for the 32X layer (32X/sh2/mars_bg_mz.py): palette,
; tiles, blocks and the outdoor and indoor maps. The SH-2 copies it into
; SDRAM when the zone starts.
; ---------------------------------------------------------------------------
		align	4
Mars_MZBackground:
		binclude	"32X/sh2/mz_bg.bin"
		even
