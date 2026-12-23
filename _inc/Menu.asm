; ===========================================================================
; ---------------------------------------------------------------------------
; Sonic 2-style zone select menu
;
; Opened from the title screen with Start. It uses Sonic 2's font, emblem and
; scrolling "SONIC / MILES" background, with Sonic 1's zones, a picture of
; the highlighted zone, a sound test, and the save game (_inc/SaveGame.asm):
; zones the player has not reached yet are greyed out and can't be started,
; unless the level select cheat is on.
;
; Data: menu/ (built by menu/menu_data.py) and menu/s2/ (Sonic 2 art).
; Runs inside GM_Title and ends with rts once a game mode has been chosen,
; like the old level select.
; ---------------------------------------------------------------------------

ArtTile_Menu_BG:	equ $001		; animated background tiles (10)
ArtTile_Menu_Font:	equ $010		; Sonic 2 font and emblem
ArtTile_Menu_Pics:	equ $090		; zone pictures (12 tiles each)
Menu_IconRow:		equ 22
Menu_IconCol:		equ 27
Menu_SoundItem:		equ 20
Menu_SSItem:		equ 19
Menu_EndingItem:	equ 21
Menu_SMonItem:		equ 22	; option: invincibility monitors become S monitors

Menu_Start:
		if LevSelMusic=1
		move.b	#bgm_Options,d0
		jsr	(PlaySound_Special).l	; play the options music (as the old level select did)
		endif
		jsr	(PaletteFadeOut).l
		disable_ints
		disable_display
		st	(f_mars_bgoff).w	; 32X: no 32X background on the menu
		lea	(vdp_control_port).l,a6
		move.w	#$8004,(a6)		; H-int off
		move.w	#$8700,(a6)		; backdrop: palette 0 colour 0
		move.w	#$8B00,(a6)		; full-screen scrolling
		jsr	(ClearScreen).l
		clearRAM v_objspace,v_objspace_end

		; tile 0 must be blank
		locVRAM	0
		moveq	#8-1,d0
.blank:
		move.l	#0,(vdp_data_port).l
		dbf	d0,.blank

		locVRAM	ArtTile_Menu_Font*tile_size
		lea	(Nem_MenuFont).l,a0
		jsr	(NemDec).l

		lea	(vdp_data_port).l,a6
		locVRAM	ArtTile_Menu_Pics*tile_size,4(a6)
		lea	(Art_MenuIcons).l,a0
		move.w	#(Art_MenuIcons_End-Art_MenuIcons)/4-1,d0
.icons:
		move.l	(a0)+,(a6)
		dbf	d0,.icons

		locVRAM	ArtTile_Menu_BG*tile_size,4(a6)
		lea	(Art_MenuBack).l,a0
		move.w	#10*tile_size/4-1,d0
.bg:
		move.l	(a0)+,(a6)
		dbf	d0,.bg

		; background plane
		lea	(v_256x256&$FFFFFF).l,a1
		lea	(Eni_MenuBack).l,a0
		move.w	#make_art_tile(0,3,0),d0
		jsr	(EniDec).l
		lea	(v_256x256&$FFFFFF).l,a1
		locVRAM	vram_bg,d0
		moveq	#40-1,d1
		moveq	#28-1,d2
		jsr	(TilemapToVRAM).l

		; foreground: names and emblem
		lea	(Map_MenuLayout).l,a1
		locVRAM	vram_fg,d0
		moveq	#40-1,d1
		moveq	#28-1,d2
		jsr	(TilemapToVRAM).l

		; palettes: line 0 text, line 1 greyed-out text, line 2 zone picture,
		; line 3 highlighted text, emblem and background
		lea	(Pal_Menu).l,a0
		lea	(v_palette_fading).w,a1
		moveq	#$40/2-1,d0
.pal:
		move.l	(a0)+,(a1)+
		dbf	d0,.pal
		lea	(v_palette_fading).w,a1
		lea	$20(a1),a2
		moveq	#16/2-1,d0
