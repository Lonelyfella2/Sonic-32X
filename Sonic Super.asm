; ---------------------------------------------------------------------------
; Super Sonic
; Based on DeltaW's "Porting Super Sonic to Sonic 1" guide and the Super
; Sonic code in mildannerofc's Sonic 1 Secret Rings disassembly.
;
; Transform: with all 6 Chaos Emeralds and 50 rings, press A, B or C again
; while jumping. Super Sonic is invincible, faster, jumps higher and loses a
; ring every second; at 0 rings, or when the act ends, he turns back.
; ---------------------------------------------------------------------------

super_min_rings:	equ 50		; rings needed to transform
super_emeralds:		equ 7		; Chaos Emeralds needed to transform

super_maxspeed:		equ $A00	; Super Sonic's top speed
super_acceleration:	equ $30		; Super Sonic's acceleration
super_deceleration:	equ $100	; Super Sonic's deceleration
super_jumpspeed:	equ $800	; Super Sonic's jump speed (normal: $680)
super_palstart:		equ 4*3-1	; frames until the palette fade starts (on fr_Transform3)

; ---------------------------------------------------------------------------
; Check for the transformation (called while Sonic is in the air)
; ---------------------------------------------------------------------------

Sonic_CheckGoSuper:
		tst.b	(v_supersonic).w		; already Super?
		bne.s	.return				; if yes, branch
		tst.b	objoff_3C(a0)			; did Sonic jump (not just fall)?
		beq.s	.return				; if not, branch
		move.b	(v_jpadpress2).w,d0
		bsr.w	Sonic_DashButtons		; was C just pressed? (A, B or C in demos)
		beq.s	.return				; if not, branch
		tst.b	(f_lockctrl).w			; are the controls locked?
		bne.s	.return				; if yes, branch
		tst.b	(f_timecount).w			; has the act ended?
		beq.s	.return				; if yes, branch
		cmpi.b	#super_emeralds,(v_emeralds).w	; all the Chaos Emeralds?
		blo.s	.return				; if not, branch
		cmpi.w	#super_min_rings,(v_rings).w	; enough rings?
		blo.s	.return				; if not, branch
		bra.s	Sonic_DoSuperTransform

.return:
		rts
; End of function Sonic_CheckGoSuper

; ---------------------------------------------------------------------------
; Turn Sonic into Super Sonic
; ---------------------------------------------------------------------------

Sonic_DoSuperTransform:
		btst	#2,obStatus(a0)			; is Sonic curled up?
		beq.s	.notrolling			; if not, branch
		subq.w	#5,obY(a0)			; standing hitbox is taller
.notrolling:
		andi.b	#$FF-%00010100,obStatus(a0)	; clear rolling and roll-jumping
		move.b	#$13,obHeight(a0)		; standing hitbox
		move.b	#9,obWidth(a0)
		move.b	#1,objoff_2F(a0)		; the jump press was used: no Jump Dash this frame
		clr.b	objoff_29(a0)
		move.b	#1,(v_supersonic).w		; set Super Sonic flag
		move.b	#60,(v_ssframe).w		; first ring goes in one second
		move.b	#1,(v_supersonic_palstate).w	; start the palette fade-in...
		move.b	#super_palstart,(v_supersonic_paltimer).w ; ...when the white flash frame shows
		clr.b	(v_supersonic_palframe).w
		move.b	#1,(f_playerctrl).w		; lock Sonic in place while he transforms
		move.b	#id_Transform,obAnim(a0)	; play the transformation animation
		clr.w	obVelX(a0)
		clr.w	obVelY(a0)
		clr.w	obInertia(a0)
		move.w	#0,invtime(a0)			; Super invincibility never runs out
		move.b	#1,(v_invinc).w			; invincible
		clr.b	(v_starsobj1).w			; remove any invincibility stars
		clr.b	(v_starsobj2).w
		clr.b	(v_starsobj3).w
		clr.b	(v_starsobj4).w
		move.b	#id_SuperSonicStar,(v_starsobj1).w ; Super Sonic's star trail
		clr.b	(v_starsobj1+obRoutine).w
		bsr.w	Sonic_SetSpeeds			; Super Sonic's speeds
		move.b	#1,(v_supersonic_sfx).w		; play the transformation sound next frame
		move.w	#bgm_SuperSonic,d0		; Super Sonic music
		jmp	(PlaySound).l
; End of function Sonic_DoSuperTransform

