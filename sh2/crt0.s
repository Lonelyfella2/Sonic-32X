! ===========================================================================
! SH-2 startup for the Purish Engine 32X port.
! Linked at 0x06000000 (SDRAM); the 32X boot ROM copies this whole image
! there from the cartridge before starting the SH-2s. Fixed entry points:
!   0x06000000 master VBR   0x06000120 slave VBR
!   0x06000240 master PC    0x06000244 slave PC
! ===========================================================================

        .section .text.start,"ax"
        .global _start
_start:

! Master vector table (64 CPU vectors + 8 32X interrupt vectors)
master_vbr:
        .long   master_start, 0x0603F800, master_start, 0x0603F800
        .rept   67
        .long   hang
        .endr
        .long   master_vres             /* vector 71: VRES (reset button) */

! Slave vector table
slave_vbr:
        .long   slave_start, 0x06040000, slave_start, 0x06040000
        .rept   62
        .long   hang
        .endr
        .long   _slave_dma_isr          /* vector 66: DMA channel 1 (PWM audio) */
        .rept   4
        .long   hang
        .endr
        .long   slave_vres              /* vector 71: VRES (reset button) */

! 0x06000240 / 0x06000244: fixed entry points named in the MARS header
        bra     master_start
        nop
        bra     slave_start
        nop

! ---------------------------------------------------------------------------
master_start:
        mov.l   l_srmask,r0
        ldc     r0,sr                   /* interrupts masked */
        mov.l   l_mstack,r15
        mov.l   l_cctl,r0
        mov     #0x10,r1                /* purge cache, cache off */
        mov.b   r1,@r0
        mov.l   l_comm,r1
        mov.l   l_mok,r2
1:      mov.l   @r1,r0                  /* wait until the 68000 clears "M_OK" */
        cmp/eq  r2,r0
        bt      1b
        mov.l   l_adapter,r1
        mov     #0x80,r0                /* FM=1: SH-2s own the 32X VDP */
        mov.b   r0,@r1
        ! clear .bss
        mov.l   l_bss,r1
        mov.l   l_bss_end,r2
        mov     #0,r0
2:      cmp/hs  r2,r1
        bt      3f
        mov.l   r0,@r1
        bra     2b
        add     #4,r1
3:      mov.l   l_cctl,r0
        mov     #0x11,r1                /* purge cache, cache on */
        mov.b   r1,@r0
        mov.l   l_srvres,r0             /* only VRES (level 14) gets through */
        ldc     r0,sr
        mov.l   l_master_main,r0
        jsr     @r0
        nop
        bra     hang
        nop

! ---------------------------------------------------------------------------
slave_start:
        mov.l   l_srmask,r0
        ldc     r0,sr
        mov.l   l_sstack,r15
        mov.l   l_cctl,r0
        mov     #0x10,r1
        mov.b   r1,@r0
        mov.l   l_comm,r1
        mov.l   l_sok,r2
1:      mov.l   @(4,r1),r0              /* wait until the 68000 clears "S_OK" */
        cmp/eq  r2,r0
        bt      1b
        mov.l   l_cctl,r0
        mov     #0x11,r1
        mov.b   r1,@r0
        mov.l   l_slave_main,r0
        jsr     @r0
        nop
hang:
        bra     hang
        nop

! ---------------------------------------------------------------------------
! Reset button: the 68000 restarts and the 32X raises VRES on both SH-2s
! (they are not reset themselves). Each one stops what it was doing, says
! it is ready again ("M_OK"/"S_OK", which the 68000 waits for at $800) and
! starts over from the top, as after power-on. Without this the 68000 waited
! several seconds on a black screen after a reset, and the slave hung.
master_vres:
        mov.l   l_srmask,r0
        ldc     r0,sr
        mov.l   l_mstack,r15
        mov.l   l_adapter,r1
        mov.w   r0,@(0x14,r1)           /* acknowledge VRES */
        mov.l   l_vdp,r1
        mov     #0,r0
        mov.w   r0,@r1                  /* 32X layer off */
        mov.l   l_comm,r1
        mov.l   l_mok,r0
        mov.l   r0,@r1                  /* COMM0 = "M_OK" */
        bra     master_start
        nop

slave_vres:
        mov.l   l_srmask,r0
        ldc     r0,sr
        mov.l   l_sstack,r15
        mov.l   l_adapter,r1
        mov.w   r0,@(0x14,r1)           /* acknowledge VRES */
        mov.l   l_chcr1,r1
        mov     #0,r0
        mov.l   r0,@r1                  /* stop the PWM sample DMA */
        mov.l   l_pwmctl,r1
        mov.w   r0,@r1                  /* PWM off */
        mov.l   l_comm,r1
        mov.l   l_sok,r0
        mov.l   r0,@(4,r1)              /* COMM4 = "S_OK" */
        bra     slave_start
        nop

        .align  2
l_srmask:       .long   0x000000F0
l_srvres:       .long   0x000000D0
l_vdp:          .long   0x20004100
l_chcr1:        .long   0xFFFFFF9C
l_pwmctl:       .long   0x20004030
l_mstack:       .long   0x0603F800
l_sstack:       .long   0x06040000
l_cctl:         .long   0xFFFFFE92
l_comm:         .long   0x20004020
l_adapter:      .long   0x20004000
l_mok:          .ascii  "M_OK"
l_sok:          .ascii  "S_OK"
l_bss:          .long   __bss_start
l_bss_end:      .long   __bss_end
l_master_main:  .long   _master_main
l_slave_main:   .long   _slave_main
