/* The CPU fetches from twice the program counter, so the translated code
   sits at 2 * .text. That range stays empty here and the image builder
   fills it. Addresses 0 to 255 are the register file. */
ENTRY(_start)
SECTIONS {
  . = 0x1000;
  .text : { *(.text.start) *(.text .text.*) }
  _etext = .;
  . = 2 * _etext;
  .patch : { *(.patch) }
  .rodata ALIGN(16) : { *(.rodata .rodata.* .srodata .srodata.*) }
  .data ALIGN(16) : { *(.data .data.* .sdata .sdata.*) }
  .bss ALIGN(16) (NOLOAD) : { *(.bss .bss.* .sbss .sbss.* COMMON) }
  __wad_start = ALIGN(16);
  /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.eh_frame*) }
}
