#!/bin/bash
# Build the Windows program and the WebAssembly module from the compiled Brainfuck.
# Needs Homebrew mingw-w64, llvm, lld and binaryen.
set -e
cd "$(dirname "$0")/.."; mkdir -p build/web build/inc
x86_64-w64-mingw32-gcc -O2 -w -static -municode -mwindows -DBF_HOST -Ibuild -o build/BF-DOOM.exe tools/win.c build/doombf.c -lcomdlg32 -lgdi32 -lwinmm -lshell32 &
P=$!
printf 'typedef unsigned long size_t; void *memcpy(void*,const void*,size_t);' > build/inc/string.h
/opt/homebrew/opt/llvm/bin/clang --target=wasm32 -O2 -w -mbulk-memory -msign-ext -nostdlib -ffreestanding -DBF_HOST -Ibuild/inc -Ibuild -fuse-ld=/opt/homebrew/bin/wasm-ld -Wl,--no-entry -Wl,-z,stack-size=65536 -o build/web/raw.wasm tools/web.c build/doombf.c
# Let the program pause at the end of a frame and continue later.
wasm-opt -O2 --enable-bulk-memory --enable-sign-ext --asyncify --pass-arg=asyncify-imports@env.frame build/web/raw.wasm -o build/web/doom.wasm
rm build/web/raw.wasm; cp web/index.html web/bfdoom.js tools/DOOM1-WAD.txt build/web/; if [ -f build/doom1.wad ]; then cp build/doom1.wad build/web/; fi
wait $P; x86_64-w64-mingw32-strip build/BF-DOOM.exe
ls -l build/BF-DOOM.exe build/web/doom.wasm
