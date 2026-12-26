# BF DOOM

This is the real Doom engine running inside a Brainfuck program. [`doom.bf`](doom.bf) has 48,917,039 commands and uses only the eight standard ones. It holds a 32-bit CPU written in Brainfuck and the compiled engine. All the game logic and all the drawing happen on the Brainfuck tape.

It draws about 214 frames per second on an Apple M4 when it goes through the optimising compiler made for this project. The original game runs at 35.

## Play it on a Mac

1. Download [BF-DOOM-mac.zip](https://github.com/pragyaangaur/BF-DOOM/releases/latest/download/BF-DOOM-mac.zip) and open it to unpack the app. It is under 1 MB and runs on Apple silicon and Intel Macs with macOS 12 or later.
2. Get `doom1.wad`, the data file from the free shareware version of Doom. The Doom Wiki has a page about [the file](https://doomwiki.org/wiki/DOOM1.WAD) and a guide on [how to get Doom](https://doomwiki.org/wiki/How_to_download_and_run_Doom). If you already have a copy of the shareware game, the file is in its folder.
3. Open BF DOOM and choose `doom1.wad` when it asks. It remembers the file for next time.

The app is not notarised by Apple, so macOS will block it the first time. Open System Settings, go to Privacy & Security, and press Open Anyway next to BF DOOM.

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

## Run the Brainfuck yourself

`doom.bf` needs 8-bit cells that wrap around and a tape of about 52 million cells. It reads the game data as input, then the elapsed time and the key presses after each frame. An ordinary interpreter would be far too slow, so use the compiler on the [`toolchain`](https://github.com/pragyaangaur/BF-DOOM/tree/toolchain) branch. It turns any Brainfuck program into C.

```bash
git clone --branch toolchain https://github.com/pragyaangaur/BF-DOOM.git
```

```bash
cd BF-DOOM && brew install llvm lld && ./build.sh path/to/doom1.wad
```

## What is in this repository

- The `main` branch holds the Brainfuck program.
- The `toolchain` branch holds everything that makes it: the Doom source, the CPU generator, the compiler, the Mac player and the tests. Its README explains how it works and what was checked.

## Earlier work

Two other projects were found in a search on 26 December 2026.

- [jasperdevs/BFDoom](https://github.com/jasperdevs/BFDoom) (May 2026) compiled doomgeneric to a 518 MB Brainfuck file with ELVM, so it was first to compile the engine. Its notes say that play resumes from a saved snapshot and that keyboard input is handled in a "host fast path".
- [JeddOnCopa/BFDOOM](https://github.com/JeddOnCopa/BFDOOM) (December 2026) is an original ASCII game inspired by Doom, written in Brainfuck.

A [post from August 2025](https://dev.to/ahineya/i-made-a-professional-grade-brainfuck-ide-and-used-it-to-come-closer-than-ever-to-running-doom-in-4k7i) also shows the Doom title picture from a virtual machine in Brainfuck.

## Licence

BF DOOM is under the GNU GPL version 2, like the Doom source it is built from. The matching source is on the `toolchain` branch. Doom and its game data belong to id Software, and no game data is included here. This project is not connected with id Software.
