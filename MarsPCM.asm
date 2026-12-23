; ===========================================================================
; 32X PWM sample playback - 68000 side
; ---------------------------------------------------------------------------
; The DAC samples (drums, timpani, "SEGA"...) are played by the slave SH-2 on
; the 32X PWM instead of by Mega PCM on the YM2612 DAC (FM6). Mega PCM is
; still loaded on the Z80, so the sound driver's YM2612 write handshake keeps
; working, but it is never asked to play anything, so the DAC stays off.
;
; The sound driver calls these where it used to write Mega PCM commands.
; The state is a single word in COMM14 (68000 $A1512E), so several changes in
; one frame can never be lost:
;   bits 15-12 play counter (bumped on every play)
;   bits 11-8  volume attenuation 0-15 (Mega PCM scale)
;   bits  7-6  pan: bit 7 left, bit 6 right (Mega PCM pan byte, top bits)
;   bit   5    paused
;   bits  4-0  sample number (ID - $80), 0 = stopped
; All routines preserve every register.
; ===========================================================================

mars_pcm_comm:	equ mars_comm0+14

; Reset to: stopped, full volume, centre pan.
Mars_PCMInit:
		move.w	#$00C0,(v_mars_pcmstate).w
		move.w	#$00C0,(mars_pcm_comm).l
		rts

; d0.b = sample ID ($81-$9F)
Mars_PCMPlay:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		addi.w	#$1000,d1		; new play
		andi.w	#$FFC0,d1		; clear pause + sample number
		move.w	d0,-(sp)
		andi.w	#$1F,d0
		or.w	d0,d1
		move.w	(sp)+,d0
		bra.s	Mars_PCMWrite

Mars_PCMStop:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		andi.w	#$FFC0,d1		; sample 0 = stopped, not paused
		bra.s	Mars_PCMWrite

Mars_PCMPause:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		bset	#5,d1
		bra.s	Mars_PCMWrite

Mars_PCMUnpause:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		bclr	#5,d1
		bra.s	Mars_PCMWrite

; d0.b = volume attenuation 0-15
Mars_PCMSetVol:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		andi.w	#$F0FF,d1
		move.w	d0,-(sp)
		andi.w	#$F,d0
		lsl.w	#8,d0
		or.w	d0,d1
		move.w	(sp)+,d0
		bra.s	Mars_PCMWrite

; d0.b = pan ($C0 both, $80 left, $40 right)
Mars_PCMSetPan:
		move.l	d1,-(sp)
		move.w	(v_mars_pcmstate).w,d1
		andi.w	#$FF3F,d1
		move.w	d0,-(sp)
		andi.w	#$C0,d0
		or.w	d0,d1
		move.w	(sp)+,d0

Mars_PCMWrite:
		move.w	d1,(v_mars_pcmstate).w
		move.w	d1,(mars_pcm_comm).l
		move.l	(sp)+,d1
		rts
