; ---------------------------------------------------------------------------
; Animation script - Super Sonic
; Same order and length as Ani_Sonic. Entries without Super Sonic sprites use
; Sonic's own scripts (they turn yellow with the Super palette).
; ---------------------------------------------------------------------------
Ani_SuperSonic:
		dc.w SupSonAni_Walk-Ani_SuperSonic
		dc.w SupSonAni_Run-Ani_SuperSonic
		dc.w SonAni_Roll-Ani_SuperSonic
		dc.w SonAni_Roll2-Ani_SuperSonic
		dc.w SupSonAni_Push-Ani_SuperSonic
		dc.w SupSonAni_Wait-Ani_SuperSonic
		dc.w SupSonAni_Balance-Ani_SuperSonic
		dc.w SupSonAni_LookUp-Ani_SuperSonic
		dc.w SupSonAni_Duck-Ani_SuperSonic
		dc.w SonAni_Warp1-Ani_SuperSonic
		dc.w SonAni_Warp2-Ani_SuperSonic
		dc.w SonAni_Warp3-Ani_SuperSonic
		dc.w SonAni_Warp4-Ani_SuperSonic
		dc.w SupSonAni_Stop-Ani_SuperSonic
		dc.w SonAni_Float1-Ani_SuperSonic
		dc.w SonAni_Float2-Ani_SuperSonic
		dc.w SupSonAni_Spring-Ani_SuperSonic
		dc.w SupSonAni_Hang-Ani_SuperSonic
		dc.w SonAni_Leap1-Ani_SuperSonic
		dc.w SonAni_Leap2-Ani_SuperSonic
		dc.w SonAni_Surf-Ani_SuperSonic
		dc.w SupSonAni_GetAir-Ani_SuperSonic
		dc.w SonAni_Burnt-Ani_SuperSonic
		dc.w SonAni_Drown-Ani_SuperSonic
		dc.w SonAni_Death-Ani_SuperSonic
		dc.w SonAni_Shrink-Ani_SuperSonic
		dc.w SonAni_Hurt-Ani_SuperSonic
		dc.w SupSonAni_WaterSlide-Ani_SuperSonic
		dc.w SonAni_Null-Ani_SuperSonic
		dc.w SonAni_Float3-Ani_SuperSonic
		dc.w SonAni_Float4-Ani_SuperSonic
		dc.w SonAni_Transform-Ani_SuperSonic
		dc.w SonAni_SpinDash-Ani_SuperSonic	; (Sonic's frames, in Super colours)
	if (*-Ani_SuperSonic)<>(SonAni_Walk-Ani_Sonic)
		error "Ani_SuperSonic must have as many entries as Ani_Sonic"
	endif

SupSonAni_Walk:	dc.b $FF, fr_SuperWalk13, fr_SuperWalk14, fr_SuperWalk15, fr_SuperWalk16, fr_SuperWalk11, fr_SuperWalk12, afEnd
		even
SupSonAni_Run:	dc.b $FF, fr_SuperRun11, fr_SuperRun12, afEnd, afEnd, afEnd, afEnd, afEnd
		even
SupSonAni_Push:	dc.b $FD, fr_SuperPush1, fr_SuperPush2, fr_SuperPush3, fr_SuperPush4, afEnd, afEnd, afEnd
		even
SupSonAni_Wait:	dc.b 7, fr_SuperStand1, fr_SuperStand2, fr_SuperStand3, fr_SuperStand4
		dc.b fr_SuperStand1, fr_SuperStand2, fr_SuperStand3, fr_SuperStand4
		dc.b fr_SuperStand1, fr_SuperStand2, fr_SuperStand3, fr_SuperStand4
		dc.b fr_SuperWait1, fr_SuperWait2, fr_SuperWait3, fr_SuperWait4, fr_SuperWait5, fr_SuperWait6, afBack, 6
		even
SupSonAni_Balance:	dc.b 9, fr_SuperBalance1, fr_SuperBalance2, fr_SuperBalance3, fr_SuperBalance4, fr_SuperBalance5, fr_SuperBalance6, afEnd
		even
SupSonAni_LookUp:	dc.b $3F, fr_SuperLookUp, afEnd
		even
SupSonAni_Duck:	dc.b $3F, fr_SuperDuck, afEnd
		even
SupSonAni_Stop:	dc.b 7, fr_SuperStop1, fr_SuperStop2, afEnd
		even
SupSonAni_Spring:	dc.b $2F, fr_SuperSpring, afChange, id_Walk
		even
SupSonAni_Hang:	dc.b 4, fr_SuperHang1, fr_SuperHang2, afEnd
		even
SupSonAni_GetAir:	dc.b $B, fr_SuperGetAir, fr_SuperGetAir, fr_SuperWalk15, fr_SuperWalk16, afChange, id_Walk
		even
SupSonAni_WaterSlide:	dc.b 7, fr_SuperInjury, fr_SuperWaterSlide, afEnd
		even
