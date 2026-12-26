/* The platform layer. Everything crosses one byte stream each way.
   Output: byte 1 starts a frame: a palette flag, 768 palette bytes if the
   flag is 1, then 64000 pixels. Every other byte is console text.
   Input: after each frame, two bytes of elapsed milliseconds (low first),
   a key count, then a (pressed, key) pair for each key. */
#include <stdint.h>
#include <string.h>
#include "doomtype.h"
#include "i_video.h"
#include "doomgeneric.h"
void port_out(int c); void port_out4(uint32_t w); int port_in(void); void port_flush(void);
static uint32_t clock_ms = 1, ahead; /* ahead: time already passed by sleeping */
static unsigned char q[256][2]; static int qr, qn;
void DG_Init(void) {}
void DG_SetWindowTitle(const char *t) {}
uint32_t DG_GetTicksMs(void) { return clock_ms; }
void DG_SleepMs(uint32_t ms) { clock_ms += ms; ahead += ms; }
int DG_GetKey(int *pressed, unsigned char *key) {
    if (qr == qn) { qr = qn = 0; return 0; }
    *pressed = q[qr][0]; *key = q[qr][1]; qr++; return 1;
}
void DG_DrawFrame(void) {
    int i, n;
    port_out(1); port_out(palette_changed ? 1 : 0);
    if (palette_changed) {
        for (i = 0; i < 256; i++) { port_out(colors[i].r); port_out(colors[i].g); port_out(colors[i].b); }
        palette_changed = false;
    }
    uint32_t *p = (uint32_t *)DG_ScreenBuffer;
    for (i = 0; i < 16000; i++) port_out4(p[i]);
    port_flush();
    n = port_in(); n |= port_in() << 8; 
    if ((uint32_t)n > ahead) { clock_ms += n - ahead; ahead = 0; } else ahead -= n;
    n = port_in();
    while (n-- > 0) {
        int a = port_in(), b = port_in();
        if (qn < 256) { q[qn][0] = a; q[qn][1] = b; qn++; }
    }
}
