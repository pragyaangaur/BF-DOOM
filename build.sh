#!/bin/bash
# Build everything. Needs a Mac with Homebrew llvm, lld, mingw-w64 and binaryen. If you give it a WAD, the WAD goes into the app, the zips and the web folder.
# Usage: ./build.sh [path/to/doom1.wad]
set -e
cd "$(dirname "$0")"; mkdir -p build/out
if [ -n "$1" ] && [ "$1" != build/doom1.wad ]; then cp "$1" build/doom1.wad; fi
bash tools/build_guest.sh
python3 tools/genops.py > build/ops.h
python3 tools/mkimage.py --layout build/doom.elf > build/layout.h
U="-arch arm64 -arch x86_64 -mmacosx-version-min=12.0"
clang -O2 -w -Ibuild -o build/refvm tools/refvm.c & clang -O2 -o build/bfi tools/bfi.c &
clang -O2 $U -fobjc-arc -framework Cocoa -framework Carbon -framework QuartzCore -Ibuild -w -o build/player tools/player.m &
( python3 tools/gencpu.py build/cpu.bf; python3 tools/bfc.py build/cpu.bf build/cpu.c; clang -O2 -w -o build/cpu build/cpu.c
  python3 tools/bfc.py --plain build/cpu.bf build/plain.c; clang -O1 -w -o build/cpu_plain build/plain.c ) &
python3 tools/gencpu.py build/doom.bf build/doom.elf
python3 tools/bfc.py build/doom.bf build/doombf.c; clang -O2 $U -w -o build/doom build/doombf.c
wait
if [ -f build/doom1.wad ]; then
  python3 tools/mkimage.py build/doom.elf build/doom1.wad build/doom.img
  python3 tools/mkimage.py --wad build/doom.elf build/doom1.wad build/wad.bin
fi
# The app.
A="build/BF DOOM.app"; rm -rf "$A"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
cp build/player "$A/Contents/MacOS/BF DOOM"; cp build/doom guest/LICENSE "$A/Contents/Resources/"
if [ -f build/doom1.wad ]; then cp build/doom1.wad tools/DOOM1-WAD.txt "$A/Contents/Resources/"; fi
cat > "$A/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>BF DOOM</string><key>CFBundleIdentifier</key><string>dev.pragyaangaur.bfdoom</string>
<key>CFBundleName</key><string>BF DOOM</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.2.0</string><key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>12.0</string><key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
codesign --force --sign - "$A/Contents/Resources/doom"; codesign --force --sign - "$A"
( cd build; rm -f BF-DOOM-mac.zip doom.bf.zip; ditto -c -k --keepParent "BF DOOM.app" BF-DOOM-mac.zip )
tools/build_hosts.sh
( cd build; rm -f BF-DOOM-windows.zip; cp ../guest/LICENSE LICENSE.txt; zip -qj BF-DOOM-windows.zip BF-DOOM.exe LICENSE.txt ../tools/DOOM1-WAD.txt $(ls doom1.wad 2>/dev/null) )
ls -l build/doom.bf build/*.zip
