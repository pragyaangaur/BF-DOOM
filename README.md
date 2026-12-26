# BF DOOM

![The name BF DOOM, spelled with commands from doom.bf](docs/banner.png)

This is the real Doom engine running inside a Brainfuck program. [`doom.bf`](doom.bf) has 48,917,039 commands and uses only the eight standard ones. It holds a 32-bit CPU written in Brainfuck and the compiled engine. All the game logic and all the drawing happen on the Brainfuck tape.

It draws about 214 frames per second on an Apple M4 when it goes through the optimising compiler made for this project. The original game runs at 35.

## Play it

The download does not include the game data, because that belongs to id Software. You add one file, `doom1.wad`, from the free shareware version of Doom. The Doom Wiki has a page about [the file](https://doomwiki.org/wiki/DOOM1.WAD) and a guide on [how to get Doom](https://doomwiki.org/wiki/How_to_download_and_run_Doom). If you already have a copy of the shareware game, the file is in its folder.

**Mac** (macOS 12 or later, Apple silicon or Intel)

1. Download [BF-DOOM-mac.zip](https://github.com/pragyaangaur/BF-DOOM/releases/latest/download/BF-DOOM-mac.zip) and open it to unpack the app.
2. Open BF DOOM and choose `doom1.wad` when it asks. It remembers the file for next time.
3. macOS blocks the app the first time, because it is not notarised by Apple. Open System Settings, go to Privacy & Security, and press Open Anyway next to BF DOOM.

**Windows** (64-bit)

1. Download [BF-DOOM-windows.zip](https://github.com/pragyaangaur/BF-DOOM/releases/latest/download/BF-DOOM-windows.zip) and unpack it.
2. Put `doom1.wad` in the same folder as `BF-DOOM.exe`, or choose it when the program asks.
3. The program is not signed, so Windows may show a warning. Press More info and then Run anyway.

The Windows version was tested with Wine on a Mac. It has not been tried on a real Windows PC yet, so please open an issue if something goes wrong.

| Key | Action |
| --- | --- |
| Arrow keys, or W and S | Move and turn |
| A and D | Strafe |
| F or Control | Fire |
| Space or E | Open doors and press switches |
| Shift | Run |
| 1 to 7 | Change weapon |
| Tab | Map |
| Escape | Menu |

There is no sound. Saved games last until you close the window.

## What it looks like inside

This is the whole of `doom.bf`. The green and orange band at the top is the Doom engine, written into memory as runs of plus and minus. The blue part below it is the CPU, which spends most of its commands moving the head.

![Every command in doom.bf, coloured by type](docs/map.png)

Brainfuck can only move one cell at a time, so reading memory means walking there and back. The compiler proves when such a walk has a simple result and turns it into one array read.

![How the CPU reads a byte from the tape](docs/tape.png)

## Run the Brainfuck yourself

`doom.bf` needs 8-bit cells that wrap around and a tape of about 52 million cells. It reads the game data as input, then the elapsed time and the key presses after each frame. An ordinary interpreter would be far too slow, so use the compiler on the [`toolchain`](https://github.com/pragyaangaur/BF-DOOM/tree/toolchain) branch. It turns any Brainfuck program into C.

```bash
git clone --branch toolchain https://github.com/pragyaangaur/BF-DOOM.git
```

```bash
cd BF-DOOM && brew install llvm lld mingw-w64 binaryen && ./build.sh path/to/doom1.wad
```

## What is in this repository

- The `main` branch holds the Brainfuck program.
- The `toolchain` branch holds everything that makes it: the Doom source, the CPU generator, the compiler, the Mac and Windows players and the tests. Its README explains how it works and what was checked.

## Earlier work

Two other projects were found in a search on 26 December 2026.

- [jasperdevs/BFDoom](https://github.com/jasperdevs/BFDoom) (May 2026) compiled doomgeneric to a 518 MB Brainfuck file with ELVM, so it was first to compile the engine. Its notes say that play resumes from a saved snapshot and that keyboard input is handled in a "host fast path".
- [JeddOnCopa/BFDOOM](https://github.com/JeddOnCopa/BFDOOM) (December 2026) is an original ASCII game inspired by Doom, written in Brainfuck.

A [post from August 2025](https://dev.to/ahineya/i-made-a-professional-grade-brainfuck-ide-and-used-it-to-come-closer-than-ever-to-running-doom-in-4k7i) also shows the Doom title picture from a virtual machine in Brainfuck.

## Licence

BF DOOM is under the GNU GPL version 2, like the Doom source it is built from. The matching source is on the `toolchain` branch. Doom and its game data belong to id Software, and no game data is included here. This project is not connected with id Software.