.grey:
		move.l	(a1)+,(a2)+		; line 1 = line 0 ...
		dbf	d0,.grey
		move.w	#$888,(v_palette_fading+$20+6*2).w	; ... with grey text
		move.w	#$444,(v_palette_fading+$20+7*2).w

		if EnableSRAM=1
		jsr	(Save_Load).l		; (the level select cheat opens everything, see Menu_IsLocked)
		moveq	#0,d0
		move.b	(v_save_unlocked).w,d0
		move.w	d0,(v_menu_item).w	; start on the furthest zone reached
		else
		lea	(v_save_buf).w,a1	; no SRAM: every zone is open and a new
		moveq	#16/4-1,d0		; game starts without emeralds (the cursor
.nosave:					; stays where it was last time)
		clr.l	(a1)+
		dbf	d0,.nosave
		move.b	#18,(v_save_unlocked).w
		endif
		clr.w	(v_menu_holdtimer).w
		clr.w	(v_menu_anim).w
		cmpi.w	#bgm__First,(v_menu_sound).w	; sound test starts on the first song
		bhs.s	.sndok
		move.w	#bgm__First,(v_menu_sound).w
.sndok:

		bsr.w	Menu_DrawAll
		bsr.w	Menu_DrawIcon
		lea	(v_palette+$40).w,a1	; the fade-in target needs the picture colours too
		lea	(v_palette_fading+$40).w,a2
		moveq	#16/2-1,d0
.icp:
		move.l	(a1)+,(a2)+
		dbf	d0,.icp

		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		enable_display
		jsr	(PaletteFadeIn).l

; ---------------------------------------------------------------------------
Menu_Loop:
		move.b	#6,(v_vbla_routine).w
		jsr	(WaitForVBla).l
		; (Sonic 2 flips the background to MILES every few seconds; here it stays SONIC)
		move.w	(v_menu_item).w,-(sp)
		bsr.w	Menu_Controls
		move.w	(sp)+,d0
		cmp.w	(v_menu_item).w,d0
		beq.s	.same
		disable_ints
		bsr.w	Menu_DrawAll
		bsr.w	Menu_DrawIcon
		enable_ints
.same:
		btst	#bitStart,(v_jpadpress1).w
		beq.s	Menu_Loop

		move.w	(v_menu_item).w,d0
		cmpi.w	#Menu_SoundItem,d0
		beq.s	Menu_Loop		; Start does nothing on the sound test
		cmpi.w	#Menu_SMonItem,d0
		beq.s	Menu_Loop		; or on the S monitor option
		bsr.w	Menu_IsLocked
		beq.s	.open
		move.b	#sfx_Bumper,d0		; not reached yet
		jsr	(PlaySound_Special).l
		bra.s	Menu_Loop
.open:
		move.w	(v_menu_item).w,d0
		cmpi.w	#Menu_SSItem,d0
		beq.s	Menu_StartSS
		cmpi.w	#Menu_EndingItem,d0
		beq.s	Menu_StartEnding
		add.w	d0,d0
		move.w	Menu_LevelOrder(pc,d0.w),(v_zone).w
		move.b	#id_Level,(v_gamemode).w
		bra.s	Menu_NewGame

Menu_StartSS:
		move.b	#id_Special,(v_gamemode).w
		clr.w	(v_zone).w
		bra.s	Menu_NewGame

Menu_StartEnding:
		move.b	#id_Ending,(v_gamemode).w	; ending sequence (good or bad by the saved emeralds)
		move.w	#(id_EndZ<<8),(v_zone).w

Menu_NewGame:
		move.b	#3,(v_lives).w
		moveq	#0,d0
		move.w	d0,(v_rings).w
		move.l	d0,(v_time).w
		move.l	d0,(v_score).w
		move.b	d0,(v_continues).w
		move.l	#5000,(v_scorelife).w
		jsr	(Save_RestoreEmeralds).l
		move.b	#bgm_Fade,d0
		jsr	(PlaySound_Special).l
		rts

; Menu item -> zone and act (play order). Also used by Save_LevelStart.
Menu_LevelOrder:
		dc.b id_GHZ,0, id_GHZ,1, id_GHZ,2
		dc.b id_MZ,0,  id_MZ,1,  id_MZ,2
		dc.b id_SYZ,0, id_SYZ,1, id_SYZ,2
		dc.b id_LZ,0,  id_LZ,1,  id_LZ,2
		dc.b id_SLZ,0, id_SLZ,1, id_SLZ,2
		dc.b id_SBZ,0, id_SBZ,1, id_LZ,3	; Scrap Brain 3 is Labyrinth act 4
		dc.b id_SBZ,2				; Final Zone
		even

