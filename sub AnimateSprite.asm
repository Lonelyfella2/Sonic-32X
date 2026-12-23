; ---------------------------------------------------------------------------
; Subroutine to	animate	a sprite using an animation script
; ---------------------------------------------------------------------------

; ||||||||||||||| S U B	R O U T	I N E |||||||||||||||||||||||||||||||||||||||


AnimateSprite:
		moveq	#0,d0
		move.b	obAnim(a0),d0	; move animation number	to d0
		cmp.b	obPrevAni(a0),d0 ; has animation changed?
		beq.s	Anim_Run	; if not, branch

		move.b	d0,obPrevAni(a0)
		move.b	#0,obAniFrame(a0) ; reset animation
		move.b	#0,obTimeFrame(a0) ; reset frame duration

Anim_Run:
		subq.b	#1,obTimeFrame(a0) ; subtract 1 from frame duration
		bpl.s	Anim_Wait	; if time remains, branch
		add.w	d0,d0
		adda.w	(a1,d0.w),a1	; jump to appropriate animation	script
		move.b	(a1),obTimeFrame(a0) ; load frame duration
		moveq	#0,d1
		move.b	obAniFrame(a0),d1 ; load current frame number
		move.b	1(a1,d1.w),d0	; read sprite number from script
		cmpi.b	#af2ndRoutine,d0	; MJ: is this a special flag ($FA-$FF)?
		bhs.s	Anim_End_FF	; MJ: if yes, branch

Anim_Next:
		; Some objects in Sonic 1 rely on the X/Y flip flags (bits 5 and 6)
		; in animation scripts, so they keep the old $20-frame behaviour.
		; Every other object can use frames up to $F9.
		cmpi.b	#$1F,d0		; is frame ID $1F or lower?
		bls.s	.modern		; if yes, no need to check for legacy
		move.b	(a0),d1		; get current object's ID
		cmpi.b	#id_Crabmeat,d1	; check if it's an object still making use of the X/Y flip flags
		beq.s	.legacy
		cmpi.b	#id_LavaBall,d1
		beq.s	.legacy
		cmpi.b	#id_GrassFire,d1
		beq.s	.legacy
		cmpi.b	#id_BossFire,d1
		beq.s	.legacy
		cmpi.b	#id_SpinPlatform,d1
		beq.s	.legacy
		cmpi.b	#id_SpinConvey,d1
		bne.s	.modern		; if it's none of these, it's a new object that uses more than $1F frames

.legacy:
		move.b	d0,d1		; copy new frame ID
		andi.b	#$1F,d0		; limit possible frame IDs to $20 (other bits are occupied by flags)
		move.b	d0,obFrame(a0)	; write new frame ID to object
		move.b	obStatus(a0),d0	; get object's current status flags
		rol.b	#3,d1		; shift aniXFlip and aniYFlip into low bits to match obStatus format
		eor.b	d0,d1		; xor with existing flip state of object
		bra.s	.setflip
; ---------------------------------------------------------------------------

.modern:
		move.b	d0,obFrame(a0)	; load sprite number
		move.b	obStatus(a0),d1	; get object's current status flags
.setflip:
		andi.b	#3,d1		; limit result to only X and Y flip state
		andi.b	#$FC,obRender(a0) ; clear previous X and Y flip states of objects
		or.b	d1,obRender(a0)	; set new X and Y flip states for object
		addq.b	#1,obAniFrame(a0) ; next frame number

Anim_Wait:
		rts	
; ===========================================================================

Anim_End_FF:
		addq.b	#1,d0		; is the end flag = $FF	?
		bne.s	Anim_End_FE	; if not, branch
		move.b	#0,obAniFrame(a0) ; restart the animation
		move.b	1(a1),d0	; read sprite number
		bra.s	Anim_Next
; ===========================================================================

Anim_End_FE:
		addq.b	#1,d0		; is the end flag = $FE	?
		bne.s	Anim_End_FD	; if not, branch
		move.b	2(a1,d1.w),d0	; read the next	byte in	the script
		sub.b	d0,obAniFrame(a0) ; jump back d0 bytes in the script
		sub.b	d0,d1
		move.b	1(a1,d1.w),d0	; read sprite number
		bra.s	Anim_Next
; ===========================================================================

Anim_End_FD:
		addq.b	#1,d0		; is the end flag = $FD	?
		bne.s	Anim_End_FC	; if not, branch
		move.b	2(a1,d1.w),obAnim(a0) ; read next byte, run that animation

Anim_End_FC:
		addq.b	#1,d0		; is the end flag = $FC	?
		bne.s	Anim_End_FB	; if not, branch
		addq.b	#2,obRoutine(a0) ; jump to next routine

Anim_End_FB:
		addq.b	#1,d0		; is the end flag = $FB	?
		bne.s	Anim_End_FA	; if not, branch
		move.b	#0,obAniFrame(a0) ; reset animation
		clr.b	ob2ndRout(a0)	; reset	2nd routine counter

Anim_End_FA:
		addq.b	#1,d0		; is the end flag = $FA	?
		bne.s	Anim_End	; if not, branch
		addq.b	#2,ob2ndRout(a0) ; jump to next routine

Anim_End:
		rts	
; End of function AnimateSprite
