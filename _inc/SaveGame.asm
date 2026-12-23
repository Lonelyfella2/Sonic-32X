; ===========================================================================
; ---------------------------------------------------------------------------
; Save game (battery-backed SRAM)
;
; What is kept: how far the player has got (the furthest menu item reached)
; and the emeralds collected. The menu (_inc/Menu.asm) unlocks the zones up
; to that point; starting one gives back the saved emeralds.
;
; The block lives on the odd bytes from $200001. On the 32X the 68000 only
; sees the cartridge's normal Mega Drive map (where SRAM is) while RV is set,
; and with RV set the ROM windows at $880000/$900000 are gone. So the copy
; loop runs from RAM (v_save_stub), with interrupts masked.
;
; Block layout (16 bytes):
;   0-3   "S1MX"
;   4     format version
;   5     furthest menu item reached (0 = Green Hill 1)
;   6     number of emeralds
;   7-12  emerald list
;   13    last special stage number (bits 0-3); bit 7 set = 7th emerald,
;         whose number is in bits 4-6
;   14-15 checksum: sum of bytes 0-13
; ---------------------------------------------------------------------------

Save_Version:	equ 1
Save_Size:	equ 16
Save_ChkSize:	equ 14

; ---------------------------------------------------------------------------
; Copied to RAM and run from there.
; input: a0 = RAM buffer, d0.w = byte count - 1, d1.b = 0 read / 1 write
; ---------------------------------------------------------------------------

Save_SRAMStub:
		move.w	sr,-(sp)
		move.w	#$2700,sr
		lea	($200001).l,a1
		bset	#0,(mars_dreq_ctrl+1).l	; RV = 1: Mega Drive cartridge map
		move.b	#1,($A130F1).l		; SRAM on, writable
.loop:
		tst.b	d1
		bne.s	.write
		move.b	(a1),(a0)+
		bra.s	.next
.write:
		move.b	(a0)+,(a1)
.next:
		addq.l	#2,a1
		dbf	d0,.loop
		move.b	#0,($A130F1).l		; SRAM off
		bclr	#0,(mars_dreq_ctrl+1).l	; RV = 0: 32X map again
		move.w	(sp)+,sr
		rts
Save_SRAMStub_End:
		if Save_SRAMStub_End-Save_SRAMStub>$40
		fatal "Save_SRAMStub does not fit in v_save_stub"
		endif

; Copy the stub to RAM and run it (same inputs).
Save_Transfer:
		movem.l	d0-d1/a0-a2,-(sp)
		lea	(Save_SRAMStub).l,a1
		lea	(v_save_stub).w,a2
		moveq	#(Save_SRAMStub_End-Save_SRAMStub)/2-1,d2
.copy:
		move.w	(a1)+,(a2)+
		dbf	d2,.copy
		movem.l	(sp)+,d0-d1/a0-a2
		jmp	(v_save_stub).w

; ---------------------------------------------------------------------------
; Read the save into v_save_buf and check it.
; output: v_save_unlocked = furthest item reached (0 if there is no save)
; ---------------------------------------------------------------------------

Save_Load:
		movem.l	d0-d3/a0-a2,-(sp)
		lea	(v_save_buf).w,a0
		moveq	#Save_Size-1,d0
		moveq	#0,d1
		bsr.s	Save_Transfer
		lea	(v_save_buf).w,a0
		cmpi.l	#'S1MX',(a0)
		bne.s	.blank
		cmpi.b	#Save_Version,4(a0)
		bne.s	.blank
		bsr.s	Save_Checksum
		cmp.b	14(a0),d0
		bne.s	.blank
		ror.w	#8,d0
		cmp.b	15(a0),d0
		bne.s	.blank
		cmpi.b	#18,5(a0)
		bhi.s	.blank
		move.b	5(a0),(v_save_unlocked).w
		movem.l	(sp)+,d0-d3/a0-a2
		rts
.blank:					; nothing saved (or not ours): start fresh
		lea	(v_save_buf).w,a1
		moveq	#Save_Size-1,d0
.clr:
		clr.b	(a1)+
		dbf	d0,.clr
		clr.b	(v_save_unlocked).w
		movem.l	(sp)+,d0-d3/a0-a2
		rts

; d0.w = sum of the first Save_ChkSize bytes at a0, high byte in bits 15-8
; (returned byte-swapped: low byte first in d0.b)
Save_Checksum:
		movea.l	a0,a1
		moveq	#0,d0
		moveq	#0,d2
		moveq	#Save_ChkSize-1,d3
.sum:
		move.b	(a1)+,d2
		add.w	d2,d0
		dbf	d3,.sum
		ror.w	#8,d0			; d0.b = high byte, as stored at offset 14
		rts

; ---------------------------------------------------------------------------
; Called when a level starts. Records how far the player has got and the
; emeralds they have, then writes the save. Demos and the ending are skipped.
; ---------------------------------------------------------------------------

Save_LevelStart:
		cmpi.b	#id_Level,(v_gamemode).w
		bne.s	.exit			; demo
		movem.l	d0-d3/a0-a2,-(sp)
		move.w	(v_zone).w,d0
		lea	(Menu_LevelOrder).l,a0
		moveq	#0,d1
.find:
		cmp.w	(a0)+,d0
		beq.s	.found
		addq.b	#1,d1
		cmpi.b	#18,d1
		bls.s	.find
		bra.s	.done			; not a zone in the menu (e.g. the ending)
.found:
		cmp.b	(v_save_unlocked).w,d1
		bls.s	.notfurther
		move.b	d1,(v_save_unlocked).w
.notfurther:
		bsr.s	Save_Write
.done:
		movem.l	(sp)+,d0-d3/a0-a2
.exit:
		rts

; Build the block from the current state and write it.
Save_Write:
		lea	(v_save_buf).w,a0
		move.l	#'S1MX',(a0)
		move.b	#Save_Version,4(a0)
		move.b	(v_save_unlocked).w,5(a0)
		move.b	(v_emeralds).w,6(a0)
		lea	(v_emldlist).w,a1
		lea	7(a0),a2
		moveq	#6-1,d0
.eml:
		move.b	(a1)+,(a2)+
		dbf	d0,.eml
		move.b	(v_lastspecial).w,d0
		tst.b	(v_emeralds).w
		beq.s	.no7
		cmpi.b	#7,(v_emeralds).w		; the 7th emerald's number goes in bits 4-6
		blo.s	.no7				; (the format keeps 6 list bytes)
		move.b	(v_emldlist+6).w,d1
		lsl.b	#4,d1
		bset	#7,d1
		or.b	d1,d0
.no7:
		move.b	d0,13(a0)
		bsr.w	Save_Checksum
		move.b	d0,14(a0)
		ror.w	#8,d0
		move.b	d0,15(a0)
		moveq	#Save_Size-1,d0
		moveq	#1,d1
		bra.w	Save_Transfer

; Put the saved emeralds back (used when a zone is started from the menu).
Save_RestoreEmeralds:
		lea	(v_save_buf).w,a0
		move.b	6(a0),(v_emeralds).w
		lea	7(a0),a1
		lea	(v_emldlist).w,a2
		moveq	#6-1,d0
.eml:
		move.b	(a1)+,(a2)+
		dbf	d0,.eml
		move.b	13(a0),d0
		bclr	#7,d0				; 7th emerald saved?
		beq.s	.no7
		move.b	d0,d1
		lsr.b	#4,d1
		move.b	d1,(v_emldlist+6).w
.no7:
		andi.b	#$F,d0
		move.b	d0,(v_lastspecial).w
		rts