; ---------------------------------------------------------------------------
; Z flag clear (bne) if menu item d0 can't be started yet
; ---------------------------------------------------------------------------
Menu_IsLocked:
		tst.b	(f_levselcheat).w
		bne.s	.open
		cmpi.w	#Menu_SoundItem,d0
		beq.s	.open
		cmpi.w	#Menu_SMonItem,d0
		beq.s	.open
		cmpi.w	#Menu_SSItem,d0
		beq.s	.locked			; special stage: cheat only
		cmpi.w	#Menu_EndingItem,d0
		bne.s	.zone
		moveq	#18,d0			; ending: open once Final Zone is reached
.zone:
		moveq	#0,d1
		move.b	(v_save_unlocked).w,d1
		cmp.w	d1,d0
		bhi.s	.locked
.open:
		moveq	#0,d1			; Z set
		rts
.locked:
		moveq	#1,d1			; Z clear
		rts

; ---------------------------------------------------------------------------
; Controls (Sonic 2's: up/down with auto-repeat, left/right switch columns,
; sound test: left/right change, A adds $10, B/C play)
; ---------------------------------------------------------------------------
Menu_Controls:
		move.b	(v_jpadpress1).w,d1
		andi.b	#btnUp+btnDn,d1
		bne.s	.updown
		subq.w	#1,(v_menu_holdtimer).w
		bpl.s	.leftright
.updown:
		move.w	#$B,(v_menu_holdtimer).w
		move.b	(v_jpadhold1).w,d1
		andi.b	#btnUp+btnDn,d1
		beq.s	.leftright
		move.w	(v_menu_item).w,d0
		btst	#bitUp,d1
		beq.s	.down
		subq.w	#1,d0
		bcc.s	.down
		moveq	#Menu_ItemCount-1,d0
.down:
		btst	#bitDn,d1
		beq.s	.set
		addq.w	#1,d0
		cmpi.w	#Menu_ItemCount,d0
		blo.s	.set
		moveq	#0,d0
.set:
		move.w	d0,(v_menu_item).w
		rts

.leftright:
		cmpi.w	#Menu_SMonItem,(v_menu_item).w
		beq.w	.smon
		cmpi.w	#Menu_SoundItem,(v_menu_item).w
		bne.s	.switch
		move.w	(v_menu_sound).w,d0
		move.b	(v_jpadpress1).w,d1
		btst	#bitL,d1
		beq.s	.r
		subq.b	#1,d0			; the number shown is the sound's own ID ($00-$FF)
.r:
		btst	#bitR,d1
		beq.s	.a
		addq.b	#1,d0
.a:
		btst	#bitA,d1
		beq.s	.storesnd
		addi.b	#$10,d0
.storesnd:
		andi.w	#$FF,d0
		cmp.w	(v_menu_sound).w,d0
		beq.s	.play
		move.w	d0,(v_menu_sound).w
		disable_ints
		bsr.w	Menu_DrawAll
		enable_ints
.play:
		andi.b	#btnB+btnC,d1
		beq.s	.rts
		move.w	(v_menu_sound).w,d0
		cmpi.w	#bgm__First,d0		; nothing below the first song
		blo.s	.rts
		cmpi.w	#bgm__Last+1,d0		; skip the IDs between the music and the sounds
		blo.s	.go
		cmpi.w	#sfx__First,d0
		blo.s	.rts
.go:
		jsr	(PlaySound_Special).l
.rts:
		rts

.switch:
		move.b	(v_jpadpress1).w,d1
		andi.b	#btnL+btnR,d1
		beq.s	.rts
		move.w	(v_menu_item).w,d0
		move.b	Menu_SwitchTable(pc,d0.w),d0
		move.w	d0,(v_menu_item).w
		rts

