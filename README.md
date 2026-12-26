# BF DOOM

![The name BF DOOM, spelled with commands from doom.bf](docs/banner.png)

This is the real Doom engine running inside a Brainfuck program. [`doom.bf`](doom.bf) has 48,937,010 commands and uses only the eight standard ones. It holds a 32-bit CPU written in Brainfuck and the compiled engine. All the game logic and all the drawing happen on the Brainfuck tape.

It draws about 214 frames per second on an Apple M4 when it goes through the optimising compiler made for this project. The original game runs at 35.

## Play it

There is one file to download, and the game is inside it.

| | Download | First time only |
| --- | --- | --- |
| **Mac** | [BF-DOOM-mac.zip](https://github.com/pragyaangaur/BF-DOOM/releases/latest/download/BF-DOOM-mac.zip) | Open the zip, then open BF DOOM. When macOS blocks it, go to System Settings, then Privacy & Security, and press Open Anyway. |
| **Windows** | [BF-DOOM.exe](https://github.com/pragyaangaur/BF-DOOM/releases/latest/download/BF-DOOM.exe) | Open it. If Windows shows a warning, press More info and then Run anyway. |

The warnings appear because the programs are not signed with a paid certificate. You need macOS 12 or later, or 64-bit Windows.

Click the picture to use the mouse, and press Escape to get the pointer back.

| Control | Action |
| --- | --- |
| W, A, S, D | Move |
| Mouse, or the left and right arrow keys | Turn |
| Left click, F or Control | Fire |
| Right click, Space or E | Open doors and press switches |
| Shift | Run |
| 1 to 7 | Change weapon |
| Tab | Map |
| Escape | Menu, and free the mouse |
| Arrow keys and Enter | Choose in the menu |

This is the shareware version of Doom 1.9, which has the first episode with nine levels. The Windows version was tested with Wine on a Mac and has not been tried on a real Windows PC yet, so please open an issue if something goes wrong.

There is no sound. Saved games last until you close the window.

## What it looks like inside

This is the whole of `doom.bf`. The green and orange band at the top is the Doom engine, written into memory as runs of plus and minus. The blue part below it is the CPU, which spends most of its commands moving the head.

![Every command in doom.bf, coloured by type](docs/map.png)

Brainfuck can only move one cell at a time, so reading memory means walking there and back. The compiler proves when such a walk has a simple result and turns it into one array read.

![How the CPU reads a byte from the tape](docs/tape.png)

## Run the Brainfuck yourself

`doom.bf` needs 8-bit cells that wrap around and a tape of about 52 million cells. It reads the game data as input, then the elapsed time and the key presses and mouse movement after each frame. An ordinary interpreter would be far too slow, so use the compiler on the [`toolchain`](https://github.com/pragyaangaur/BF-DOOM/tree/toolchain) branch. It turns any Brainfuck program into C.

```bash
git clone --branch toolchain https://github.com/pragyaangaur/BF-DOOM.git
```

```bash
cd BF-DOOM && brew install llvm lld mingw-w64 && ./build.sh path/to/doom1.wad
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

BF DOOM is under the GNU GPL version 2, like the Doom source it is built from. The matching source is on the `toolchain` branch. The releases also contain `doom1.wad`, the shareware data file of Doom 1.9. It is unmodified, it is copyright id Software, and the GPL does not cover it. It is not stored in this repository. Doom belongs to id Software. This project is not connected with id Software.
