; ---------------------------------------------------------------------------
; Subroutine to	pause the game
; ---------------------------------------------------------------------------

; ||||||||||||||| S U B	R O U T	I N E |||||||||||||||||||||||||||||||||||||||


PauseGame:
		nop	
		tst.b	(v_lives).w	; do you have any lives	left?
		beq.s	Unpause		; if not, branch
		tst.w	(f_pause).w	; is game already paused?
		bne.s	Pause_StopGame	; if yes, branch
		btst	#bitStart,(v_jpadpress1).w ; is Start button pressed?
		beq.s	Pause_DoNothing	; if not, branch

Pause_StopGame:
		move.w	#1,(f_pause).w	; freeze time
		move.b	#1,(v_snddriver_ram.f_pausemusic).w ; pause music
		bsr.w	Pause_ShowText	; PAUSE in the middle of the screen

Pause_Loop:
		move.b	#$10,(v_vbla_routine).w
		bsr.w	WaitForVBla
		tst.b	(f_slomocheat).w ; is slow-motion cheat on?
		beq.s	Pause_ChkStart	; if not, branch
		btst	#bitA,(v_jpadpress1).w ; is button A pressed?
		beq.s	Pause_ChkBC	; if not, branch
		move.b	#id_Title,(v_gamemode).w ; set game mode to 4 (title screen)
		nop	
		bra.s	Pause_EndMusic
; ===========================================================================

Pause_ChkBC:
		btst	#bitB,(v_jpadhold1).w ; is button B pressed?
		bne.s	Pause_SlowMo	; if yes, branch
		btst	#bitC,(v_jpadpress1).w ; is button C pressed?
		bne.s	Pause_SlowMo	; if yes, branch

Pause_ChkStart:
		btst	#bitStart,(v_jpadpress1).w ; is Start button pressed?
		beq.s	Pause_Loop	; if not, branch

Pause_EndMusic:
		move.b	#$80,(v_snddriver_ram.f_pausemusic).w	; unpause the music

Unpause:
		bsr.w	Pause_HideText
		move.w	#0,(f_pause).w	; unpause the game

Pause_DoNothing:
		rts	
; ===========================================================================

Pause_SlowMo:
		bsr.w	Pause_HideText
		move.w	#1,(f_pause).w
		move.b	#$80,(v_snddriver_ram.f_pausemusic).w	; Unpause the music
		rts	
; End of function PauseGame

; ---------------------------------------------------------------------------
; PAUSE text (art: artunc/HUD Pause.bin, from 32X/hud/Hud.png by
; 32X/tools/import_hud.py). There is no VRAM free in every zone, so while
; the game is paused the text borrows the 10 tiles from ArtTile_Sonic+$17
; (past Sonic's largest frame, over the score pop-up's tiles): their contents are read back into v_pausesave first and written
; back on unpause. The two sprites (4x2 + 1x2 tiles) go in front of the
; sprite table the last frame built, which stays on screen while paused.
; ---------------------------------------------------------------------------
Pause_Tile:	equ ArtTile_Sonic+$17
Pause_TileAddr:	equ Pause_Tile*tile_size
Pause_X:	equ 128+(320-40)/2
Pause_Y:	equ 128+(224-16)/2

Pause_ShowText:
		tst.b	(v_pauseshown).w
		bne.w	.done
		st	(v_pauseshown).w
		movem.l	d0-d3/a0-a2,-(sp)
		disable_ints
		lea	(vdp_data_port).l,a2
		move.l	#((Pause_TileAddr&$3FFF)<<16)|(Pause_TileAddr>>14),4(a2)	; VRAM read
		lea	(v_pausesave).w,a0
		moveq	#10*$20/4-1,d0
.save:
		move.l	(a2),(a0)+
		dbf	d0,.save
		move.l	#$40000000|((Pause_TileAddr&$3FFF)<<16)|(Pause_TileAddr>>14),4(a2)	; VRAM write
		lea	(Art_PauseText).l,a0
		moveq	#10*$20/4-1,d0
.art:
		move.l	(a0)+,(a2)
		dbf	d0,.art
		enable_ints

		; count the sprites in the table (follow the links from entry 0)
		lea	(v_spritetablebuffer).w,a0
		moveq	#0,d1
.count:
		addq.w	#1,d1
		move.b	3(a0),d0
		beq.s	.counted
		cmpi.w	#80-2,d1
		bhs.s	.counted
		movea.l	#v_spritetablebuffer&$FFFFFF,a0
		andi.w	#$7F,d0
		lsl.w	#3,d0
		adda.w	d0,a0
		bra.s	.count
.counted:
		; move entries 0..d1-1 down by two, relinking them in order
		lea	(v_spritetablebuffer).w,a0
		move.w	d1,d2
		lsl.w	#3,d2
		lea	(a0,d2.w),a1		; end of the old entries
		lea	2*8(a1),a2		; end of the moved ones
		move.w	d1,d3
		subq.w	#1,d3
.move:
		move.l	-(a1),-(a2)
		move.l	-(a1),-(a2)
		dbf	d3,.move
		lea	2*8(a0),a1
		move.w	d1,d3
		subq.w	#1,d3
		moveq	#3,d0
.link:
		move.b	d0,3(a1)
		addq.b	#1,d0
		lea	8(a1),a1
		dbf	d3,.link
		clr.b	3-8(a1)			; last entry ends the list
		; the two PAUSE sprites (palette line 1, high priority)
		move.w	#Pause_Y,(a0)+
		move.w	#$0D01,(a0)+		; 4x2, link 1
		move.w	#$A000|Pause_Tile,(a0)+
		move.w	#Pause_X,(a0)+
		move.w	#Pause_Y,(a0)+
		move.w	#$0102,(a0)+		; 1x2, link 2
		move.w	#$A000|(Pause_Tile+8),(a0)+
		move.w	#Pause_X+32,(a0)+
		movem.l	(sp)+,d0-d3/a0-a2
.done:
		rts

Pause_HideText:
		tst.b	(v_pauseshown).w
		beq.s	.done
		clr.b	(v_pauseshown).w
		movem.l	d0/a0/a2,-(sp)
		disable_ints
		lea	(vdp_data_port).l,a2
		move.l	#$40000000|((Pause_TileAddr&$3FFF)<<16)|(Pause_TileAddr>>14),4(a2)
		lea	(v_pausesave).w,a0
		moveq	#10*$20/4-1,d0
.restore:
		move.l	(a0)+,(a2)
		dbf	d0,.restore
		enable_ints
		clr.w	(v_spritetablebuffer).w		; until the table is rebuilt, the
		clr.w	(v_spritetablebuffer+8).w	; PAUSE sprites sit off screen
		movem.l	(sp)+,d0/a0/a2
.done:
		rts

Art_PauseText:	binclude "artunc/HUD Pause.bin"
		even