.smon:	; S monitor option: left, right, A, B or C switch it on/off
		move.b	(v_jpadpress1).w,d1
		andi.b	#btnL+btnR+btnABC,d1
		beq.s	.rts
		eori.b	#1,(f_smonitors).w
		move.b	#sfx_Switch,d0
		jsr	(PlaySound_Special).l
		disable_ints
		bsr.w	Menu_DrawAll
		enable_ints
		rts

Menu_SwitchTable:	; item reached by pressing left/right on each item
		dc.b 18,18,18, 19,19,19, 20,20,20, 21,21,21, 22,22,22, 22,22,22
		dc.b 0, 3, 6, 9, 12
		even

; ---------------------------------------------------------------------------
; Draw every item's text with its palette (VDP writes; interrupts masked)
; ---------------------------------------------------------------------------
Menu_DrawAll:
		lea	(vdp_data_port).l,a6
		lea	(MenuFields).l,a4
		moveq	#0,d6			; item number
		move.w	(v_menu_item).w,d0
		lsl.w	#3,d0
		move.b	3(a4,d0.w),d7		; first item of the highlighted zone
.item:
		move.w	d6,d0
		bsr.w	Menu_IsLocked
		sne	d5			; d5 = $FF if locked
		; name: drawn by the zone's first item only
		cmp.b	3(a4),d6
		bne.s	.second
		move.w	#0,d3
		tst.b	d5
		beq.s	.n1
		move.w	#make_art_tile(0,1,0),d3
.n1:
		cmp.b	3(a4),d7
		bne.s	.n2
		move.w	#make_art_tile(0,3,0),d3
.n2:
		moveq	#0,d0
		move.b	(a4),d0			; row
		moveq	#0,d1
		move.b	1(a4),d1		; column
		moveq	#0,d2
		move.b	2(a4),d2		; length
		bsr.w	Menu_DrawField
.second:
		moveq	#0,d2
		move.b	6(a4),d2
		beq.s	.next
		move.w	#0,d3
		tst.b	d5
		beq.s	.s1
		move.w	#make_art_tile(0,1,0),d3
.s1:
		cmp.w	(v_menu_item).w,d6
		bne.s	.s2
		move.w	#make_art_tile(0,3,0),d3
.s2:
		moveq	#0,d0
		move.b	4(a4),d0
		moveq	#0,d1
		move.b	5(a4),d1
		bsr.w	Menu_DrawField
		cmpi.w	#Menu_SMonItem,d6
		bne.s	.notsmon
		tst.b	(f_smonitors).w		; "ON " over the "OFF"
		beq.s	.next
		moveq	#0,d0
		move.b	4(a4),d0
		moveq	#0,d1
		move.b	5(a4),d1
		bsr.w	Menu_SetVRAM
		move.w	#ArtTile_Menu_Font+$1E-$10+('O'-'A'),d0
		add.w	d3,d0
		move.w	d0,(a6)
		subq.w	#1,d0			; N
		move.w	d0,(a6)
		move.w	#0,(a6)
		bra.s	.next
.notsmon:
		cmpi.w	#Menu_SoundItem,d6
		bne.s	.next
		; sound test number over the "00"
		moveq	#0,d0
		move.b	4(a4),d0
		moveq	#0,d1
		move.b	5(a4),d1
		addq.w	#1,d1
		bsr.w	Menu_SetVRAM
		move.w	(v_menu_sound).w,d0
		move.w	d0,d2
		lsr.b	#4,d0
		bsr.s	.digit
		move.w	d2,d0
		bsr.s	.digit
.next:
		addq.w	#8,a4
		addq.w	#1,d6
		cmpi.w	#Menu_ItemCount,d6
		blo.w	.item
		rts
.digit:
		andi.w	#$F,d0
		cmpi.b	#$A,d0
		blo.s	.dec
		addq.b	#4,d0			; A-F follow the "*" and 3 other symbols
.dec:
		addi.w	#ArtTile_Menu_Font,d0
		add.w	d3,d0
		move.w	d0,(a6)
		rts

; d0 = row, d1 = column: set the VDP to write plane A there
Menu_SetVRAM:
		lsl.w	#7,d0
		add.w	d1,d1
		add.w	d1,d0
		addi.w	#vram_fg&$FFFF,d0
		moveq	#0,d1
		move.w	d0,d1
		lsl.l	#2,d1
		lsr.w	#2,d1
		ori.w	#$4000,d1
		swap	d1
		move.l	d1,4(a6)
		rts

