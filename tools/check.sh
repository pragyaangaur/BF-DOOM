#!/bin/bash
# Fuzz every instruction, then compare Doom frame by frame: the demo and three random games.
# The reference VM must match exactly. Native Doom may differ by one pixel in rare frames (see README).
cd "$(dirname "$0")/.."; export WAD=build/doom1.wad; O=build/out
run() { local tag=$1 frames=$2; shift 2; python3 tools/run_native.py $frames 29 $O/$tag "$@" > $O/${tag}log.txt 2>&1; }
rm -f $O/{n,r,b}{demo,play?}_hashes.txt
fuzz() { python3 tools/fuzz.py $O/$1.img $2 $3 > /dev/null; build/refvm $O/$1.img > $O/$1.ref 2>/dev/null; "${@:4}" < $O/$1.img > $O/$1.got 2>/dev/null; cmp $O/$1.ref $O/$1.got && echo "fuzz $1: $(wc -c < $O/$1.ref) bytes identical"; }
fuzz optimised 400 1 build/cpu & fuzz plain 8 2 build/cpu_plain & fuzz interpreter 3 3 build/bfi build/cpu.bf &
set1() { run n$1_ $2 "${@:3}" -- build/doom-native -iwad build/doom1.wad; run r$1_ $2 "${@:3}" -- build/refvm build/doom.img; run b$1_ $2 "${@:3}" -- bash -c 'cat build/wad.bin - | build/doom'; }
set1 demo 3000 & for s in 1 2 3; do set1 play$s 1500 play $s & done; wait
for t in demo play1 play2 play3; do
  n=$(wc -l < $O/b${t}_hashes.txt)
  cmp $O/r${t}_hashes.txt $O/b${t}_hashes.txt && echo "$t: $n frames match the reference VM, $(paste $O/n${t}_hashes.txt $O/b${t}_hashes.txt | awk '$1!=$2' | wc -l) differ from native, $(sort -u $O/b${t}_hashes.txt | wc -l) distinct"
done

node --no-warnings tools/web_test.mjs
