; ===========================================================================
; 32X background layer - 68000 side
; ---------------------------------------------------------------------------
; In Green Hill Zone (acts 1-3, demos) and on the title screen, the Mega Drive
; background plane is left empty and the background is drawn by the SH-2s on
; the 32X layer instead (see 32X/sh2/main.c). Every frame the 68000 posts the
; scroll positions that Deform_GHZ computed, so each section of the new
; background moves at the same speed as the original one, plus a brightness
; value so the 32X layer follows the Mega Drive palette fades.
;
; COMM registers written here (68000 view, $A15120+n):
;   0 upper clouds X    2 middle clouds X    4 lower clouds X
;   6 mountains X       8 hills X           10 camera X
;  12 brightness<<8 | background Y   (brightness 0-32 dark, 33-64 white,
;                                     $FF = 32X background off)
;
; In Labyrinth Zone (and SBZ act 3, which uses its art) the 32X layer shows
; art/lz_bg.png instead; brightness bit 7 says so, and the SH-2 swaps the
; background data in SDRAM when that changes:
;   0 camera X          2 water line on screen (0-224)
;   4/6 ROM offset of Mars_LZBackground       8/10 ROM offset of the SH-2 program
;  12 ($80|brightness)<<8 | background Y (0-32)
; In Marble Zone the 32X layer shows art/mz_bg_outdoor.png above
; art/mz_bg_indoor.png (32X/sh2/mars_bg_mz.py); the SH-2 works out each
; section's speed from the camera:
;   0 camera X          2 picture row at the top of the screen
;   4/6 ROM offset of Mars_MZBackground       8/10 ROM offset of the SH-2 program
;  12 ($80|brightness)<<8 | $80 | torch frame (0-3)
; In Spring Yard, Star Light, Scrap Brain (acts 1-3) and the Final Zone the
; 32X layer shows a banded background (32X/sh2/mars_bg_gen.py: art/syz_bg_*.png,
; slz_bg.png, sbz_bg.png, sbz3_bg.png, fz_bg.png); each <zone>_bg.bin is
; appended to the ROM at Mars_<zone>Background_Off by build.lua:
;   0 camera X          2 background Y (v_bgscreenposy)
;   4/6 ROM offset of <zone>_bg.bin    8 frame count    10 first line under water (224: none)
;  12 ($80|brightness)<<8 | $C0
; (COMM14 belongs to the PWM sample player, see 32X/MarsPCM.asm.)
; ===========================================================================

; ---------------------------------------------------------------------------
; Mars_SendBG: post the current background state to the SH-2s.
; Called at the end of Deform_GHZ and from every VBlank. Preserves registers.
; ---------------------------------------------------------------------------
Mars_SendBG:
		move.w	sr,-(sp)
		move.w	#$2700,sr		; VBlank must not interleave with a mid-frame send
		movem.l	d0-d3/a0-a2,-(sp)
		lea	(mars_comm0).l,a1

		tst.b	(f_mars_ss).w		; 3D special stage running?
		bne.w	.ss
		tst.b	(f_mars_sega).w		; SEGA intro (GM_Sega picks the frame)?
		bne.w	.sega
		tst.b	(f_mars_bgoff).w	; forced off (title intro, level select)?
		bne.w	.off
		move.b	(v_gamemode).w,d0
		andi.b	#$7F,d0
		cmpi.b	#id_Title,d0
		beq.s	.ghz
		cmpi.b	#id_Demo,d0
		beq.s	.zone
		cmpi.b	#id_Ending,d0		; the ending sequence is in Green Hill
		beq.s	.ending
		cmpi.b	#id_Level,d0
		bne.w	.off
.zone:
		cmpi.w	#(id_LZ<<8)+3,(v_zone).w	; Scrap Brain act 3 (LZ's 4th act): brown pipe wall
		beq.w	.sbz3
		cmpi.b	#id_LZ,(v_zone).w	; Labyrinth Zone
		beq.s	.lz
		cmpi.b	#id_MZ,(v_zone).w	; Marble Zone
		beq.w	.mz
		cmpi.b	#id_SYZ,(v_zone).w	; Spring Yard Zone
		beq.w	.syz
		cmpi.b	#id_SLZ,(v_zone).w	; Star Light Zone
		beq.w	.slz
		cmpi.w	#(id_SBZ<<8)+2,(v_zone).w	; Final Zone (SBZ's 3rd act): grey pipe wall
		beq.w	.fz
		cmpi.b	#id_SBZ,(v_zone).w	; Scrap Brain acts 1-2
		beq.w	.sbz
		tst.b	(v_zone).w		; Green Hill Zone
		bne.w	.off
