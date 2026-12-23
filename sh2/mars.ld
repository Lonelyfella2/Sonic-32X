/* Whole SH-2 program in SDRAM, copied there by the 32X boot ROM. */
OUTPUT_ARCH(sh)
ENTRY(_start)
SECTIONS
{
  . = 0x06000000;
  .text : {
    KEEP(*(.text.start))
    *(.text .text.*)
    *(.rodata .rodata.*)
    *(.data .data.* .sdata .sdata.*)
    . = ALIGN(16);
  }
  __image_end = .;
  .bss (NOLOAD) : {
    __bss_start = .;
    *(.bss .bss.* COMMON)
    . = ALIGN(4);
    __bss_end = .;
  }
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame) }
}
/* the master stack grows down from 0x0603F800; keep at least 5.75 KB for it */
ASSERT(__bss_end <= 0x0603E100, "SH-2 program does not fit in SDRAM below the stacks")
