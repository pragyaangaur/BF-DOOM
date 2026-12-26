# BF DOOM toolchain

This branch holds everything that makes [`doom.bf`](https://github.com/pragyaangaur/BF-DOOM): the Doom source, the CPU generator, the Brainfuck compiler, the Mac and Windows players and the tests. If you only want to play, use the steps on the [main page](https://github.com/pragyaangaur/BF-DOOM).

## Build

You need a Mac, Homebrew `llvm`, `lld` and `mingw-w64`, and a shareware `doom1.wad` for the checks.

```bash
./build.sh path/to/doom1.wad
```

```bash
tools/check.sh
```

The app is written to `build/BF DOOM.app` and the Windows program to `build/BF-DOOM.exe`. If you give the script a WAD, it goes inside both of them, unmodified. `tools/pictures.py` draws the pictures in the README of the main branch and needs Pillow and NumPy.

## How it works

1. The Doom source (doomgeneric, unmodified) is compiled for 32-bit RISC-V. A small C library and platform layer are in `guest/port/`.
2. `tools/mkimage.py` translates each RISC-V instruction into an 8-byte form that is easy to decode in Brainfuck.
3. `tools/gencpu.py` writes the CPU as Brainfuck. The tape has three interleaved lanes: guest memory, cells that travel with the head, and scratch cells that stay in place. The CPU first builds a table with an entry for every pair of bytes, and uses it for carries, comparisons, AND and multiplication.
4. `tools/bfc.py` compiles any Brainfuck program to C. It knows nothing about Doom or the CPU. It runs the program symbolically and proves which cells are zero, so a loop that walks the head across the tape becomes one array access. If the proof fails, it writes a plain translation.

`build.sh` writes `build/doom.bf`, which holds the CPU and the engine and reads the WAD as input. `tools/gencpu.py` can also put the WAD inside, which gives one file of about 333 million commands.

The program assumes 8-bit cells that wrap around and a tape of about 52 million cells.

## What was checked

`tools/check.sh` runs all of these tests in about 25 seconds.

- Every instruction except `IN` and `HALT` is run on random values and compared with a reference model in C. This is done with the optimised build, the plain translation and a separate ordinary interpreter (`tools/bfi.c`).
- 7,500 frames of Doom are compared with the reference model: 3,000 frames of the title loop and demos, and three games with random key presses and mouse movement. All of them match exactly.
- The same frames are compared with a normal 64-bit build of Doom. 7,477 match exactly, and 23 differ by one pixel each. Doom sometimes reads one byte past the end of a wall texture, and that byte depends on the memory layout. In an earlier run without mouse movement, the textures were padded with zeros in both builds, and then all 7,500 frames matched.
- The mouse was tested in the Mac player and in the Windows player under Wine, by moving it, clicking, and comparing the pictures.

## Limits

- The full game has only been run through the compiler here. An ordinary interpreter passes the instruction tests, but it would be far too slow for Doom.
- Integer division is done in software. The floating point code for the mouse and the benchmark report is not supported, and the program stops with a message if it is reached.

## Licence

The program and its tools are under the GNU GPL version 2. The full text is in `guest/LICENSE`. The WAD belongs to id Software and is not included.
