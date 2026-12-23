; ---------------------------------------------------------------------------
; Air drop, from mildannerofc's Sonic 1 Secret Rings disassembly.
; Buttons: A, B or C jump; in the air A or C is the Jump Dash (or the Super
; transformation) and B the air drop. Demos have no air drop and use A, B
; or C for everything, so they play back as recorded.
; ---------------------------------------------------------------------------

; ---------------------------------------------------------------------------
; d0 = buttons: keep the jump buttons (sets the Z flag if none)
; ---------------------------------------------------------------------------
Sonic_JumpButtons:
		andi.b	#btnABC,d0
		rts

; ---------------------------------------------------------------------------
; d0 = buttons: keep the Jump Dash / transformation buttons (Z flag if none)
; ---------------------------------------------------------------------------
Sonic_DashButtons:
		tst.w	(f_demo).w
		bne.s	.demo
		andi.b	#btnA+btnC,d0
		rts
.demo:
		andi.b	#btnABC,d0
		rts

; ---------------------------------------------------------------------------
; Air drop: B while jumping. Once per jump Sonic, still curled up (so he
; breaks badniks and monitors he lands on), drops at $340 or faster and
; loses 3/4 of his horizontal speed.
; ---------------------------------------------------------------------------

Sonic_AirDrop:
		btst	#1,obStatus(a0)			; is Sonic in the air?
		beq.s	.clear				; if not, the drop can be used again
		tst.w	(f_demo).w			; demos don't have it
		bne.s	.return
		cmpi.b	#id_Roll,obAnim(a0)		; jumping (curled up)?
		bne.s	.return
		btst	#0,(f_playerctrl).w		; transforming / held by an object?
		bne.s	.return
		tst.b	(f_lockctrl).w			; controls locked?
		bne.s	.return
		tst.b	(v_sonfall).w			; used in this jump already?
		bne.s	.return
		btst	#bitB,(v_jpadpress2).w		; was B just pressed?
		beq.s	.return
		move.b	#1,(v_sonfall).w
		clr.b	objoff_29(a0)			; stop any Jump Dash
		move.b	#1,objoff_2F(a0)
		cmpi.w	#$340,obVelY(a0)		; drop at $340 or faster
		bgt.s	.fastenough
		move.w	#$340,obVelY(a0)
.fastenough:
		asr.w	obVelX(a0)			; horizontal speed / 4
		asr.w	obVelX(a0)
.return:
		rts
.clear:
		clr.b	(v_sonfall).w
		rts
; End of function Sonic_AirDrop


; ---------------------------------------------------------------------------
; Unroll: press Up while rolling on the ground to stand up again
; (not on LZ slides, the SBZ running discs, or while the game holds Sonic)
; ---------------------------------------------------------------------------

Sonic_Unroll:
		btst	#bitUp,(v_jpadpress2).w		; Up just pressed?
		beq.s	.return
		tst.b	(f_slidemode).w			; LZ water slide?
		bne.s	.return
		tst.b	stick_to_convex(a0)		; running disc?
		bne.s	.return
		tst.b	(f_playerctrl).w		; controlled by an object?
		bne.s	.return
		clr.b	obAnim(a0)			; walking animation
		bclr	#2,obStatus(a0)			; clear the ball flag
		move.b	#$13,obHeight(a0)		; standing hitbox
		move.b	#9,obWidth(a0)
		subq.w	#5,obY(a0)			; raise Sonic so he isn't in the ground

.return:
		rts
; End of function Sonic_Unroll
