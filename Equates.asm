; ===========================================================================
; Sega 32X equates (68000 side)
; ===========================================================================

; Where the cartridge ROM is seen by the 68000 once the 32X adapter is on
; (RV=0). The whole engine is assembled to run from the 1MB banked window.
ROM_Base:		equ $900000	; $900000-$9FFFFF, bank selected by mars_bank_set
ROM_FixedBase:		equ $880000	; $880000-$8FFFFF, always the first 512KB

; 32X system registers, 68000 view
mars_adapter_ctrl:	equ $A15100	; ADEN / RES / FM
mars_int_ctrl:		equ $A15102	; SH-2 interrupt request
mars_bank_set:		equ $A15104	; $900000 window bank (bits 0-1)
mars_dreq_ctrl:		equ $A15106	; bit 0 of the low byte = RV
mars_comm0:		equ $A15120	; COMM0-COMM15

; Spring Yard Zone 32X background (32X/sh2/syz_bg.bin): build.lua appends it
; to the ROM file at this offset, past the 1MB the 68000 can see. Only the
; SH-2 reads it (through its own view of the whole cartridge).
Mars_SYZBackground_Off:	equ	$180000	; banded backgrounds (32X/sh2/mars_bg_gen.py),
Mars_SBZBackground_Off:	equ	$18C000	; appended to the ROM by build.lua past the
Mars_SLZBackground_Off:	equ	$1A8000	; 68000's 1MB window (only the SH-2 reads them)
Mars_SBZ3Background_Off:	equ	$1B4000
Mars_FZBackground_Off:	equ	$1D4000
Mars_GiantRingArt_Off:	equ	$160000	; giant ring frames (artunc/Giant Ring.unc, 8 x $800 bytes); DMA'd with RV=1
Mars_GiantRingFlash_Off:	equ	$164000	; giant ring flash frames (artunc/Giant Ring Flash.unc)
Mars_SonicLine1Art_Off:	equ	$124000	; Sonic's art recoloured for palette line 1 (used while Super)
Mars_SuperSonicLine1Art_Off:	equ	$130000	; Super Sonic's art recoloured for palette line 1
Mars_SSEmeralds_Off:	equ	$13C000	; special stage emerald frames (EMERALD_ROM_OFF in 32X/sh2/ss.c)
Mars_SuperSonicArt_Off:	equ	$150000	; Super Sonic's sprite tiles (artunc/Super Sonic.bin); the VDP DMAs them with RV=1
Mars_SEGABackground_Off:	equ	$168000	; SEGA intro frames (32X/tools/sega_frames_prepare.py)