.ghz:
		bra.w	.on
.ending:
		cmpi.b	#id_EndZ,(v_zone).w
		beq.w	.on
		bra.w	.off
; Labyrinth Zone (art/lz_bg.png): camera X, the water line on screen, where
; lz_bg.bin and the SH-2 program are in ROM, and how far down the level the
; camera is. The SH-2s work out each slice's speed (32X/sh2/main.c).
.lz:
		move.w	(v_screenposx).w,(a1)+		; COMM0: camera X
		move.w	(v_waterpos1).w,d0
		sub.w	(v_screenposy).w,d0		; water line on screen
		bpl.s	.lzwet
		moveq	#0,d0
.lzwet:
		cmpi.w	#224,d0
		bls.s	.lzwater
		move.w	#224,d0
.lzwater:
		move.w	d0,(a1)+			; COMM2: first line under water
		move.l	#Mars_LZBackground-ROM_Base,(a1)+	; COMM4/6
		move.l	#SH2_Program-StartOfRom,(a1)+	; COMM8/10 (header part is not phased)
		moveq	#0,d3				; background Y: camera Y scaled
		move.w	(v_limitbtm2).w,d1		; to 0-32 over the level's height
		ble.s	.lzgoty
		move.w	(v_screenposy).w,d0
		ble.s	.lzgoty
		cmp.w	d1,d0
		bhs.s	.lzbottom
		ext.l	d0
		lsl.l	#5,d0
		divu.w	d1,d0
		move.b	d0,d3
		bra.s	.lzgoty
.lzbottom:
		moveq	#32,d3
.lzgoty:
		lea	(mars_comm0+12).l,a1
		bsr.w	.brightness
		ori.w	#$8000,d0			; brightness bit 7: Labyrinth Zone
		move.b	d3,d0
		move.w	d0,(a1)				; COMM12 last
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts

; Marble Zone: the picture row follows Deform_MZ's background Y ($200 +
; 3/4 of how far the camera is below $1C8). The outdoor picture is 48 rows
; taller than the original's (more sky), so row 48 lines up with the
; original's top and the indoor wall starts where it did. The extra sky
; shows while the camera is above $1C8, where the original stays still.
.mz:
		move.w	(v_screenposx).w,(a1)+		; COMM0: camera X
		move.w	(v_screenposy).w,d0
		subi.w	#$1C8,d0
		bcc.s	.mzbelow
		muls.w	#48,d0				; above $1C8: rows 0-48
		divs.w	#$1C8,d0
		addi.w	#48,d0
		bpl.s	.mzrow
		moveq	#0,d0
		bra.s	.mzrow
.mzbelow:
		move.w	d0,d1				; below: 48 + 3/4 of the distance
		add.w	d0,d0
		add.w	d1,d0
		lsr.w	#2,d0
		addi.w	#48,d0
.mzrow:
		move.w	d0,(a1)+			; COMM2: picture row at the top
		move.l	#Mars_MZBackground-ROM_Base,(a1)+	; COMM4/6
		move.l	#SH2_Program-StartOfRom,(a1)+	; COMM8/10 (header part is not phased)
		move.b	(v_lani3_frame).w,d3		; torch frame AniArt_MZ_Torch last
		subq.b	#1,d3				; loaded (it counts on afterwards)
		andi.b	#3,d3
		ori.b	#$80,d3				; bit 7: Marble Zone
		lea	(mars_comm0+12).l,a1
		bsr.w	.brightness
		ori.w	#$8000,d0			; brightness bit 7: LZ/MZ data
		move.b	d3,d0
		move.w	d0,(a1)				; COMM12 last
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts

; Spring Yard Zone: camera X and Deform_SYZ's background Y; the SH-2 works
; out each band's speed and maps the Y onto the new picture.
.syz:
		move.l	#Mars_SYZBackground_Off,d1
		bra.s	.gen
.slz:
		move.l	#Mars_SLZBackground_Off,d1
		bra.s	.gen
