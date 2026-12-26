#!/bin/bash
# Compile every engine file and list the C library symbols it still needs.
cd "$(dirname "$0")/../guest" || exit 1
L=/opt/homebrew/opt/llvm/bin
mkdir -p ../build/rv; rm -f ../build/rv/*.o
for s in $(cat sources.txt); do
 $L/clang --target=riscv32-unknown-elf -march=rv32im -mabi=ilp32 -mno-relax -O2 -ffreestanding -nostdinc -Iinclude -Idoomgeneric -DDOOMGENERIC_RESX=320 -DDOOMGENERIC_RESY=200 -DCMAP256 -DNORMALUNIX -w -std=gnu11 -ffunction-sections -fdata-sections -c doomgeneric/$s.c -o ../build/rv/$s.o 2>&1 | grep -E "error"
done
cd ../build/rv
$L/llvm-nm *.o | awk 'NF==2&&$1=="U"{u[$2]=1} NF==3{d[$3]=1} END{for(x in u) if(!(x in d)) printf "%s ",x; print ""}'
$L/llvm-size *.o | awk '{t+=$1;d+=$2;b+=$3}END{print "text",t,"data",d,"bss",b}'
