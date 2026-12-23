; ===========================================================================
; Sega 32X cartridge header, 68000 jump table, MARS header and boot code
; ---------------------------------------------------------------------------
; Layout of the first $800 bytes of a 32X cartridge:
;   $000-$0FF  68000 vectors. At power-on the console is a plain Mega Drive,
;              so every vector points at the Sega boot code at $3F0, which
;              switches the 32X adapter on. After that the adapter's own vector
;              ROM routes every exception through the jump table at $200.
;   $100-$1FF  Mega Drive header, system ID "SEGA 32X".
;   $200-$3BF  68000 exception jump table (one 6-byte JMP per vector).
;   $3C0-$3EF  MARS user header: where the SH-2 program lives and starts.
;   $3F0-$7FF  Sega's standard 32X security/boot code (must be bit-exact).
;   $800       First instruction the 68000 runs once the 32X is initialised.
;
; With the adapter enabled and RV=0, cartridge ROM is visible to the 68000 at
; $880000-$8FFFFF (first 512KB, fixed) and $900000-$9FFFFF (1MB bank, bank 0
; selected by default). The engine is bigger than 512KB, so all of it is
; assembled to run from the $900000 window (see ROM_Base in 32X/Equates.asm).
; ===========================================================================

StartOfRom:
Vectors:
		dc.l v_systemstack&$FFFFFF	; Initial SP (the boot code reloads SP from here)
		rept 63
		dc.l $000003F0			; everything else enters the 32X boot code
		endm

; ---------------------------------------------------------------------------
; Mega Drive header ($100)
; ---------------------------------------------------------------------------
		dc.b "SEGA 32X        " ; Hardware system ID - must be "SEGA 32X" for the 32X boot ROM
		dc.b "(C)SEGA 1991.APR" ; Copyright holder and release date
		dc.b "SONIC THE HEDGEHOG PURISH ENGINE 32X            " ; Domestic name
		dc.b "SONIC THE HEDGEHOG PURISH ENGINE 32X            " ; International name
		dc.b "GM MK-0000 -00"	; Serial/version number
Checksum:
		dc.w 0			; Filled in by the build script (fix_header)
		dc.b "J               " ; I/O support
		dc.l 0			; Start address of ROM
RomEndLoc:	dc.l EndOfRom-StartOfRom-1	; End address of ROM (rewritten by fix_header)
		dc.l $FF0000		; Start address of RAM
		dc.l $FFFFFF		; End address of RAM
		if EnableSRAM=1
		dc.b $52, $41, $A0+(BackupSRAM<<6)+(AddressSRAM<<3), $20 ; SRAM support
		else
		dc.l $20202020
		endif
		if EnableSRAM=1
		dc.l $200001		; SRAM start (odd bytes)
		dc.l $203FFF		; SRAM end
		else
		dc.l $20202020		; SRAM start
		dc.l $20202020		; SRAM end
		endif
		dc.b "                                                    " ; Notes (52 bytes)
		dc.b "JUE             " ; Region (Country code)
EndOfHeader:

; ---------------------------------------------------------------------------
; 68000 exception jump table ($200)
; Entry for vector n (n >= 2) lives at $200 + (n-1)*6. Entry 0 is the reset
; (hot start) entry. Targets are absolute, so they point straight into the
; engine's handlers in the $900000 window.
; ---------------------------------------------------------------------------
MarsJump	macro target
		dc.w $4EF9
		dc.l target
		endm

		MarsJump	Mars_HotStart	; reset / hot start
		MarsJump	BusError	; vector 2
		MarsJump	AddressError	; 3
		MarsJump	IllegalInstr	; 4
		MarsJump	ZeroDivide	; 5
		MarsJump	ChkInstr	; 6
		MarsJump	TrapvInstr	; 7
		MarsJump	PrivilegeViol	; 8
		MarsJump	Trace		; 9
		MarsJump	Line1010Emu	; 10
		MarsJump	Line1111Emu	; 11
		rept 12
		MarsJump	ErrorExcept	; 12-23 reserved
		endm
		MarsJump	ErrorExcept	; 24 spurious
		MarsJump	ErrorTrap	; 25 IRQ 1
		MarsJump	ErrorTrap	; 26 IRQ 2 (external)
		MarsJump	ErrorTrap	; 27 IRQ 3
		MarsJump	HBlank		; 28 IRQ 4 - horizontal interrupt
		MarsJump	ErrorTrap	; 29 IRQ 5
		MarsJump	VBlank		; 30 IRQ 6 - vertical interrupt
		MarsJump	ErrorTrap	; 31 IRQ 7
		rept 16
		MarsJump	ErrorTrap	; 32-47 TRAP #0-#15
		endm
		dc.b [($3C0-(*-StartOfRom))]$FF	; pad up to the MARS header