.sbz:
		move.l	#Mars_SBZBackground_Off,d1
		bra.s	.gen
.fz:
		move.l	#Mars_FZBackground_Off,d1
		bra.s	.gen
; SEGA intro: the frames are one picture, one under the other; GM_Sega puts
; frame * 224 in v_bgscreenposy (and 0 in v_screenposx)
.sega:
		move.l	#Mars_SEGABackground_Off,d1
.gen:
		move.w	#224,d2				; no water
; Banded backgrounds (32X/sh2/mars_bg_gen.py, render_gen in main.c): d1 =
; ROM offset of the zone's <zone>_bg.bin, d2 = first line under water.
.gensend:
		move.w	(v_screenposx).w,(a1)+		; COMM0: camera X
		move.w	(v_bgscreenposy).w,(a1)+	; COMM2: background Y
		move.l	d1,(a1)+			; COMM4/6: ROM offset of the data
		move.w	(v_framecount).w,(a1)+		; COMM8: frame count (palette cycles, smoke)
		move.w	d2,(a1)+			; COMM10: first line under water
		lea	(mars_comm0+12).l,a1
		bsr.w	.brightness
		ori.w	#$8000,d0			; brightness bit 7: LZ/MZ/banded data
		move.b	#$C0,d0				; bits 7+6: banded background
		move.w	d0,(a1)				; COMM12 last
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts
; Scrap Brain act 3: the pipe wall, with the water line as in Labyrinth Zone
.sbz3:
		move.l	#Mars_SBZ3Background_Off,d1
		move.w	(v_waterpos1).w,d2
		sub.w	(v_screenposy).w,d2		; water line on screen
		bpl.s	.sbz3wet
		moveq	#0,d2
.sbz3wet:
		cmpi.w	#224,d2
		bls.s	.gensend
		move.w	#224,d2
		bra.s	.gensend

.on:
		move.w	(v_bg3screenposx).w,d1
		move.w	(v_bgscroll_buffer).w,d0	; upper clouds (auto-scroll + mountains)
		add.w	d1,d0
		move.w	d0,(a1)+
		move.w	(v_bgscroll_buffer+4).w,d0	; middle clouds
		add.w	d1,d0
		move.w	d0,(a1)+
		move.w	(v_bgscroll_buffer+8).w,d0	; lower clouds
		add.w	d1,d0
		move.w	d0,(a1)+
		move.w	d1,(a1)+			; distant mountains
		move.w	(v_bg2screenposx).w,(a1)+	; hills & waterfalls
		move.w	(v_screenposx).w,(a1)+		; camera (bottom of the water)
		move.b	(v_bgscrposy_vdp+1).w,d3	; background Y (0-32) in bits 0-5
		move.w	(v_pcyc_num).w,d0		; and the waterfall colour cycle's
		subq.w	#1,d0				; current step (PalCycle_GHZ) in
		andi.w	#3,d0				; bits 6-7
		lsl.b	#6,d0
		andi.b	#$3F,d3
		or.b	d0,d3

		bsr.w	.brightness
		move.b	d3,d0
		move.w	d0,(a1)				; COMM12 last
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts

; Brightness of the background colours -> d0 high byte (0-32 dark, 33-64
; white). Trashes d1, d2, a0.
; Trashes a2 too.
.brightness:
		; Most of the time the background colours are just what they should
		; be (no fade going on): check that first, it's much quicker than
		; measuring (Marble Zone has little time to spare in busy frames).
		lea	(v_palette+$40).w,a0
		lea	(v_palette_fading+$40).w,a2
		moveq	#$40/4-1,d2
.same:
		cmpm.l	(a0)+,(a2)+
		dbne	d2,.same
		bne.s	.measure
		lea	(v_palette+$40).w,a0		; the same: normal, unless all black
		moveq	#0,d1
		moveq	#$40/4-1,d2
.black:
		or.l	(a0)+,d1
		dbf	d2,.black
		moveq	#0,d0
		tst.l	d1
		beq.s	.gotbri				; all black: 0
		moveq	#32,d0
		bra.s	.gotbri
