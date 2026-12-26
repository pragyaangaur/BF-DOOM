#!/bin/bash
# Build the Windows program as one file from the compiled Brainfuck. Needs Homebrew mingw-w64.
# If build/doom1.wad exists, it goes inside the program, unmodified.
set -e
cd "$(dirname "$0")/.."
echo 'LICENSE RCDATA "guest/LICENSE"' > build/win.rc
if [ -f build/doom1.wad ]; then printf 'GAMEDATA RCDATA "build/doom1.wad"\nGAMEDATA_NOTE RCDATA "tools/DOOM1-WAD.txt"\n' >> build/win.rc; fi
x86_64-w64-mingw32-windres build/win.rc build/win.o
x86_64-w64-mingw32-gcc -O2 -w -static -municode -mwindows -DBF_HOST -Ibuild -o build/BF-DOOM.exe tools/win.c build/doombf.c build/win.o -lcomdlg32 -lgdi32 -lwinmm -lshell32
x86_64-w64-mingw32-strip build/BF-DOOM.exe
