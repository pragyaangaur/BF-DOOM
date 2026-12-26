/* The part of the Windows player that talks to the Brainfuck program. It feeds
   the WAD to the Brainfuck program and reads the frames that come back.
   The player supplies wad, wad_size and next_frame, which shows px with pal and
   then fills reply and reply_n. */
#include <stdint.h>
#include "layout.h"
static const uint8_t *wad; static uint32_t wad_size;
static uint8_t pal[768], px[64000], reply[520]; static int reply_n, reply_at;
static void next_frame(void);
static void text(int c);
void out(uint8_t c) {
    static int part, n;   /* 0 text, 1 palette flag, 2 palette, 3 pixels */
    switch (part) {
    case 0: if (c == 1) part = 1; else text(c); break;
    case 1: part = c ? 2 : 3; n = 0; break;
    case 2: pal[n++] = c; if (n == 768) part = 3, n = 0; break;
    case 3: px[n++] = c; if (n == 64000) part = 0; break;
    }
}
/* The program reads chunks: a length byte, a 3-byte address, then the data.
   First the size of the WAD, then the WAD, then a zero. */
static int feed(uint8_t *c) {
    static uint32_t part, at, left, head;
    const uint8_t *d = part ? wad : (const uint8_t *)&wad_size; uint32_t size = part ? wad_size : 4, base = part ? WAD_AT : SIZE_AT;
    if (part == 3) return 0;
    if (part == 2) { part = 3; *c = 0; return 1; }
    if (head == 0) { left = size - at < 255 ? size - at : 255; *c = left; head = 1; return 1; }
    if (head < 4) { *c = (base + at) >> (8 * (head - 1)); head++; return 1; }
    *c = d[at++]; if (--left == 0) head = 0;
    if (at == size) { at = 0; head = 0; part++; }
    return 1;
}
uint8_t in(void) {
    uint8_t c;
    if (feed(&c)) return c;
    if (reply_at == reply_n) { reply_at = 0; next_frame(); }
    return reply[reply_at++];
}
int bf_main(void);