.measure:
		; Brightness: how far palette lines 2-3 (the background colours) are
		; from their target colours.
		lea	(v_palette+$40).w,a0
		bsr.w	.palsum
		move.w	d1,-(sp)			; current
		lea	(v_palette_fading+$40).w,a0
		bsr.w	.palsum				; d1 = target
		move.w	(sp)+,d2			; d2 = current
		cmp.w	d1,d2
		bhi.s	.whiter
		tst.w	d1
		bne.s	.darker
		moveq	#0,d0				; target is black too
		tst.w	d2
		beq.s	.gotbri
		moveq	#32,d0
		bra.s	.gotbri
.darker:
		mulu.w	#32,d2
		divu.w	d1,d2
		move.w	d2,d0				; 0-32
		bra.s	.gotbri
.whiter:
		sub.w	d1,d2				; how much brighter than the target
		move.w	#32*3*14,d0
		sub.w	d1,d0				; room left before full white
		beq.s	.fullwhite
		mulu.w	#32,d2
		divu.w	d0,d2
		moveq	#32,d0
		add.w	d2,d0
		cmpi.w	#64,d0
		bls.s	.gotbri
.fullwhite:
		moveq	#64,d0
.gotbri:
		lsl.w	#8,d0
		rts

.off:
		move.w	#$FF00,12(a1)			; brightness $FF = layer off
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts

; 3D special stage (32X/sh2/ss.c): pad, brightness and VBlank count, mode
.ss:
		moveq	#0,d0
		move.b	(v_jpadhold1).w,d0
		move.w	d0,(a1)				; COMM0: buttons held
		tst.w	(f_pause).w			; paused: the stage clock stops,
		bne.s	.ssclock			; so the SH-2 doesn't move on
		addq.b	#1,(v_mars_ssclock).w
.ssclock:
		move.b	(v_mars_ssclock).w,d0
		lsl.w	#8,d0
		move.b	(v_mars_ssbri+1).w,d0
		move.w	d0,2(a1)			; COMM2: VBlank count, brightness
		move.w	#$FE00,d0
		move.b	(v_mars_ssstage).w,d0
		tst.b	(v_mars_ssbri).w		; high byte set: stage is over
		beq.s	.ssrun
		move.w	#$FF00,d0			; COMM12: 32X layer off, SH-2 leaves the stage
.ssrun:
		move.w	d0,12(a1)			; COMM12: stage running
		movem.l	(sp)+,d0-d3/a0-a2
		move.w	(sp)+,sr
		rts

; Sum of the R, G and B levels of the 32 colours at a0 -> d1. Trashes d0, d2, a0.
.palsum:
		moveq	#0,d1
		moveq	#32-1,d2
.palloop:
		move.w	(a0)+,d0
		move.w	d0,-(sp)
		andi.w	#$E,d0
		add.w	d0,d1
		move.w	(sp),d0
		lsr.w	#4,d0
		andi.w	#$E,d0
		add.w	d0,d1
		move.w	(sp)+,d0
		lsr.w	#8,d0
		andi.w	#$E,d0
		add.w	d0,d1
		dbf	d2,.palloop
		rts

; ---------------------------------------------------------------------------
; Mars_ClearGHZBackground: empty the Mega Drive background layout in Green
; Hill Zone, so plane B is drawn transparent and the 32X layer shows through.
; ---------------------------------------------------------------------------
Mars_ClearGHZBackground:
		cmpi.b	#id_LZ,(v_zone).w	; Labyrinth Zone's background is on the 32X layer too
		beq.s	.clear
		cmpi.b	#id_MZ,(v_zone).w	; and Marble Zone's
		beq.s	.clear
		cmpi.b	#id_SYZ,(v_zone).w	; and Spring Yard Zone's
		beq.s	.clear
		cmpi.b	#id_SLZ,(v_zone).w	; Star Light Zone's
		beq.s	.clear
		cmpi.b	#id_SBZ,(v_zone).w	; Scrap Brain Zone's (and the Final Zone's)
		beq.s	.clear
		cmpi.b	#id_EndZ,(v_zone).w	; so is the ending's (Green Hill)
		beq.s	.clear
		tst.b	(v_zone).w
		bne.s	.done
.clear:
		lea	(v_lvllayout+$40).w,a0	; background rows are the second half of each $80-byte row
		moveq	#(v_lvllayout_end-v_lvllayout)/$80-1,d1
		moveq	#0,d0
.row:
		rept $40/4
		move.l	d0,(a0)+
		endm
		lea	$40(a0),a0
		dbf	d1,.row
.done:
		rts

