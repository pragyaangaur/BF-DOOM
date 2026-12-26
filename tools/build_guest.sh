#!/bin/bash
# Build Doom twice: as an RV32 ELF for the Brainfuck CPU, and natively as the reference.
set -e
cd "$(dirname "$0")/../guest"
L=/opt/homebrew/opt/llvm/bin; B=../build; mkdir -p $B/rv $B/native; rm -f $B/rv/*.o
D="-Idoomgeneric -DDOOMGENERIC_RESX=320 -DDOOMGENERIC_RESY=200 -DCMAP256 -DNORMALUNIX -w -std=gnu11"
R="$L/clang --target=riscv32-unknown-elf -march=rv32i_zmmul -mabi=ilp32 -O2 -ffreestanding -fno-builtin -nostdinc -Iinclude $D -ffunction-sections -fdata-sections -fno-jump-tables"
export R D B
one() { $R -c doomgeneric/$1.c -o $B/rv/$1.o && clang -O2 $D -c doomgeneric/$1.c -o $B/native/$1.o; }
export -f one
tr ' ' '\n' < sources.txt | xargs -P 10 -n 1 bash -c 'one $0'
for s in libc nofloat platform wadfile; do $R -c port/$s.c -o $B/rv/port_$s.o; done
for s in native platform wadfile; do clang -O2 $D -c port/$s.c -o $B/native/port_$s.o; done
/opt/homebrew/bin/ld.lld -T port/link.ld --gc-sections -o $B/doom.elf $B/rv/*.o
clang -o $B/doom-native $B/native/*.o
$L/llvm-size $B/doom.elf