; ---------------------------------------------------------------------------
; Super Sonic: every frame. Drains a ring per second and turns Sonic back
; at 0 rings or when the act ends.
; ---------------------------------------------------------------------------

Sonic_Super:
		tst.b	(v_supersonic_sfx).w		; transformation sound pending?
		beq.s	.nosfx
		clr.b	(v_supersonic_sfx).w
		move.w	#sfx_SuperTransform,d0		; after the music, so the music can't cut it
		jsr	(PlaySound_Special).l
.nosfx:
		tst.b	(v_supersonic).w		; is Sonic Super?
		beq.s	.return				; if not, branch
		tst.b	(f_timecount).w			; has the act ended?
		beq.s	Sonic_RevertToNormal		; if yes, turn back
		move.b	#1,(v_invinc).w			; stay invincible
		btst	#0,(f_playerctrl).w		; still transforming / held by an object?
		bne.s	.return				; then don't drain rings
		subq.b	#1,(v_ssframe).w		; count down to the next ring
		bhi.s	.return
		move.b	#60,(v_ssframe).w		; one ring per second
		tst.w	(v_rings).w			; any rings left?
		beq.s	Sonic_RevertToNormal		; if not, turn back
		ori.b	#$80,(f_ringcount).w		; update the ring counter
		subq.w	#1,(v_rings).w			; lose a ring
		beq.s	Sonic_RevertToNormal		; turn back at 0
.return:
		rts
; End of function Sonic_Super

; ---------------------------------------------------------------------------
; Turn Super Sonic back to normal
; ---------------------------------------------------------------------------

Sonic_RevertToNormal:
		bsr.s	Sonic_SuperOff
		move.b	#id_Run,obPrevAni(a0)		; restart the animation with normal sprites
		move.w	#1,invtime(a0)			; invincibility ends next frame (level music returns)
		tst.b	(f_timecount).w			; act over?
		bne.s	Sonic_SetSpeeds			; if not, normal speeds
		move.w	#0,invtime(a0)			; act over: keep the act music as it is
		clr.b	(v_invinc).w
		bra.s	Sonic_SetSpeeds
; End of function Sonic_RevertToNormal

; ---------------------------------------------------------------------------
; Clear the Super state (also used when Sonic dies)
; ---------------------------------------------------------------------------

Sonic_SuperOff:
		tst.b	(v_supersonic).w
		beq.s	.return
		clr.b	(v_supersonic).w
		cmpi.b	#1,(v_supersonic_palstate).w	; was the fade-in still running?
		beq.s	.fadeout			; then fade back from where it is
		move.b	#5*8,(v_supersonic_palframe).w	; fade back from the last fade-in step
.fadeout:
		move.b	#2,(v_supersonic_palstate).w	; fade the palette back to normal
		clr.b	(v_supersonic_paltimer).w
		clr.b	(f_playerctrl).w		; never leave Sonic locked
.return:
		rts
; End of function Sonic_SuperOff

; ---------------------------------------------------------------------------
; Set Sonic's top speed, acceleration and deceleration for his current
; state (Super, speed shoes, underwater). Keeps all registers.
; ---------------------------------------------------------------------------

Sonic_SetSpeeds:
		movem.l	d0/a1,-(sp)
		lea	SonicSpeedTable(pc),a1		; normal
		tst.b	(v_supersonic).w
		beq.s	.notsuper
		lea	SonicSpeedTable_Super-SonicSpeedTable(a1),a1
		bra.s	.chkwater
.notsuper:
		tst.b	(v_shoes).w
		beq.s	.chkwater
		lea	SonicSpeedTable_Shoes-SonicSpeedTable(a1),a1
.chkwater:
		btst	#6,(v_player+obStatus).w	; underwater?
		beq.s	.set
		addq.w	#6,a1				; underwater values follow
.set:
		move.w	(a1)+,(v_sonspeedmax).w
		move.w	(a1)+,(v_sonspeedacc).w
		move.w	(a1)+,(v_sonspeeddec).w
		movem.l	(sp)+,d0/a1
		rts
; End of function Sonic_SetSpeeds

SonicSpeedTable:	dc.w $600, $C, $80,  $300, 6, $40		; normal, underwater
SonicSpeedTable_Shoes:	dc.w $C00, $18, $80,  $300, 6, $40		; speed shoes, underwater
SonicSpeedTable_Super:	dc.w super_maxspeed, super_acceleration, super_deceleration
			dc.w super_maxspeed/2, super_acceleration/2, super_deceleration/2
		even