; ---------------------------------------------------------------------------
; MARS user header ($3C0)
; The SH-2 boot ROMs copy [size] bytes from cartridge offset [source] to
; SDRAM offset [destination], then start each SH-2 at its PC with its VBR.
; ---------------------------------------------------------------------------
		if (*-StartOfRom)<>$3C0
			error "MARS header must be at $3C0, it is at $\{*-StartOfRom}"
		endif
		dc.b "PURISH ENGINE   "		; module name (16 bytes)
		dc.l 0				; version
		dc.l SH2_Program-StartOfRom	; source (offset in ROM)
		dc.l 0				; destination (offset in SDRAM)
		dc.l SH2_Program_End-SH2_Program	; size (must be non-zero)
		dc.l SH2_MasterStart		; master SH-2 PC
		dc.l SH2_SlaveStart		; slave SH-2 PC
		dc.l SH2_MasterVBR		; master SH-2 VBR
		dc.l SH2_SlaveVBR		; slave SH-2 VBR

; ---------------------------------------------------------------------------
; Sega standard 32X boot code for the 68000 side ($3F0-$7FF)
; Initialises the 32X adapter, checks the SH-2s and the ROM checksum, and
; falls through to $800 with carry set on error.
; ---------------------------------------------------------------------------
		if (*-StartOfRom)<>$3F0
			error "32X boot code must be at $3F0, it is at $\{*-StartOfRom}"
		endif
		include	"32X/secblock.inc"

; ---------------------------------------------------------------------------
; $800: the 68000 arrives here (running at $880800) once the 32X is set up.
; ---------------------------------------------------------------------------
		if (*-StartOfRom)<>$800
			error "68000 entry must be at $800, it is at $\{*-StartOfRom}"
		endif
Mars_HotStart:
		move.w	#$2700,sr
		move.w	#0,(mars_bank_set).l	; $900000 window = ROM bank 0
		bclr	#0,(mars_dreq_ctrl+1).l	; RV=0: ROM at $880000/$900000
		lea	(mars_comm0).l,a0
		move.l	#$FFFFF,d0		; bounded wait for the SH-2 boot ROMs
.waitmaster:	cmpi.l	#'M_OK',(a0)
		beq.s	.waitslave
		subq.l	#1,d0
		bne.s	.waitmaster
.waitslave:	cmpi.l	#'S_OK',4(a0)
		beq.s	.release
		subq.l	#1,d0
		bne.s	.waitslave
.release:	clr.l	(a0)			; COMM0: release the master SH-2
		clr.l	4(a0)			; COMM4: release the slave SH-2
		movea.l	(Vectors).l,sp		; v_systemstack
		jmp	(EntryPoint).l		; continue in the $900000 window

; ---------------------------------------------------------------------------
; SH-2 program, copied to SDRAM by the 32X boot ROM
; ---------------------------------------------------------------------------
; Built from 32X/sh2 (C + startup code, sh-elf-gcc). Linked at $06000000 with
; fixed entry points; rebuild it with the Makefile there after changing the
; SH-2 code or the background art.
SH2_MasterVBR	=	$06000000
SH2_SlaveVBR	=	$06000120
SH2_MasterStart	=	$06000240
SH2_SlaveStart	=	$06000244

		align	16
SH2_Program:
		binclude	"32X/sh2/sh2.bin"
SH2_Program_End:
		even