; d0 = row, d1 = column, d2 = length, d3 = palette bits
Menu_DrawField:
		move.w	d0,-(sp)
		move.w	d1,-(sp)
		lea	(Map_MenuLayout).l,a1
		mulu.w	#40*2,d0
		adda.w	d0,a1
		adda.w	d1,a1
		adda.w	d1,a1
		move.w	(sp)+,d1
		move.w	(sp)+,d0
		bsr.w	Menu_SetVRAM
		subq.w	#1,d2
.loop:
		move.w	(a1)+,d0
		beq.s	.space
		andi.w	#$9FFF,d0
		or.w	d3,d0
.space:
		move.w	d0,(a6)
		dbf	d2,.loop
		rts

; ---------------------------------------------------------------------------
; Picture of the highlighted zone, and its palette (line 2)
; ---------------------------------------------------------------------------
Menu_DrawIcon:
		lea	(vdp_data_port).l,a6
		move.w	(v_menu_item).w,d0
		moveq	#0,d4
		move.b	Menu_IconTable(pc,d0.w),d4
		bsr.w	Menu_IsLocked
		beq.s	.ok
		moveq	#8,d4			; locked picture
.ok:
		move.w	d4,d5
		mulu.w	#12,d5
		addi.w	#make_art_tile(ArtTile_Menu_Pics,2,0),d5
		moveq	#0,d6			; row
.row:
		moveq	#Menu_IconRow,d0
		add.w	d6,d0
		moveq	#Menu_IconCol,d1
		bsr.w	Menu_SetVRAM
		moveq	#4-1,d1
.col:
		move.w	d5,(a6)
		addq.w	#1,d5
		dbf	d1,.col
		addq.w	#1,d6
		cmpi.w	#3,d6
		blo.s	.row
		lea	(Pal_MenuIcons).l,a1
		lsl.w	#5,d4
		adda.w	d4,a1
		lea	(v_palette+$40).w,a2
		moveq	#16/2-1,d1
.pal:
		move.l	(a1)+,(a2)+
		dbf	d1,.pal
		rts

Menu_IconTable:
		dc.b 0,0,0, 1,1,1, 2,2,2, 3,3,3, 4,4,4, 5,5,5
		dc.b 6, 7, 9, 0, 9
		even

; ---------------------------------------------------------------------------
; Sonic 2's background animation: 4 frames of 10 tiles
; ---------------------------------------------------------------------------
Menu_AnimateBG:
		subq.b	#1,(v_menu_anim+1).w	; frame timer
		bpl.s	.rts
		moveq	#0,d0
		move.b	(v_menu_anim).w,d0
		addq.b	#1,d0
		cmpi.b	#6,d0
		blo.s	.ok
		moveq	#0,d0
.ok:
		move.b	d0,(v_menu_anim).w
		add.w	d0,d0
		lea	Menu_BGScript(pc,d0.w),a0
		move.b	1(a0),(v_menu_anim+1).w	; how long to show it
		moveq	#0,d1
		move.b	(a0),d1			; first tile of the frame
		lsl.w	#5,d1
		addi.l	#Art_MenuBack,d1
		move.w	#ArtTile_Menu_BG*tile_size,d2
		move.w	#10*tile_size/2,d3
		jmp	(QueueDMATransfer).l
.rts:
		rts

Menu_BGScript:	; frame (first tile), duration
		dc.b 0,$C7, $A,5, $14,5, $1E,$C7, $14,5, $A,5
		even

; ---------------------------------------------------------------------------
		include	"menu/MenuFields.asm"
Map_MenuLayout:	binclude "menu/MenuLayout.bin"
Pal_Menu:	binclude "menu/s2/menu_pal.bin"
Pal_MenuIcons:	binclude "menu/MenuIconPals.bin"
Art_MenuIcons:	binclude "menu/MenuIcons.bin"
Art_MenuIcons_End:
Art_MenuBack:	binclude "menu/s2/menuback.bin"
Eni_MenuBack:	binclude "menu/s2/menuback.eni"
		even
Nem_MenuFont:	binclude "menu/s2/font.nem"
		even
